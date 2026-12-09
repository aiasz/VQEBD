"""Fázis 12 — a blokk áramkörei, az egzakt modellszámítás és a konvenció-teszt (szimulátoron).

A ``phase_12.md`` 10. fejezetének K1–K3 elemeit és az AC-12.1, AC-12.2 kritériumot fedi le:
hálózat és kvóta nélkül, a ``FakeFez`` (Heron r2) hamis backenddel és Aer-szimulátorral.

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest
from qiskit.primitives import BackendSamplerV2
from qiskit.quantum_info import SparsePauliOp, Statevector
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, ReadoutError

from vqebd import heron_jit as jit
from vqebd.heron_model import build_simulator, model_samples, model_seeds

pytestmark = pytest.mark.integration

SEED = 20260922
BONDS = (0.735, 1.5, 2.0)


@pytest.fixture(scope="module")
def backend() -> Any:
    from qiskit_ibm_runtime.fake_provider import FakeFez

    return FakeFez()


@pytest.fixture(scope="module")
def prepared(repo_root: Path) -> dict[str, Any]:
    path = repo_root / "scripts" / "run_hardware_pes.py"
    if not path.is_file():
        pytest.skip("scripts/ nincs a szállított image-ben")
    spec = importlib.util.spec_from_file_location("run_hardware_pes_for_jit", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    result: dict[str, Any] = module.prepare(BONDS, SEED)
    return result


@pytest.fixture(scope="module")
def isa(backend: Any, prepared: dict[str, Any]) -> Any:
    return jit.transpile_ansatz(
        prepared["circuit"],
        backend,
        seed_transpiler=prepared["seeds"].transpiler,
        layout=[1, 2],
    )


@pytest.fixture(scope="module")
def circuits(backend: Any, prepared: dict[str, Any], isa: Any) -> list[Any]:
    return jit.build_block_circuits(jit.block_plan(1), isa, prepared["points"], backend)


@pytest.fixture(scope="module")
def ideal(circuits: list[Any]) -> list[Any]:
    return jit.exact_distributions(circuits, AerSimulator(method="density_matrix"), [1, 2])


@pytest.fixture(scope="module")
def noisy(backend: Any, circuits: list[Any]) -> list[Any]:
    return jit.exact_distributions(circuits, jit.build_exact_simulator(backend), [1, 2])


@pytest.fixture(scope="module")
def generic(backend: Any, prepared: dict[str, Any], isa: Any) -> SimpleNamespace:
    """A 0,735 Å-es pont **általános** (nem optimális) paraméterekkel, zaj nélkül.

    A θ* közel nulla, és ott egy hibás bázisváltás vagy egy hibás inverz véletlenül is jó
    eredményt ad (a tesztek rontásos próbája mutatta ki); általános paraméternél nem.
    """
    theta = [float(x) for x in np.random.default_rng(3).uniform(-1.0, 1.0, 3)]
    point = {**prepared["points"][0], "theta_star": theta}
    circuits = jit.build_block_circuits(
        jit.block_plan(1), isa, [point, *prepared["points"][1:]], backend
    )
    distributions = jit.exact_distributions(circuits, AerSimulator(method="density_matrix"), [1, 2])
    return SimpleNamespace(point=point, ideal=distributions)


def _by_role(role: str, **match: Any) -> int:
    for spec in jit.block_plan(1):
        if spec.role == role and all(getattr(spec, k) == v for k, v in match.items()):
            return spec.index
    raise AssertionError(f"nincs ilyen áramkör: {role} {match}")


# --- az áramkörök -------------------------------------------------------------------------------


def test_the_ansatz_stays_on_the_fixed_pair(isa: Any) -> None:
    assert jit.logical_to_physical(isa) == [1, 2]
    assert dict(isa.count_ops())["cz"] == 4


def test_every_circuit_is_isa_and_measures_logical_qubit_i_into_bit_i(
    backend: Any, circuits: list[Any]
) -> None:
    allowed = set(backend.target.operation_names) | {"barrier"}
    assert len(circuits) == 17
    for circuit in circuits:
        assert set(circuit.count_ops()) <= allowed
        touched = {circuit.find_bit(q).index for inst in circuit.data for q in inst.qubits}
        assert touched <= {1, 2}
        measures = [inst for inst in circuit.data if inst.operation.name == "measure"]
        pairs = sorted(
            (circuit.find_bit(m.clbits[0]).index, circuit.find_bit(m.qubits[0]).index)
            for m in measures
        )
        assert pairs == [(0, 1), (1, 2)]


def test_calibration_circuits_prepare_the_state_of_their_label(
    circuits: list[Any], ideal: list[Any]
) -> None:
    for state in range(4):
        before = _by_role("cal_before", prepared_state=state)
        after = _by_role("cal_after", prepared_state=state)
        assert ideal[before][state] == pytest.approx(1.0)
        assert jit.circuit_digest(circuits[before]) == jit.circuit_digest(circuits[after])


def test_bitstring_energy_equals_the_statevector_expectation(
    prepared: dict[str, Any], ideal: list[Any]
) -> None:
    """AC-12.1: zaj nélkül a Z- és X-bázisú eloszlásból számolt energia az egzakt várható érték."""
    for point in prepared["points"]:
        bound = prepared["circuit"].assign_parameters(point["theta_star"])
        observable: SparsePauliOp = point["observable"]
        expected = float(np.real(Statevector(bound).expectation_value(observable)))
        z = ideal[_by_role("h2", bond=point["bond_length"], basis="Z")]
        x = ideal[_by_role("h2", bond=point["bond_length"], basis="X")]
        energy = jit.energy_from_distributions(
            observable.paulis.to_labels(), list(observable.coeffs.real), z, x
        )
        assert energy == pytest.approx(expected, abs=1e-9)


def test_bitstring_energy_is_right_for_generic_parameters_too(
    prepared: dict[str, Any], generic: SimpleNamespace
) -> None:
    """A bázisváltás általános paraméternél is a helyes XX-et adja (nem csak a θ*-nál)."""
    observable: SparsePauliOp = generic.point["observable"]
    bound = prepared["circuit"].assign_parameters(generic.point["theta_star"])
    expected = float(np.real(Statevector(bound).expectation_value(observable)))
    energy = jit.energy_from_distributions(
        observable.paulis.to_labels(),
        list(observable.coeffs.real),
        generic.ideal[_by_role("h2", bond=0.735, basis="Z")],
        generic.ideal[_by_role("h2", bond=0.735, basis="X")],
    )
    assert energy == pytest.approx(expected, abs=1e-9)
    xx = jit.pauli_expectations(["XX"], generic.ideal[0], generic.ideal[5])["XX"]
    assert abs(xx) > 0.1  # a próba nem üres: az XX tag itt nem nulla


def test_mirror_circuit_is_a_true_inverse_for_generic_parameters(
    generic: SimpleNamespace,
) -> None:
    assert generic.ideal[_by_role("mirror")][0] == pytest.approx(1.0, abs=1e-9)


def test_exact_noisy_z_terms_equal_the_density_matrix_expectation(
    backend: Any, prepared: dict[str, Any], isa: Any, noisy: list[Any]
) -> None:
    """A kapuzajos modellben a Z-tagok a sűrűségmátrix várható értékei (mintavétel nélkül)."""
    point = prepared["points"][0]
    bound = isa.assign_parameters(point["theta_star"])
    simulator = jit.build_exact_simulator(backend)
    z = noisy[_by_role("h2", bond=0.735, basis="Z")]
    values = jit.pauli_expectations(["IZ", "ZI", "ZZ"], z, z)
    for label in ("IZ", "ZI", "ZZ"):
        probe = bound.copy()
        probe.save_expectation_value(SparsePauliOp(label), [1, 2])
        expected = simulator.run(probe, shots=1).result().data(0)["expectation_value"]
        assert values[label] == pytest.approx(float(expected), abs=1e-9)


def test_mirror_circuit_returns_to_the_ground_state_and_is_not_simplified(
    circuits: list[Any], ideal: list[Any], noisy: list[Any], isa: Any
) -> None:
    index = _by_role("mirror")
    ops = dict(circuits[index].count_ops())
    assert ops["barrier"] == 1
    assert ops["cz"] == 2 * dict(isa.count_ops())["cz"]
    assert ideal[index][0] == pytest.approx(1.0, abs=1e-9)
    assert 0.9 < noisy[index][0] < 0.999  # a kapuzaj látszik a visszatérési hiányban


def test_coherence_probe_follows_the_published_t1_and_t2(
    backend: Any, circuits: list[Any], ideal: list[Any], noisy: list[Any]
) -> None:
    echo, t1 = _by_role("echo"), _by_role("t1")
    assert ideal[echo][0] == pytest.approx(1.0, abs=1e-9)
    assert ideal[t1][3] == pytest.approx(1.0, abs=1e-9)
    dt = float(backend.target.dt)
    for index, total in ((echo, 20e-6), (t1, 50e-6)):
        delays = [i for i in circuits[index].data if i.operation.name == "delay"]
        assert all(d.operation.duration % 16 == 0 for d in delays)
        per_qubit = sum(d.operation.duration for d in delays) / 2 * dt
        assert per_qubit == pytest.approx(total, rel=0.01)
    props = backend.properties()
    for qubit, bit in ((1, 0), (2, 1)):
        echo_p0 = sum(noisy[echo][i] for i in range(4) if not (i >> bit) & 1)
        t1_p1 = sum(noisy[t1][i] for i in range(4) if (i >> bit) & 1)
        assert echo_p0 == pytest.approx((1 + np.exp(-20e-6 / props.t2(qubit))) / 2, abs=0.01)
        assert t1_p1 == pytest.approx(np.exp(-50e-6 / props.t1(qubit)), abs=0.01)


def test_circuit_digest_is_stable_and_tells_the_circuits_apart(
    backend: Any, prepared: dict[str, Any], isa: Any, circuits: list[Any]
) -> None:
    again = jit.build_block_circuits(jit.block_plan(1), isa, prepared["points"], backend)
    digests = [jit.circuit_digest(c) for c in circuits]
    assert digests == [jit.circuit_digest(c) for c in again]
    assert all(len(d) == 64 for d in digests)
    assert (
        len(set(digests)) == 13
    )  # a mérés utáni négy kalibráló áramkör a mérés előttiekkel azonos


def test_even_blocks_run_the_same_circuits_in_reverse_geometry_order(
    backend: Any, prepared: dict[str, Any], isa: Any, circuits: list[Any]
) -> None:
    even = jit.build_block_circuits(jit.block_plan(2), isa, prepared["points"], backend)
    assert sorted(jit.circuit_digest(c) for c in even) == sorted(
        jit.circuit_digest(c) for c in circuits
    )
    assert jit.circuit_digest(even[4]) == jit.circuit_digest(circuits[8])


# --- konvenció-teszt (K2, AC-12.2) -------------------------------------------------------------

Q1_ERROR = ReadoutError([[0.98, 0.02], [0.10, 0.90]])  # P(mért j | előkészített i), 1-es qubit
Q2_ERROR = ReadoutError([[0.94, 0.06], [0.01, 0.99]])  # 2-es qubit
SHOTS = 400_000


def _single(error: ReadoutError, *, flipped: bool = False) -> Any:
    p = np.asarray(error.probabilities, dtype=float)
    matrix = p.T  # A[mért, előkészített]
    return matrix[::-1, ::-1] if flipped else matrix


@pytest.fixture(scope="module")
def convention_counts(circuits: list[Any]) -> list[dict[str, int]]:
    noise = NoiseModel(basis_gates=["cz", "rz", "sx", "x", "id", "delay"])
    noise.add_readout_error(Q1_ERROR, [1])
    noise.add_readout_error(Q2_ERROR, [2])
    device = AerSimulator(method="density_matrix", noise_model=noise)
    sampler = BackendSamplerV2(backend=device, options={"seed_simulator": 12})
    result = sampler.run([(c, None, SHOTS) for c in circuits]).result()
    return jit.counts_from_result(result)


def test_own_matrix_matches_the_devices_readout_errors(
    convention_counts: list[dict[str, int]],
) -> None:
    """Az Aer saját, qubitenként eltérő és aszimmetrikus kiolvasási hibáját kapjuk vissza."""
    own = jit.assignment_matrix(convention_counts[:4])
    truth = np.kron(_single(Q2_ERROR), _single(Q1_ERROR))
    assert np.allclose(own, truth, atol=0.003)
    assert not np.allclose(own, np.kron(_single(Q1_ERROR), _single(Q2_ERROR)), atol=0.02)
    assert not np.allclose(own, truth.T, atol=0.02)


def test_the_model_matches_the_device_only_with_the_right_convention(
    prepared: dict[str, Any], ideal: list[Any], convention_counts: list[dict[str, int]]
) -> None:
    """A felcserélt qubitekkel vagy megfordított iránnyal számoló változat **elbukik** (AC-12.2)."""
    point = prepared["points"][0]
    labels = point["observable"].paulis.to_labels()
    coeffs = list(point["observable"].coeffs.real)
    zi, xi = _by_role("h2", bond=0.735, basis="Z"), _by_role("h2", bond=0.735, basis="X")
    measured = jit.energy_from_distributions(
        labels,
        coeffs,
        jit.counts_to_distribution(convention_counts[zi]),
        jit.counts_to_distribution(convention_counts[xi]),
    )

    def model(matrix: Any) -> float:
        return jit.energy_from_distributions(
            labels,
            coeffs,
            jit.apply_readout(matrix, ideal[zi]),
            jit.apply_readout(matrix, ideal[xi]),
        )

    tolerance_ha = 1.0e-3  # ~5 standard hiba 400 000 lövésnél
    own = jit.assignment_matrix(convention_counts[:4])
    swapped = np.kron(_single(Q1_ERROR), _single(Q2_ERROR))
    reversed_direction = np.kron(_single(Q2_ERROR, flipped=True), _single(Q1_ERROR, flipped=True))
    assert abs(model(own) - measured) < tolerance_ha
    assert abs(model(swapped) - measured) > 3 * tolerance_ha
    assert abs(model(reversed_direction) - measured) > 3 * tolerance_ha


# --- a közölt kalibráció és a Fázis 11 modellje (AC-12.1) ---------------------------------------


def test_readout_snapshot_extends_the_phase_11_snapshot(backend: Any) -> None:
    snapshot = jit.readout_snapshot(backend, [1, 2], refresh=False)
    props = backend.properties()
    for qubit in (1, 2):
        data = snapshot["qubits"][str(qubit)]
        assert data["measure_error"] == pytest.approx(backend.target["measure"][(qubit,)].error)
        assert data["prob_meas0_prep1"] == pytest.approx(
            props.qubit_property(qubit, "prob_meas0_prep1")[0]
        )
        assert data["prob_meas1_prep0"] == pytest.approx(
            props.qubit_property(qubit, "prob_meas1_prep0")[0]
        )
        assert data["t1_s"] == pytest.approx(props.t1(qubit))
    assert snapshot["dt_s"] == pytest.approx(backend.target.dt)
    json.dumps(snapshot)


def test_symmetric_published_matrix_is_the_readout_error_of_the_aer_model(backend: Any) -> None:
    """Az MK kiolvasási része ugyanaz, amit a Fázis 11 ``from_backend`` modellje használt."""
    snapshot = jit.readout_snapshot(backend, [1, 2], refresh=False)
    aer_model = NoiseModel.from_backend(backend, readout_error=True)
    errors = aer_model._local_readout_errors
    truth = np.kron(
        np.asarray(errors[(2,)].probabilities).T, np.asarray(errors[(1,)].probabilities).T
    )
    assert np.allclose(jit.published_assignment_matrix(snapshot, [1, 2], asymmetric=False), truth)


@pytest.mark.slow
def test_exact_mk_agrees_with_the_sampled_phase_11_model(
    backend: Any, prepared: dict[str, Any], isa: Any, noisy: list[Any]
) -> None:
    """AC-12.1: az egzakt MK mintavételi hibán belül egyezik a Fázis 11 mintavételes modelljével."""
    point = prepared["points"][0]
    observable = point["observable"]
    samples = model_samples(
        isa,
        observable.apply_layout(isa.layout),
        point["theta_star"],
        build_simulator(backend, readout=True),
        shots=8192,
        seeds=model_seeds(SEED, 10),
    )
    snapshot = jit.readout_snapshot(backend, [1, 2], refresh=False)
    matrix = jit.published_assignment_matrix(snapshot, [1, 2], asymmetric=False)
    exact = jit.energy_from_distributions(
        observable.paulis.to_labels(),
        list(observable.coeffs.real),
        jit.apply_readout(matrix, noisy[_by_role("h2", bond=0.735, basis="Z")]),
        jit.apply_readout(matrix, noisy[_by_role("h2", bond=0.735, basis="X")]),
    )
    standard_error = float(np.std(samples, ddof=1) / np.sqrt(len(samples)))
    assert abs(float(np.mean(samples)) - exact) < 4 * standard_error
    assert standard_error < 2.0e-3
