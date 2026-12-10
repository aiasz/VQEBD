"""Fázis 12: saját, futás előtti kiolvasási kalibráció ugyanabban a jobban (``phase_12.md``).

A modul a terv 10. fejezetének K1–K3 elemeit adja, **kvóta nélkül** (tiszta függvények, helyi
szimuláció):

- :data:`PROTOCOL_F12` és :func:`block_plan` — a blokk 17 áramköre a terv 5.2 sorrendjében;
- :func:`assignment_matrix` és társai — a pár 4 × 4-es kiolvasási mátrixa a kalibráló áramkörök
  gyakoriságaiból, illetve a közölt adatokból;
- :func:`energy_from_distributions` — a H₂-energia a Z- és az X-bázisban mért eloszlásból;
- az áramkörök (kalibráló, mérő-, tükör- és koherencia-áramkör) és az egzakt modellszámítás;
- :func:`build_forecast` és :func:`evaluate_block` — a job előtt rögzített előrejelzés, és a
  blokk kiértékelése mint ennek és a mért gyakoriságoknak a rögzített függvénye (terv 8.2).

**Konvenció** (a ``tests/integration/test_heron_jit_circuits.py`` konvenció-tesztje védi):
a klasszikus bit ``i`` a logikai qubit ``i`` kiolvasása; egy kimenet indexe a bitstring egész
értéke (``b1·2 + b0``, a Qiskit bitstringje „b1b0”); a kiolvasási mátrix ``A[mért, előkészített]``,
vagyis az oszlopok összege 1, és ``mért = A · ideális``.

A Fázis 11 moduljai, adatai és befagyasztott protokollja nem változnak (AC-12.9).

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import NDArray

__all__ = [
    "PROTOCOL_F12",
    "CircuitSpec",
    "apply_readout",
    "assignment_matrix",
    "block_plan",
    "build_block_circuits",
    "build_exact_simulator",
    "build_forecast",
    "calibration_precedes_measurement",
    "calibration_self_check",
    "circuit_digest",
    "counts_from_result",
    "counts_to_distribution",
    "energy_error_mha",
    "energy_from_distributions",
    "estimated_qpu_seconds",
    "evaluate_block",
    "exact_distributions",
    "factorized_assignment_matrix",
    "h2_indices",
    "logical_to_physical",
    "mitigate",
    "model_error_mha",
    "naive_forecasts",
    "pauli_expectations",
    "pooled_assignment_matrix",
    "published_assignment_matrix",
    "readout_snapshot",
    "single_qubit_errors",
    "transpile_ansatz",
]

Matrix = NDArray[np.float64]

PROTOCOL_F12: dict[str, Any] = {
    "phase": 12,
    "delta_mha": 3.0,
    "equivalence_confidence": 0.90,
    "bonds": [0.735, 1.5, 2.0],
    "series_blocks": 24,
    "interim_after_block": 10,
    "shots": {
        "cal_before": 8192,
        "h2": 8192,
        "mirror": 4096,
        "coherence": 2048,
        "cal_after": 2048,
    },
    "mirror_bond": 0.735,
    "echo_delay_s": 20e-6,
    "t1_delay_s": 50e-6,
    "delay_granularity_dt": 16,
    "optimization_level": 3,
    "twirling": False,
    "dynamical_decoupling": False,
    "backend": "ibm_kingston",
    "physical_qubits": [1, 2],
    "seed": 20260922,
    "max_used_fraction": 0.80,
    "seconds_per_shot": 0.305e-3,
    "gate_safety_factor": 1.25,
    "bridge_seconds": {"raw": 15.0, "trex": 24.0},
    "forecast_max_age_hours": 6.0,
    "h12_model": "MS-együtt",
    "h12_min_blocks": 16,
    "interim_ucl_level": 0.80,
}
"""A Fázis 12 protokollja (``phase_12.md`` 5.2, 7–9. fejezet). A pilot **előtt** még nincs
befagyasztva: a lövésszámok és a késleltetések a pilot mért költsége alapján véglegesíthetők
(8.4); a kérdés, a mérce, a modell és a blokkszám nem. Az ujjlenyomatot a meglévő
``vqebd.heron_model.protocol_fingerprint`` adja."""

_STATES = 4


@dataclass(frozen=True)
class CircuitSpec:
    """A blokk egy áramkörének leírása (a job egy PUB-ja)."""

    index: int
    role: str
    shots: int
    bond: float | None = None
    basis: str | None = None
    prepared_state: int | None = None


def block_plan(block_number: int) -> list[CircuitSpec]:
    """A blokk 17 áramköre a terv 5.2 sorrendjében.

    Args:
        block_number: 0 a pilot (P0), 1…24 a sorozat blokkjai (J1…J24). A geometriák sorrendje
            blokkonként váltakozik: a páratlan blokkokban (és a pilotban) növekvő R, a
            párosakban csökkenő; egy geometrián belül a Z-bázis az első.
    """
    series = int(PROTOCOL_F12["series_blocks"])
    if not 0 <= block_number <= series:
        raise ValueError(f"a blokk száma 0 (pilot) és {series} közé essen, kapott: {block_number}")
    shots = PROTOCOL_F12["shots"]
    bonds = [float(b) for b in PROTOCOL_F12["bonds"]]
    if block_number != 0 and block_number % 2 == 0:
        bonds.reverse()
    items: list[tuple[str, int, float | None, str | None, int | None]] = []
    items += [("cal_before", shots["cal_before"], None, None, s) for s in range(_STATES)]
    for bond in bonds:
        items += [("h2", shots["h2"], bond, basis, None) for basis in ("Z", "X")]
    items.append(("mirror", shots["mirror"], float(PROTOCOL_F12["mirror_bond"]), "Z", None))
    items.append(("echo", shots["coherence"], None, None, None))
    items.append(("t1", shots["coherence"], None, None, None))
    items += [("cal_after", shots["cal_after"], None, None, s) for s in range(_STATES)]
    return [
        CircuitSpec(index=i, role=role, shots=int(n), bond=bond, basis=basis, prepared_state=state)
        for i, (role, n, bond, basis, state) in enumerate(items)
    ]


def estimated_qpu_seconds(
    plan: Sequence[CircuitSpec], *, safety: float = 1.0, bridge: bool = False
) -> float:
    """A blokk becsült QPU-igénye a lövésenkénti költségből; ``bridge``: a pilot híd-mérésével."""
    seconds = sum(s.shots for s in plan) * float(PROTOCOL_F12["seconds_per_shot"])
    if bridge:
        seconds += sum(float(v) for v in PROTOCOL_F12["bridge_seconds"].values())
    return float(seconds * safety)


# --- kiolvasási mátrix --------------------------------------------------------------------------


def counts_to_distribution(counts: Mapping[str, int]) -> Matrix:
    """A bitstring-gyakoriságok relatív gyakorisága; az index a bitstring egész értéke."""
    total = sum(int(v) for v in counts.values())
    if total <= 0:
        raise ValueError("üres gyakoriságtábla — nincs miből eloszlást számolni")
    dist = np.zeros(_STATES, dtype=np.float64)
    for bitstring, value in counts.items():
        dist[int(bitstring.replace(" ", ""), 2)] += int(value)
    return dist / total


def _sum_counts(*tables: Mapping[str, int]) -> dict[str, int]:
    out: dict[str, int] = {}
    for table in tables:
        for bitstring, value in table.items():
            out[bitstring] = out.get(bitstring, 0) + int(value)
    return out


def assignment_matrix(calibration_counts: Sequence[Mapping[str, int]]) -> Matrix:
    """A pár 4 × 4-es kiolvasási mátrixa: ``A[mért, előkészített]`` (az oszlopok összege 1).

    Args:
        calibration_counts: A négy kalibráló áramkör gyakoriságai az előkészített állapot
            (0…3 = „00”, „01”, „10”, „11”) sorrendjében.
    """
    if len(calibration_counts) != _STATES:
        raise ValueError(f"négy kalibráló áramkör kell, kapott: {len(calibration_counts)}")
    return np.column_stack([counts_to_distribution(c) for c in calibration_counts])


def pooled_assignment_matrix(
    before: Sequence[Mapping[str, int]], after: Sequence[Mapping[str, int]]
) -> Matrix:
    """A mérés előtti és utáni kalibráció **összegzett gyakoriságaiból** számolt mátrix."""
    if len(before) != _STATES or len(after) != _STATES:
        raise ValueError("négy-négy kalibráló áramkör kell a mérés előttről és utánról")
    return assignment_matrix([_sum_counts(b, a) for b, a in zip(before, after, strict=True)])


def factorized_assignment_matrix(matrix: Matrix) -> Matrix:
    """A qubitenkénti (korreláció nélküli) mátrixok szorzata a teljes 4 × 4-es mátrixból.

    A qubit ``i`` 2 × 2-es mátrixa a másik qubit előkészített állapotára átlagolt peremeloszlás;
    az eredmény ``kron(A_1, A_0)``, mert az index ``b1·2 + b0``.
    """
    singles: list[Matrix] = []
    for qubit in range(2):
        single = np.zeros((2, 2), dtype=np.float64)
        for prepared in range(_STATES):
            for measured in range(_STATES):
                single[(measured >> qubit) & 1, (prepared >> qubit) & 1] += matrix[
                    measured, prepared
                ]
        singles.append(single / 2.0)
    return np.kron(singles[1], singles[0])


def single_qubit_errors(matrix: Matrix) -> list[tuple[float, float]]:
    """Logikai qubitenként a két irány hibája a 4 × 4-es mátrix peremeloszlásából.

    Returns:
        Qubitenként ``(p10, p01)``: ``p10`` = 0 előkészítve, 1 mérve; ``p01`` = 1 előkészítve,
        0 mérve (a másik qubit előkészített állapotára átlagolva).
    """
    product = factorized_assignment_matrix(np.asarray(matrix, dtype=np.float64))
    # kron(A_1, A_0): A_0 a bal felső 2 × 2-es blokk A_1[0, 0]-szorosa; A_1 a páros indexekből
    first = product[:2, :2] / product[:2, :2].sum(axis=0)
    second = np.array(
        [
            [product[0, 0] + product[1, 0], product[0, 2] + product[1, 2]],
            [product[2, 0] + product[3, 0], product[2, 2] + product[3, 2]],
        ]
    )
    return [(float(first[1, 0]), float(first[0, 1])), (float(second[1, 0]), float(second[0, 1]))]


def published_assignment_matrix(
    snapshot: Mapping[str, Any], logical_to_physical: Sequence[int], *, asymmetric: bool
) -> Matrix:
    """A közölt kalibrációból épített mátrix a logikai qubitek sorrendjében.

    Args:
        snapshot: :func:`readout_snapshot` eredménye (qubitenként ``measure_error``,
            ``prob_meas1_prep0``, ``prob_meas0_prep1``).
        logical_to_physical: A logikai qubit ``i`` fizikai qubitje.
        asymmetric: ``False`` — a szimmetrikus ``measure_error`` (az Aer ``from_backend``
            modellje, a Fázis 11 MK-ja); ``True`` — a két irány külön (MKa).
    """
    singles: list[Matrix] = []
    for physical in logical_to_physical:
        data = snapshot["qubits"][str(int(physical))]
        if asymmetric:
            p10, p01 = float(data["prob_meas1_prep0"]), float(data["prob_meas0_prep1"])
        else:
            p10 = p01 = float(data["measure_error"])
        singles.append(np.array([[1.0 - p10, p01], [p10, 1.0 - p01]], dtype=np.float64))
    return np.kron(singles[1], singles[0])


def apply_readout(matrix: Matrix, distribution: Matrix) -> Matrix:
    """A kiolvasási hiba alkalmazása egy kiolvasás előtti eloszlásra: ``A · p``."""
    out: Matrix = np.asarray(matrix, dtype=np.float64) @ np.asarray(distribution, dtype=np.float64)
    return out


def mitigate(matrix: Matrix, measured: Matrix) -> Matrix:
    """A mért eloszlás enyhítése a mátrix inverzével (lineáris; kis negatív értékek maradhatnak)."""
    out: Matrix = np.linalg.solve(
        np.asarray(matrix, dtype=np.float64), np.asarray(measured, dtype=np.float64)
    )
    return out


def calibration_self_check(calibration_counts: Sequence[Mapping[str, int]]) -> list[bool]:
    """Kalibráló áramkörönként: a leggyakoribb bitstring az előkészített állapot-e (terv 5.2).

    A hamis érték kódhiba vagy elcserélt hozzárendelés jele; a gép − modell eltérésre nem néz rá.
    """
    return [
        int(np.argmax(counts_to_distribution(counts))) == state
        for state, counts in enumerate(calibration_counts)
    ]


# --- energia a gyakoriságokból ------------------------------------------------------------------


def _term_basis(label: str) -> str | None:
    letters = set(label) - {"I"}
    if not letters:
        return None
    if letters == {"Z"}:
        return "Z"
    if letters == {"X"}:
        return "X"
    raise ValueError(
        f"a(z) {label} tag nem mérhető a Z- vagy az X-bázisból — ehhez másik bázis kellene"
    )


def pauli_expectations(labels: Sequence[str], dist_z: Matrix, dist_x: Matrix) -> dict[str, float]:
    """A Pauli-tagok várható értéke a Z- és az X-bázisban mért eloszlásból.

    A címke a Qiskit sorrendjét követi: a jobb szélső betű a 0. qubit. Az X-bázisú mérésben
    minden qubit bázist vált, ezért abból csak a csupa-X (és I) tagok olvashatók ki.
    """
    values: dict[str, float] = {}
    for label in labels:
        basis = _term_basis(label)
        if basis is None:
            values[label] = 1.0
            continue
        dist = dist_z if basis == "Z" else dist_x
        support = [i for i, letter in enumerate(reversed(label)) if letter != "I"]
        total = 0.0
        for index in range(_STATES):
            parity = sum((index >> i) & 1 for i in support) % 2
            total += float(dist[index]) * (-1.0 if parity else 1.0)
        values[label] = total
    return values


def energy_from_distributions(
    labels: Sequence[str], coeffs: Sequence[float], dist_z: Matrix, dist_x: Matrix
) -> float:
    """Az elektronos energia (Ha): a Pauli-tagok várható értékének súlyozott összege."""
    values = pauli_expectations(labels, dist_z, dist_x)
    return float(sum(float(c) * values[label] for label, c in zip(labels, coeffs, strict=True)))


def energy_error_mha(electronic_energy_ha: float, point: Mapping[str, Any]) -> float:
    """A teljes energia hibája a Full CI-hez képest, mHa-ben (a Fázis 11 képlete)."""
    total = electronic_energy_ha + float(point["energy_offset_ha"])
    return float((total - float(point["full_ci_ha"])) * 1e3)


# --- naiv jóslat --------------------------------------------------------------------------------


def naive_forecasts(
    previous_errors: Sequence[Mapping[str, float]],
) -> dict[str, dict[str, float]] | None:
    """A naiv jóslatok a korábbi blokkok nyers gépi hibájából (mHa): az előző és az eddigi átlag.

    Args:
        previous_errors: A korábbi sorozatblokkok ``{geometria: hiba}`` táblái időrendben.

    Returns:
        ``None``, ha még nincs korábbi blokk (a pilotnál és a J1-nél).
    """
    if not previous_errors:
        return None
    last = previous_errors[-1]
    return {
        "N-előző": {g: float(v) for g, v in last.items()},
        "N-átlag": {g: float(np.mean([float(e[g]) for e in previous_errors])) for g in last},
    }


# --- az áramkörök -------------------------------------------------------------------------------


def transpile_ansatz(
    circuit: Any, backend: Any, *, seed_transpiler: int, layout: Sequence[int]
) -> Any:
    """Az ansatz ISA-áramköre a Fázis 11 transzpilálásával (3-as szint, rögzített seed és pár)."""
    from qiskit import transpile

    return transpile(
        circuit,
        backend=backend,
        optimization_level=int(PROTOCOL_F12["optimization_level"]),
        seed_transpiler=int(seed_transpiler),
        initial_layout=[int(q) for q in layout],
    )


def logical_to_physical(isa_circuit: Any) -> list[int]:
    """A logikai qubit ``i`` fizikai qubitje az ISA-áramkör **végén** (a kiolvasás helye)."""
    layout = isa_circuit.layout
    if layout is None:
        raise ValueError("az áramkörnek nincs layoutja — nem ISA-áramkör")
    return [int(q) for q in layout.final_index_layout()]


def _delay_dt(seconds: float, dt: float) -> int:
    """A késleltetés ``dt`` egységben, a protokoll rácsára (``delay_granularity_dt``) kerekítve."""
    grid = int(PROTOCOL_F12["delay_granularity_dt"])
    return max(grid, round(seconds / dt / grid) * grid)


def _with_measurement(body: Any, physical: Sequence[int]) -> Any:
    """A logikai qubit ``i`` (a ``physical[i]`` fizikai qubit) kiolvasása a ``c[i]`` bitbe."""
    from qiskit import ClassicalRegister

    circuit = body.copy()
    register = ClassicalRegister(len(physical), "c")
    circuit.add_register(register)
    for bit, qubit in enumerate(physical):
        circuit.measure(int(qubit), register[bit])
    return circuit


def _calibration_body(num_qubits: int, physical: Sequence[int], state: int) -> Any:
    from qiskit import QuantumCircuit

    body = QuantumCircuit(num_qubits)
    for bit, qubit in enumerate(physical):
        if (state >> bit) & 1:
            body.x(int(qubit))
    return body


def _to_x_basis(body: Any, physical: Sequence[int]) -> None:
    """Hadamard az ISA kapukészletében: ``rz(π/2) · sx · rz(π/2)`` (globális fázis erejéig)."""
    for qubit in physical:
        body.rz(math.pi / 2, int(qubit))
        body.sx(int(qubit))
        body.rz(math.pi / 2, int(qubit))


def _append_inverse(body: Any, bound: Any) -> None:
    """A kötött ISA-áramkör inverze az ISA kapukészletében, kapunként, fordított sorrendben.

    Szándékosan nem a transzpiler készíti: így a tükör-áramkör kapusorozata rögzített, és a
    transzpiler nem egyszerűsítheti ki az ansatzot az inverzével.
    """
    for instruction in reversed(bound.data):
        name = instruction.operation.name
        qubits = [bound.find_bit(q).index for q in instruction.qubits]
        if name == "rz":
            body.rz(-float(instruction.operation.params[0]), qubits[0])
        elif name == "sx":  # sx⁻¹ = rz(π) · sx · rz(π), globális fázis erejéig
            body.rz(math.pi, qubits[0])
            body.sx(qubits[0])
            body.rz(math.pi, qubits[0])
        elif name == "x":
            body.x(qubits[0])
        elif name == "cz":
            body.cz(qubits[0], qubits[1])
        elif name not in ("barrier", "id"):
            raise ValueError(f"a tükör-áramkör nem tudja megfordítani a(z) {name} kaput")


def build_block_circuits(
    plan: Sequence[CircuitSpec], isa_circuit: Any, points: Sequence[Mapping[str, Any]], backend: Any
) -> list[Any]:
    """A blokk kiolvasással ellátott ISA-áramkörei a ``plan`` sorrendjében (terv 5.2).

    Args:
        plan: :func:`block_plan` eredménye.
        isa_circuit: Az ansatz paraméteres ISA-áramköre (:func:`transpile_ansatz`).
        points: A geometriák klasszikus előkészítése (``bond_length``, ``theta_star``).
        backend: A céleszköz (a qubitszámhoz és a ``dt``-hez).
    """
    from qiskit import QuantumCircuit

    physical = logical_to_physical(isa_circuit)
    num_qubits = int(backend.num_qubits)
    dt = float(backend.target.dt)
    theta = {float(p["bond_length"]): list(p["theta_star"]) for p in points}
    circuits: list[Any] = []
    for spec in plan:
        if spec.role in ("cal_before", "cal_after"):
            assert spec.prepared_state is not None
            body = _calibration_body(num_qubits, physical, spec.prepared_state)
        elif spec.role == "h2":
            assert spec.bond is not None
            body = isa_circuit.assign_parameters(theta[spec.bond])
            if spec.basis == "X":
                _to_x_basis(body, physical)
        elif spec.role == "mirror":
            assert spec.bond is not None
            bound = isa_circuit.assign_parameters(theta[spec.bond])
            body = bound.copy()
            body.barrier([int(q) for q in physical])
            _append_inverse(body, bound)
        elif spec.role == "echo":
            half = _delay_dt(float(PROTOCOL_F12["echo_delay_s"]) / 2, dt)
            body = QuantumCircuit(num_qubits)
            for qubit in physical:
                body.sx(int(qubit))
                body.delay(half, int(qubit), "dt")
                body.x(int(qubit))
                body.delay(half, int(qubit), "dt")
                body.sx(int(qubit))
        elif spec.role == "t1":
            wait = _delay_dt(float(PROTOCOL_F12["t1_delay_s"]), dt)
            body = QuantumCircuit(num_qubits)
            for qubit in physical:
                body.x(int(qubit))
                body.delay(wait, int(qubit), "dt")
        else:
            raise ValueError(f"ismeretlen áramkörszerep: {spec.role}")
        circuits.append(_with_measurement(body, physical))
    return circuits


def circuit_digest(circuit: Any) -> str:
    """Az áramkör OpenQASM 3 szövegének SHA-256 kivonata (a blokkfájl ezt rögzíti)."""
    from qiskit import qasm3

    return hashlib.sha256(qasm3.dumps(circuit).encode("utf-8")).hexdigest()


def counts_from_result(result: Any) -> list[dict[str, int]]:
    """A Sampler-eredmény PUB-onkénti bitstring-gyakoriságai (a ``c`` regiszterből)."""
    return [{str(k): int(v) for k, v in pub.data.c.get_counts().items()} for pub in result]


# --- az egzakt modellszámítás -------------------------------------------------------------------


class _TargetView:
    """Egy backend nézete rögzített ``Target``-tel (például a történeti kalibrációéval)."""

    version = 2

    def __init__(self, backend: Any, target: Any) -> None:
        self.target = target
        self.dt = backend.dt
        self.operation_names = list(target.operation_names)
        self.name = getattr(backend, "name", "backend")

    def __repr__(self) -> str:
        return f"<{self.name} rögzített Targettel>"


def build_exact_simulator(backend: Any, *, target: Any | None = None) -> Any:
    """Sűrűségmátrix-szimulátor a közölt kalibráció kapu- és koherenciazajával, kiolvasási hiba
    **nélkül** — a kiolvasási mátrixot a kimeneti eloszlásra külön alkalmazzuk (terv 5.3).

    Args:
        backend: A backend (a pillanatnyi kalibrációjával).
        target: Ha meg van adva, a zajmodell ebből a ``Target``-ből készül — így számolható a
            modell a job indulásakor érvényes, történeti kalibrációval (terv 6., F8).
    """
    from qiskit_aer import AerSimulator
    from qiskit_aer.noise import NoiseModel

    source = backend if target is None else _TargetView(backend, target)
    noise_model = NoiseModel.from_backend(source, readout_error=False)
    return AerSimulator(method="density_matrix", noise_model=noise_model)


def exact_distributions(
    circuits: Sequence[Any], simulator: Any, physical: Sequence[int]
) -> list[Matrix]:
    """Az áramkörök **kiolvasás előtti**, mintavétel nélküli kimeneti eloszlása.

    Az index a logikai qubitek bitjeiből áll (``b1·2 + b0``), ugyanúgy, mint a mért bitstringé.
    """
    import qiskit_aer  # noqa: F401  (a save_probabilities utasítást regisztrálja)

    bodies = []
    for circuit in circuits:
        body = circuit.remove_final_measurements(inplace=False)
        body.save_probabilities(qubits=[int(q) for q in physical])
        bodies.append(body)
    result = simulator.run(bodies, shots=1).result()
    return [
        np.asarray(result.data(i)["probabilities"], dtype=np.float64) for i in range(len(bodies))
    ]


def readout_snapshot(
    backend: Any, physical_qubits: Sequence[int], *, refresh: bool = True
) -> dict[str, Any]:
    """A Fázis 11 kalibrációs pillanatképe, kiegészítve a kiolvasás irányonkénti adataival.

    Qubitenként hozzáadja: ``measure_error`` (a ``target`` szimmetrikus kiolvasási hibája — ezt
    használja az Aer ``from_backend`` modellje), ``prob_meas1_prep0`` (0 előkészítve, 1 mérve),
    ``prob_meas0_prep1``, ``readout_length_s`` és a kiolvasási adat időbélyege.

    Az ``instructions`` a ``target`` minden olyan utasítását felsorolja, amely csak a megadott
    qubiteken hat (név, qubitek, hiba, időtartam): a qubitenkénti T1/T2-vel és a ``dt_s``-sel
    együtt ebből a szolgáltató megkérdezése nélkül újraépíthető a pár zajmodellje (terv 5.6).
    """
    from vqebd.heron_model import calibration_snapshot

    snapshot = calibration_snapshot(backend, physical_qubits, refresh=refresh)
    props = backend.properties()
    target = backend.target
    for qubit in snapshot["physical_qubits"]:
        data = snapshot["qubits"][str(qubit)]
        data["measure_error"] = float(target["measure"][(qubit,)].error)
        p10, stamp = props.qubit_property(qubit, "prob_meas1_prep0")
        p01, _ = props.qubit_property(qubit, "prob_meas0_prep1")
        length, _ = props.qubit_property(qubit, "readout_length")
        data["prob_meas1_prep0"] = float(p10)
        data["prob_meas0_prep1"] = float(p01)
        data["readout_length_s"] = float(length)
        data["readout_calibrated"] = stamp.isoformat() if stamp is not None else None
    snapshot["dt_s"] = float(target.dt)
    snapshot["instructions"] = _pair_instructions(target, snapshot["physical_qubits"])
    return snapshot


def _pair_instructions(target: Any, physical_qubits: Sequence[int]) -> list[dict[str, Any]]:
    """A ``target`` azon utasításai, amelyek csak a megadott qubiteken hatnak, rendezve."""
    pair = {int(q) for q in physical_qubits}
    entries: list[dict[str, Any]] = []
    for name in sorted(target.operation_names):
        for qargs, properties in target[name].items():
            if qargs is None or not {int(q) for q in qargs} <= pair:
                continue
            error = None if properties is None else properties.error
            duration = None if properties is None else properties.duration
            entries.append(
                {
                    "name": str(name),
                    "qubits": [int(q) for q in qargs],
                    "error": None if error is None else float(error),
                    "duration_s": None if duration is None else float(duration),
                }
            )
    return sorted(entries, key=lambda entry: (entry["name"], entry["qubits"]))


# --- előrejelzés és kiértékelés (terv 8.2) ------------------------------------------------------

FORECAST_SCHEMA_VERSION = 1


def _bond_key(bond: float) -> str:
    return str(float(bond))


def h2_indices(circuits: Sequence[Mapping[str, Any]], bond: float) -> tuple[int, int]:
    found: dict[str, int] = {}
    for entry in circuits:
        if entry["role"] == "h2" and float(entry["bond"]) == float(bond):
            found[str(entry["basis"])] = int(entry["index"])
    return found["Z"], found["X"]


def model_error_mha(
    point: Mapping[str, Any], matrix: Matrix | None, dist_z: Matrix, dist_x: Matrix
) -> float:
    """Egy modell hibája (mHa) a kiolvasás előtti eloszlásra alkalmazott mátrixszal."""
    if matrix is not None:
        dist_z, dist_x = apply_readout(matrix, dist_z), apply_readout(matrix, dist_x)
    energy = energy_from_distributions(point["pauli_labels"], point["pauli_coeffs"], dist_z, dist_x)
    return energy_error_mha(energy, point)


def build_forecast(
    *,
    block: str,
    plan: Sequence[CircuitSpec],
    digests: Sequence[str],
    distributions: Sequence[Matrix],
    points: Sequence[Mapping[str, Any]],
    snapshot: Mapping[str, Any],
    logical_to_physical: Sequence[int],
    created_utc: str,
    vqebd_version: str,
    naive: Mapping[str, Mapping[str, float]] | None,
) -> dict[str, Any]:
    """A job **előtt** commitolandó előrejelzés-fájl tartalma (terv 8.2).

    Tartalmazza minden áramkör kiolvasás előtti kimeneti eloszlását (a beküldés előtti közölt
    kalibrációból), a geometriák klasszikus adatait, valamint a job előtt kiszámítható modellek
    (MK, MKa, kiolvasás nélkül) és a naiv jóslatok értékét. Az MS-előtte ezután ennek a fájlnak
    és a jobban mért kalibrációs gyakoriságoknak a rögzített függvénye (:func:`evaluate_block`).

    Args:
        points: Geometriánként ``bond_length``, ``theta_star``, ``pauli_labels``,
            ``pauli_coeffs``, ``energy_offset_ha``, ``full_ci_ha``.
        digests: Az áramkörök kivonata a ``plan`` sorrendjében (:func:`circuit_digest`).
    """
    from vqebd.heron_model import protocol_fingerprint

    if not len(plan) == len(digests) == len(distributions):
        raise ValueError("a terv, a kivonatok és az eloszlások száma azonos legyen")
    circuits: list[dict[str, Any]] = [
        {
            "index": spec.index,
            "role": spec.role,
            "bond": spec.bond,
            "basis": spec.basis,
            "prepared_state": spec.prepared_state,
            "shots": spec.shots,
            "sha256": str(digest),
            "pre_readout_distribution": [float(x) for x in dist],
        }
        for spec, digest, dist in zip(plan, digests, distributions, strict=True)
    ]
    stored_points: list[dict[str, Any]] = [
        {
            "bond_length": float(p["bond_length"]),
            "theta_star": [float(x) for x in p["theta_star"]],
            "pauli_labels": [str(x) for x in p["pauli_labels"]],
            "pauli_coeffs": [float(x) for x in p["pauli_coeffs"]],
            "energy_offset_ha": float(p["energy_offset_ha"]),
            "full_ci_ha": float(p["full_ci_ha"]),
        }
        for p in points
    ]
    published = {
        "MK": published_assignment_matrix(snapshot, logical_to_physical, asymmetric=False),
        "MKa": published_assignment_matrix(snapshot, logical_to_physical, asymmetric=True),
        "no_readout": None,
    }
    models: dict[str, dict[str, float]] = {name: {} for name in published}
    for point in stored_points:
        z_index, x_index = h2_indices(circuits, point["bond_length"])
        dist_z = np.asarray(distributions[z_index], dtype=np.float64)
        dist_x = np.asarray(distributions[x_index], dtype=np.float64)
        for name, matrix in published.items():
            models[name][_bond_key(point["bond_length"])] = model_error_mha(
                point, matrix, dist_z, dist_x
            )
    return {
        "schema_version": FORECAST_SCHEMA_VERSION,
        "kind": "forecast",
        "block": block,
        "created_utc": created_utc,
        "vqebd_version": vqebd_version,
        "protocol_fingerprint": protocol_fingerprint(PROTOCOL_F12),
        "backend": snapshot.get("backend"),
        "logical_to_physical": [int(q) for q in logical_to_physical],
        "clbit_of_logical_qubit": list(range(len(logical_to_physical))),
        "calibration": dict(snapshot),
        "points": stored_points,
        "circuits": circuits,
        "models_mha": models,
        "naive_mha": None if naive is None else {k: dict(v) for k, v in naive.items()},
    }


def _marginal(distribution: Matrix, bit: int, value: int) -> float:
    return float(sum(distribution[i] for i in range(_STATES) if ((i >> bit) & 1) == value))


def evaluate_block(
    forecast: Mapping[str, Any], counts: Sequence[Mapping[str, int]]
) -> dict[str, Any]:
    """A blokk kiértékelése: a commitolt előrejelzés és a mért gyakoriságok rögzített függvénye.

    Szabad paramétere nincs. Az **MS-előtte** kizárólag a 8192 lövéses (``cal_before``)
    kalibráció mátrixát használja, az **MS-együtt** a két kalibráció összevont gyakoriságait.
    A H12 modelljét a protokoll ``h12_model`` kulcsa nevezi meg (a pilot után, a terv 8.4
    előre kimondott szabálya szerint: MS-együtt, mert a szolgáltató nem a beküldés sorrendjében
    futtat). A ``delta_mha`` a gép nyers hibája mínusz a modell hibája.
    """
    circuits = list(forecast["circuits"])
    if len(counts) != len(circuits):
        raise ValueError(
            f"a(z) {len(circuits)} áramkörhöz {len(counts)} gyakoriságtábla érkezett "
            "(a blokk 17 áramkörből áll)"
        )
    index_of: dict[str, list[int]] = {}
    for entry in circuits:
        index_of.setdefault(str(entry["role"]), []).append(int(entry["index"]))
    before = [counts[i] for i in index_of["cal_before"]]
    after = [counts[i] for i in index_of["cal_after"]]
    pre = [np.asarray(c["pre_readout_distribution"], dtype=np.float64) for c in circuits]
    measured = [counts_to_distribution(c) for c in counts]

    physical = [int(q) for q in forecast["logical_to_physical"]]
    snapshot = forecast["calibration"]
    own_before = assignment_matrix(before)
    matrices: dict[str, Matrix] = {
        "before": own_before,
        "after": assignment_matrix(after),
        "pooled": pooled_assignment_matrix(before, after),
        "factorized": factorized_assignment_matrix(own_before),
        "MK": published_assignment_matrix(snapshot, physical, asymmetric=False),
        "MKa": published_assignment_matrix(snapshot, physical, asymmetric=True),
    }
    model_matrix: dict[str, Matrix | None] = {
        "MS-előtte": matrices["before"],
        "MS-együtt": matrices["pooled"],
        "MSf": matrices["factorized"],
        "MK": matrices["MK"],
        "MKa": matrices["MKa"],
        "no_readout": None,
    }

    hardware: dict[str, dict[str, Any]] = {}
    models: dict[str, dict[str, float]] = {name: {} for name in model_matrix}
    delta: dict[str, dict[str, float]] = {name: {} for name in model_matrix}
    for point in forecast["points"]:
        key = _bond_key(point["bond_length"])
        z_index, x_index = h2_indices(circuits, point["bond_length"])
        labels, coeffs = point["pauli_labels"], point["pauli_coeffs"]
        raw_energy = energy_from_distributions(labels, coeffs, measured[z_index], measured[x_index])
        mitigated_energy = energy_from_distributions(
            labels,
            coeffs,
            mitigate(own_before, measured[z_index]),
            mitigate(own_before, measured[x_index]),
        )
        raw = energy_error_mha(raw_energy, point)
        hardware[key] = {
            "pauli": pauli_expectations(labels, measured[z_index], measured[x_index]),
            "energy_ha": raw_energy + float(point["energy_offset_ha"]),
            "raw_mha": raw,
            "mitigated_mha": energy_error_mha(mitigated_energy, point),
        }
        for name, matrix in model_matrix.items():
            value = model_error_mha(point, matrix, pre[z_index], pre[x_index])
            models[name][key] = value
            delta[name][key] = raw - value

    mirror_index = index_of["mirror"][0]
    echo_index, t1_index = index_of["echo"][0], index_of["t1"][0]
    echo_mitigated = mitigate(own_before, measured[echo_index])
    t1_mitigated = mitigate(own_before, measured[t1_index])
    bits = range(len(physical))
    checks = {
        "cal_before": calibration_self_check(before),
        "cal_after": calibration_self_check(after),
    }
    return {
        "self_check": {**checks, "passed": all(checks["cal_before"] + checks["cal_after"])},
        "readout_matrices": {name: matrix.tolist() for name, matrix in matrices.items()},
        "hardware": hardware,
        "models_mha": models,
        "delta_mha": delta,
        "mirror": {
            "measured_return": float(measured[mirror_index][0]),
            "mitigated_return": float(mitigate(own_before, measured[mirror_index])[0]),
            "model_return": float(apply_readout(own_before, pre[mirror_index])[0]),
            "model_return_pre_readout": float(pre[mirror_index][0]),
        },
        "coherence": {
            "echo": {
                "measured_p0": [_marginal(measured[echo_index], b, 0) for b in bits],
                "mitigated_p0": [_marginal(echo_mitigated, b, 0) for b in bits],
                "model_p0": [_marginal(pre[echo_index], b, 0) for b in bits],
            },
            "t1": {
                "measured_p1": [_marginal(measured[t1_index], b, 1) for b in bits],
                "mitigated_p1": [_marginal(t1_mitigated, b, 1) for b in bits],
                "model_p1": [_marginal(pre[t1_index], b, 1) for b in bits],
            },
        },
    }


# --- a job belső sorrendje (terv 5.5, R1) -------------------------------------------------------


def calibration_precedes_measurement(
    plan: Sequence[CircuitSpec], spans: Sequence[Mapping[str, Any]] | None
) -> bool | None:
    """A végrehajtási időszakaszok alapján a mérés előtti kalibráció megelőzte-e a H₂-mérést.

    Args:
        spans: Időszakaszonként ``start``, ``stop`` (ISO-időbélyeg) és ``pub_indices``.

    Returns:
        ``True``/``False``, ha eldönthető; ``None``, ha nem (nincs adat, egy időszakasz a
        kalibrációt és a mérést együtt fedi, vagy nem minden áramkör szerepel) — ekkor a
        befagyasztás az MS-együtt mátrixot rögzíti a H12 modelljének (terv 8.4).
    """
    if not spans:
        return None
    calibration = {s.index for s in plan if s.role == "cal_before"}
    measurement = {s.index for s in plan if s.role == "h2"}
    seen_calibration: set[int] = set()
    seen_measurement: set[int] = set()
    stops: list[_dt.datetime] = []
    starts: list[_dt.datetime] = []
    for span in spans:
        pubs = {int(i) for i in span["pub_indices"]}
        if pubs & calibration and pubs & measurement:
            return None
        if pubs & calibration:
            seen_calibration |= pubs & calibration
            stops.append(_dt.datetime.fromisoformat(str(span["stop"])))
        if pubs & measurement:
            seen_measurement |= pubs & measurement
            starts.append(_dt.datetime.fromisoformat(str(span["start"])))
    if seen_calibration != calibration or seen_measurement != measurement:
        return None
    return max(stops) <= min(starts)
