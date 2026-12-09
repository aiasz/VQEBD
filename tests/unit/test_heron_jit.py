"""Fázis 12 — a saját kiolvasási kalibrációra épülő blokk tiszta (hardver nélküli) függvényei.

A ``phase_12.md`` 5.2–5.3 és 10. fejezetének K1–K3 elemei: a protokoll, a blokk terve, a
kiolvasási mátrix becslése a gyakoriságokból, az energia a bitstring-gyakoriságokból és a
modellek. Szimulátort nem használ; a szimulátoros utat a
``tests/integration/test_heron_jit_circuits.py`` teszteli.

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest
from numpy.typing import NDArray

from vqebd import heron_jit as jit
from vqebd.heron_model import PROTOCOL, protocol_fingerprint

pytestmark = pytest.mark.unit

LABELS = ["II", "IZ", "ZI", "ZZ", "XX"]


# --- protokoll és blokkterv ---------------------------------------------------------------------


def test_protocol_matches_the_approved_plan() -> None:
    """A szerző 2026-12-09-én jóváhagyta: 24 blokk, δ = 3,0 mHa, megállási szabály a 10. után."""
    p = jit.PROTOCOL_F12
    assert p["phase"] == 12
    assert p["delta_mha"] == 3.0 and p["equivalence_confidence"] == 0.90
    assert p["bonds"] == [0.735, 1.5, 2.0]
    assert p["series_blocks"] == 24 and p["interim_after_block"] == 10
    assert p["backend"] == "ibm_kingston" and p["physical_qubits"] == [1, 2]
    assert p["max_used_fraction"] == 0.80 and p["gate_safety_factor"] == 1.25
    assert p["twirling"] is False and p["dynamical_decoupling"] is False


def test_protocol_names_the_pooled_matrix_as_the_h12_model() -> None:
    """A pilot után, a terv 8.4 előre kimondott szabálya szerint (a job sorrendje nem garantált)."""
    assert jit.PROTOCOL_F12["h12_model"] == "MS-együtt"
    assert jit.PROTOCOL_F12["h12_min_blocks"] == 16  # terv 7/6: rövidebb sorozat nem értékelhető
    assert jit.PROTOCOL_F12["interim_ucl_level"] == 0.80  # terv 7/2: a szórás felső határa


def test_protocol_has_its_own_fingerprint_and_leaves_phase_11_untouched() -> None:
    assert protocol_fingerprint(jit.PROTOCOL_F12) != protocol_fingerprint()
    assert PROTOCOL["phase"] == 11 and PROTOCOL["confirmatory_blocks"] == 8


def test_block_plan_has_the_seventeen_circuits_of_the_plan_in_order() -> None:
    plan = jit.block_plan(1)
    assert [s.role for s in plan] == (
        ["cal_before"] * 4 + ["h2"] * 6 + ["mirror", "echo", "t1"] + ["cal_after"] * 4
    )
    assert [s.index for s in plan] == list(range(17))
    assert [s.shots for s in plan] == [8192] * 4 + [8192] * 6 + [4096, 2048, 2048] + [2048] * 4
    assert sum(s.shots for s in plan) == 98_304
    assert [s.prepared_state for s in plan[:4]] == [0, 1, 2, 3]
    assert [s.prepared_state for s in plan[13:]] == [0, 1, 2, 3]
    assert plan[10].bond == 0.735


def test_geometry_order_alternates_and_z_basis_comes_first() -> None:
    odd = [(s.bond, s.basis) for s in jit.block_plan(1) if s.role == "h2"]
    even = [(s.bond, s.basis) for s in jit.block_plan(2) if s.role == "h2"]
    assert odd == [(0.735, "Z"), (0.735, "X"), (1.5, "Z"), (1.5, "X"), (2.0, "Z"), (2.0, "X")]
    assert even == [(2.0, "Z"), (2.0, "X"), (1.5, "Z"), (1.5, "X"), (0.735, "Z"), (0.735, "X")]
    assert [s.bond for s in jit.block_plan(0) if s.role == "h2"] == [0.735, 0.735, 1.5, 1.5, 2, 2]
    with pytest.raises(ValueError, match="blokk"):
        jit.block_plan(25)


def test_estimated_cost_is_about_thirty_seconds_and_the_pilot_adds_the_bridge() -> None:
    plan = jit.block_plan(1)
    assert jit.estimated_qpu_seconds(plan) == pytest.approx(98_304 * 0.305e-3)
    assert jit.estimated_qpu_seconds(plan, bridge=True) == pytest.approx(29.98272 + 39.0)
    assert jit.estimated_qpu_seconds(plan, safety=1.25) == pytest.approx(1.25 * 29.98272)


def test_the_series_keeps_below_eighty_percent_with_the_gate_safety() -> None:
    """14 blokk esik egy 28 napos ablakba (2 naponként); a kapu a legszorosabb ponton is elenged."""
    block = jit.estimated_qpu_seconds(jit.block_plan(1))
    gate = jit.estimated_qpu_seconds(jit.block_plan(1), safety=1.25)
    assert 13 * block + gate <= 0.80 * 600.0


# --- kiolvasási mátrix --------------------------------------------------------------------------


def _counts(probabilities: list[float], shots: int) -> dict[str, int]:
    return {format(i, "02b"): round(p * shots) for i, p in enumerate(probabilities)}


def test_distribution_index_is_the_integer_value_of_the_bitstring() -> None:
    dist = jit.counts_to_distribution({"00": 10, "01": 20, "10": 30, "11": 40})
    assert dist.tolist() == [0.1, 0.2, 0.3, 0.4]
    assert jit.counts_to_distribution({"10": 5}).tolist() == [0.0, 0.0, 1.0, 0.0]
    with pytest.raises(ValueError, match="üres"):
        jit.counts_to_distribution({})


def test_assignment_matrix_columns_are_the_prepared_states() -> None:
    """A[mért, előkészített]: az oszlop az előkészített állapot mért eloszlása."""
    truth = np.array(
        [
            [0.97, 0.09, 0.02, 0.01],
            [0.01, 0.85, 0.00, 0.05],
            [0.01, 0.02, 0.95, 0.07],
            [0.01, 0.04, 0.03, 0.87],
        ]
    )
    cal = [_counts(list(truth[:, s]), 10_000) for s in range(4)]
    matrix = jit.assignment_matrix(cal)
    assert np.allclose(matrix, truth, atol=1e-12)
    assert np.allclose(matrix.sum(axis=0), 1.0)
    with pytest.raises(ValueError, match="négy"):
        jit.assignment_matrix(cal[:3])


def test_pooled_matrix_sums_the_counts_not_the_frequencies() -> None:
    before = [{"00": 8192}, {"01": 8192}, {"10": 8192}, {"11": 8192}]
    after = [{"00": 1024, "01": 1024}, {"01": 2048}, {"10": 2048}, {"11": 2048}]
    pooled = jit.pooled_assignment_matrix(before, after)
    assert pooled[0, 0] == pytest.approx((8192 + 1024) / 10_240)
    assert pooled[1, 0] == pytest.approx(1024 / 10_240)


def _single(p10: float, p01: float) -> NDArray[np.float64]:
    """Egy qubit mátrixa: p10 = P(1 mérve | 0 előkészítve), p01 = P(0 mérve | 1 előkészítve)."""
    return np.array([[1 - p10, p01], [p10, 1 - p01]])


def test_factorized_matrix_recovers_independent_qubits_in_the_right_order() -> None:
    q0, q1 = _single(0.02, 0.10), _single(0.06, 0.01)
    product = np.kron(q1, q0)  # az index: b1·2 + b0
    cal = [_counts(list(product[:, s]), 1_000_000) for s in range(4)]
    factorized = jit.factorized_assignment_matrix(jit.assignment_matrix(cal))
    assert np.allclose(factorized, product, atol=1e-6)
    assert not np.allclose(factorized, np.kron(q0, q1), atol=1e-3)


def test_published_matrices_use_the_directional_values_per_physical_qubit() -> None:
    snapshot = {
        "qubits": {
            "1": {"measure_error": 0.06, "prob_meas1_prep0": 0.02, "prob_meas0_prep1": 0.10},
            "2": {"measure_error": 0.035, "prob_meas1_prep0": 0.06, "prob_meas0_prep1": 0.01},
        }
    }
    symmetric = jit.published_assignment_matrix(snapshot, [1, 2], asymmetric=False)
    asymmetric = jit.published_assignment_matrix(snapshot, [1, 2], asymmetric=True)
    assert np.allclose(symmetric, np.kron(_single(0.035, 0.035), _single(0.06, 0.06)))
    assert np.allclose(asymmetric, np.kron(_single(0.06, 0.01), _single(0.02, 0.10)))
    # a logikai 0. qubit a 2-es fizikai qubiten: a szorzat sorrendje megfordul
    swapped = jit.published_assignment_matrix(snapshot, [2, 1], asymmetric=True)
    assert np.allclose(swapped, np.kron(_single(0.02, 0.10), _single(0.06, 0.01)))


def test_mitigation_inverts_the_readout_matrix() -> None:
    matrix = np.kron(_single(0.06, 0.01), _single(0.02, 0.10))
    ideal = np.array([0.01, 0.95, 0.03, 0.01])
    measured = jit.apply_readout(matrix, ideal)
    assert measured.sum() == pytest.approx(1.0)
    assert np.allclose(jit.mitigate(matrix, measured), ideal, atol=1e-12)


def test_self_check_needs_the_prepared_state_to_be_the_most_frequent() -> None:
    good = [{"00": 90, "01": 10}, {"01": 80, "11": 20}, {"10": 99, "00": 1}, {"11": 70, "10": 30}]
    assert jit.calibration_self_check(good) == [True, True, True, True]
    swapped = [good[0], good[2], good[1], good[3]]  # elcserélt qubit-hozzárendelés
    assert jit.calibration_self_check(swapped) == [True, False, False, True]


# --- energia a gyakoriságokból ------------------------------------------------------------------


def test_pauli_expectations_follow_the_qiskit_label_order() -> None:
    """Az „IZ” a 0. qubit Z-je (a címke jobb széle), a bitstring indexe b1·2 + b0."""
    z = np.array([0.0, 1.0, 0.0, 0.0])  # „01”: a 0. qubit 1, az 1. qubit 0
    x = np.array([0.5, 0.0, 0.0, 0.5])
    values = jit.pauli_expectations(LABELS, z, x)
    assert values == {"II": 1.0, "IZ": -1.0, "ZI": 1.0, "ZZ": -1.0, "XX": 1.0}


def test_energy_is_the_weighted_sum_of_the_pauli_terms() -> None:
    coeffs = [-1.05, 0.40, -0.40, -0.01, 0.18]
    z = np.array([0.02, 0.95, 0.02, 0.01])
    x = np.array([0.30, 0.20, 0.20, 0.30])
    iz = 0.02 - 0.95 + 0.02 - 0.01
    zi = 0.02 + 0.95 - 0.02 - 0.01
    zz = 0.02 - 0.95 - 0.02 + 0.01
    xx = 0.30 - 0.20 - 0.20 + 0.30
    expected = -1.05 + 0.40 * iz - 0.40 * zi - 0.01 * zz + 0.18 * xx
    assert jit.energy_from_distributions(LABELS, coeffs, z, x) == pytest.approx(expected)


def test_terms_that_need_another_basis_are_refused() -> None:
    z = x = np.full(4, 0.25)
    with pytest.raises(ValueError, match="bázis"):
        jit.pauli_expectations(["YY"], z, x)
    with pytest.raises(ValueError, match="bázis"):
        jit.pauli_expectations(["ZX"], z, x)


def test_energy_error_is_relative_to_full_ci_in_millihartree() -> None:
    point = {"energy_offset_ha": 0.72, "full_ci_ha": -1.137}
    assert jit.energy_error_mha(-1.852, point) == pytest.approx(5.0)


# --- naiv jóslat --------------------------------------------------------------------------------


def test_naive_forecasts_are_the_previous_and_the_mean_error() -> None:
    history = [{"0.735": 4.0, "1.5": 1.0}, {"0.735": 8.0, "1.5": 3.0}]
    naive = jit.naive_forecasts(history)
    assert naive == {
        "N-előző": {"0.735": 8.0, "1.5": 3.0},
        "N-átlag": {"0.735": 6.0, "1.5": 2.0},
    }
    assert jit.naive_forecasts([]) is None


# --- előrejelzés és kiértékelés (terv 8.2) ------------------------------------------------------

POINTS: list[dict[str, Any]] = [
    {
        "bond_length": 0.735,
        "theta_star": [0.0, 0.0, -0.11],
        "pauli_labels": LABELS,
        "pauli_coeffs": [-1.05237, 0.39794, -0.39794, -0.01128, 0.18093],
        "energy_offset_ha": 0.71997,
        "full_ci_ha": -1.13731,
    },
    {
        "bond_length": 1.5,
        "theta_star": [0.0, 0.0, -0.36],
        "pauli_labels": LABELS,
        "pauli_coeffs": [-1.00964, 0.12910, -0.12910, -0.00419, 0.22954],
        "energy_offset_ha": 0.35278,
        "full_ci_ha": -0.99815,
    },
    {
        "bond_length": 2.0,
        "theta_star": [0.0, 0.0, -0.57],
        "pauli_labels": LABELS,
        "pauli_coeffs": [-0.92856, 0.06063, -0.06063, -0.00143, 0.25914],
        "energy_offset_ha": 0.26459,
        "full_ci_ha": -0.94864,
    },
]
SNAPSHOT: dict[str, Any] = {
    "backend": "ibm_test",
    "last_update_date": "2026-12-09T06:00:00+00:00",
    "qubits": {
        "1": {"measure_error": 0.012, "prob_meas1_prep0": 0.005, "prob_meas0_prep1": 0.018},
        "2": {"measure_error": 0.005, "prob_meas1_prep0": 0.002, "prob_meas0_prep1": 0.008},
    },
}
DEVICE = np.array(  # a „gép” valódi, korrelált kiolvasási mátrixa: A[mért, előkészített]
    [
        [0.960, 0.070, 0.030, 0.004],
        [0.015, 0.900, 0.001, 0.036],
        [0.020, 0.003, 0.940, 0.080],
        [0.005, 0.027, 0.029, 0.880],
    ]
)
BIG = 100_000_000  # a kerekítés elhanyagolható: a teszt a képletet nézi, nem a lövészajt


def _pre_readout(spec: jit.CircuitSpec) -> list[float]:
    if spec.prepared_state is not None:
        return [1.0 if i == spec.prepared_state else 0.0 for i in range(4)]
    if spec.role == "h2":
        shift = {0.735: 0.0, 1.5: 0.05, 2.0: 0.10}[float(spec.bond or 0.0)]
        if spec.basis == "Z":
            return [0.004, 0.972 - shift, 0.020 + shift, 0.004]
        return [0.27 + shift, 0.23 - shift, 0.23 - shift, 0.27 + shift]
    if spec.role == "mirror":
        return [0.970, 0.012, 0.012, 0.006]
    if spec.role == "echo":
        return [0.90, 0.04, 0.05, 0.01]
    return [0.02, 0.13, 0.15, 0.70]


def _forecast(block_number: int = 1) -> dict[str, Any]:
    plan = jit.block_plan(block_number)
    return jit.build_forecast(
        block="J1",
        plan=plan,
        digests=[f"{s.index:064x}" for s in plan],
        distributions=[np.array(_pre_readout(s)) for s in plan],
        points=POINTS,
        snapshot=SNAPSHOT,
        logical_to_physical=[1, 2],
        created_utc="2026-12-09T12:00:00Z",
        vqebd_version="1.1.0",
        naive=None,
    )


def _device_counts(
    matrix: NDArray[np.float64], after: NDArray[np.float64] | None = None
) -> list[dict[str, int]]:
    counts = []
    for spec in jit.block_plan(1):
        used = after if (after is not None and spec.role == "cal_after") else matrix
        measured = used @ np.array(_pre_readout(spec))
        counts.append({format(i, "02b"): round(float(p) * BIG) for i, p in enumerate(measured)})
    return counts


def test_forecast_records_every_circuit_and_the_published_models() -> None:
    import json

    forecast = _forecast()
    json.dumps(forecast)  # commitolható, JSON-szerializálható
    assert forecast["kind"] == "forecast" and forecast["schema_version"] == 1
    assert forecast["block"] == "J1" and forecast["logical_to_physical"] == [1, 2]
    circuits = forecast["circuits"]
    assert isinstance(circuits, list) and len(circuits) == 17
    assert circuits[4] == {
        "index": 4,
        "role": "h2",
        "bond": 0.735,
        "basis": "Z",
        "prepared_state": None,
        "shots": 8192,
        "sha256": f"{4:064x}",
        "pre_readout_distribution": [0.004, 0.972, 0.020, 0.004],
    }
    models = forecast["models_mha"]
    assert isinstance(models, dict) and set(models) == {"MK", "MKa", "no_readout"}
    z, x = (
        np.array(_pre_readout(jit.block_plan(1)[4])),
        np.array(_pre_readout(jit.block_plan(1)[5])),
    )
    published = jit.published_assignment_matrix(SNAPSHOT, [1, 2], asymmetric=False)
    energy = jit.energy_from_distributions(
        LABELS,
        POINTS[0]["pauli_coeffs"],
        published @ z,
        published @ x,
    )
    assert models["MK"]["0.735"] == pytest.approx(jit.energy_error_mha(energy, POINTS[0]))
    bare = jit.energy_from_distributions(LABELS, POINTS[0]["pauli_coeffs"], z, x)
    assert models["no_readout"]["0.735"] == pytest.approx(jit.energy_error_mha(bare, POINTS[0]))
    assert models["MKa"]["0.735"] != pytest.approx(models["MK"]["0.735"], abs=0.05)


def test_evaluation_recovers_a_device_with_a_known_readout_matrix() -> None:
    """Zárt hurok a képletre: ha a gép kiolvasása a mátrix, az MS-előtte eltérése nulla."""
    forecast = _forecast()
    result = jit.evaluate_block(forecast, _device_counts(DEVICE))
    assert np.allclose(result["readout_matrices"]["before"], DEVICE, atol=1e-7)
    assert result["self_check"]["passed"] is True
    for bond in ("0.735", "1.5", "2.0"):
        assert result["delta_mha"]["MS-előtte"][bond] == pytest.approx(0.0, abs=1e-3)
        assert abs(result["delta_mha"]["MK"][bond]) > 5.0  # a közölt mátrix nem a gépé
        assert result["delta_mha"]["MK"][bond] == pytest.approx(
            result["hardware"][bond]["raw_mha"] - forecast["models_mha"]["MK"][bond]
        )
        assert result["hardware"][bond]["mitigated_mha"] == pytest.approx(
            forecast["models_mha"]["no_readout"][bond],
            abs=1e-3,
        )
        assert set(result["hardware"][bond]["pauli"]) == set(LABELS)


def test_ms_before_uses_one_calibration_set_and_the_pooled_model_uses_both() -> None:
    drifted = np.kron(_single(0.10, 0.10), _single(0.10, 0.10))
    same = jit.evaluate_block(_forecast(), _device_counts(DEVICE))
    changed = jit.evaluate_block(_forecast(), _device_counts(DEVICE, after=drifted))
    assert np.allclose(changed["readout_matrices"]["after"], drifted, atol=1e-7)
    for bond in ("0.735", "1.5", "2.0"):
        assert changed["models_mha"]["MS-előtte"][bond] == same["models_mha"]["MS-előtte"][bond]
        assert changed["models_mha"]["MS-együtt"][bond] != pytest.approx(
            same["models_mha"]["MS-együtt"][bond], abs=0.05
        )


def test_factorized_model_differs_when_the_readout_is_correlated() -> None:
    result = jit.evaluate_block(_forecast(), _device_counts(DEVICE))
    independent = np.kron(_single(0.03, 0.08), _single(0.02, 0.10))
    product = jit.evaluate_block(_forecast(), _device_counts(independent))
    assert abs(result["delta_mha"]["MSf"]["0.735"]) > 0.05
    assert product["delta_mha"]["MSf"]["0.735"] == pytest.approx(0.0, abs=1e-3)


def test_evaluation_flags_a_failed_self_check() -> None:
    counts = _device_counts(DEVICE)
    counts[1], counts[2] = counts[2], counts[1]  # elcserélt hozzárendelés
    result = jit.evaluate_block(_forecast(), counts)
    assert result["self_check"]["cal_before"] == [True, False, False, True]
    assert result["self_check"]["cal_after"] == [True, True, True, True]
    assert result["self_check"]["passed"] is False


def test_evaluation_reports_the_mirror_and_the_coherence_probe() -> None:
    result = jit.evaluate_block(_forecast(), _device_counts(DEVICE))
    mirror = result["mirror"]
    assert mirror["model_return_pre_readout"] == pytest.approx(0.970)
    assert mirror["mitigated_return"] == pytest.approx(0.970, abs=1e-6)
    assert mirror["measured_return"] == pytest.approx(
        float((DEVICE @ _pre_readout_of("mirror"))[0])
    )
    assert mirror["model_return"] == pytest.approx(mirror["measured_return"], abs=1e-6)
    echo, t1 = result["coherence"]["echo"], result["coherence"]["t1"]
    assert echo["model_p0"] == pytest.approx([0.95, 0.94])  # qubitenként: a bit 0 értékének esélye
    assert echo["mitigated_p0"] == pytest.approx([0.95, 0.94], abs=1e-6)
    assert t1["model_p1"] == pytest.approx([0.83, 0.85])
    assert t1["mitigated_p1"] == pytest.approx([0.83, 0.85], abs=1e-6)
    assert len(echo["measured_p0"]) == 2 and len(t1["measured_p1"]) == 2


def _pre_readout_of(role: str) -> NDArray[np.float64]:
    spec = next(s for s in jit.block_plan(1) if s.role == role)
    return np.array(_pre_readout(spec))


def test_evaluation_refuses_counts_that_do_not_match_the_forecast() -> None:
    with pytest.raises(ValueError, match="17"):
        jit.evaluate_block(_forecast(), _device_counts(DEVICE)[:16])


# --- a job belső sorrendje (terv 5.5, R1) -------------------------------------------------------


def _span(start: str, stop: str, pubs: list[int]) -> dict[str, object]:
    return {
        "start": f"2026-12-15T10:00:{start}",
        "stop": f"2026-12-15T10:00:{stop}",
        "pub_indices": pubs,
    }


def test_order_is_verified_when_the_calibration_spans_end_before_the_measurement() -> None:
    plan = jit.block_plan(1)
    spans = [_span("00", "08", [0, 1, 2, 3]), _span("08", "20", [4, 5, 6, 7, 8, 9])]
    assert jit.calibration_precedes_measurement(plan, spans) is True
    late = [_span("10", "18", [0, 1, 2, 3]), _span("00", "09", [4, 5, 6, 7, 8, 9])]
    assert jit.calibration_precedes_measurement(plan, late) is False


def test_order_is_unknown_when_a_span_mixes_calibration_and_measurement() -> None:
    plan = jit.block_plan(1)
    assert jit.calibration_precedes_measurement(plan, [_span("00", "20", list(range(17)))]) is None
    assert jit.calibration_precedes_measurement(plan, None) is None
    assert jit.calibration_precedes_measurement(plan, [_span("00", "08", [0, 1, 2, 3])]) is None
