"""Fázis 12 — az elemzés (H12, megállási szabály, F1–F8) szintetikus adaton (K6, AC-12.3).

A ``vqebd.heron_jit_analysis`` a sorozat **előtt** készült; a tesztek ismert tulajdonságú,
mesterséges blokkokon ellenőrzik a ``phase_12.md`` 7–8. fejezetének szabályait.

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pytest
from numpy.typing import NDArray
from scipy import stats

from vqebd import heron_jit as jit
from vqebd import heron_jit_analysis as ana

pytestmark = pytest.mark.unit

BONDS = ("0.735", "1.5", "2.0")
MODEL = "MS-együtt"


def _block(number: int, deltas: dict[str, float], model: str = MODEL) -> dict[str, Any]:
    return {"block": f"J{number}", "evaluation": {"delta_mha": {model: dict(deltas)}}}


def _series(values: dict[str, list[float]]) -> list[dict[str, Any]]:
    count = len(next(iter(values.values())))
    return [_block(i + 1, {b: values[b][i] for b in values}) for i in range(count)]


def _alternating(mean: float, amplitude: float, count: int = 24) -> list[float]:
    return [mean + (amplitude if i % 2 == 0 else -amplitude) for i in range(count)]


# --- H12 (terv 8.1) ---------------------------------------------------------------------------


def test_h12_is_equivalent_when_all_three_intervals_fit_in_the_band() -> None:
    blocks = _series({b: _alternating(0.5, 2.0) for b in BONDS})
    result = ana.h12(blocks, model=MODEL, delta=3.0, confidence=0.90, planned=24)
    assert result["decision"] == "equivalent" and result["evaluable"] is True
    assert result["model"] == MODEL and result["blocks"] == [f"J{i}" for i in range(1, 25)]
    geometry = result["geometries"]["0.735"]
    half = stats.t.ppf(0.95, 23) * np.std(_alternating(0.5, 2.0), ddof=1) / math.sqrt(24)
    assert geometry["mean"] == pytest.approx(0.5)
    assert geometry["ci_high"] == pytest.approx(0.5 + half)
    assert geometry["equivalent"] is True
    assert geometry["rmse"] == pytest.approx(math.sqrt(0.25 + 4.0))
    assert geometry["share_within_delta"] == 1.0 and geometry["max_abs"] == pytest.approx(2.5)


def test_h12_is_partial_with_two_and_rejected_with_fewer_geometries() -> None:
    good, bad = _alternating(0.5, 2.0), _alternating(3.5, 2.0)
    partial = ana.h12(
        _series({"0.735": bad, "1.5": good, "2.0": good}), model=MODEL, delta=3.0, planned=24
    )
    rejected = ana.h12(
        _series({"0.735": bad, "1.5": bad, "2.0": good}), model=MODEL, delta=3.0, planned=24
    )
    assert partial["decision"] == "partial" and rejected["decision"] == "rejected"
    assert partial["geometries"]["0.735"]["equivalent"] is False


def test_a_wide_interval_is_not_equivalent_even_with_a_zero_mean() -> None:
    blocks = _series({b: _alternating(0.0, 9.0) for b in BONDS})
    assert ana.h12(blocks, model=MODEL, delta=3.0, planned=24)["decision"] == "rejected"


def test_a_shortened_series_is_evaluated_only_from_sixteen_blocks() -> None:
    """Terv 7/6: külső ok miatt rövidebb sorozat legalább 16 blokkal értékelhető."""
    sixteen = _series({b: _alternating(0.5, 1.0, 16) for b in BONDS})
    fifteen = _series({b: _alternating(0.5, 1.0, 15) for b in BONDS})
    short = ana.h12(sixteen, model=MODEL, delta=3.0, planned=24, ended=True)
    assert short["evaluable"] is True and short["complete"] is False and short["ended"] is True
    assert short["decision"] == "equivalent"
    too_short = ana.h12(fifteen, model=MODEL, delta=3.0, planned=24, ended=True)
    assert too_short["evaluable"] is False and too_short["decision"] == "not_evaluable"
    assert too_short["geometries"]["0.735"]["n"] == 15  # leíróként azért közölve


def test_an_unfinished_series_gets_no_verdict_without_a_declared_end() -> None:
    """Terv 7/6: ítélet csak a teljes sorozatból vagy kimondott, külső okú lezárás után születik.

    Enélkül a sorozat akkor volna lezárható, amikor éppen kedvezően áll (opcionális megállás).
    """
    for count in (2, 16, 23):
        running = ana.h12(
            _series({b: _alternating(0.5, 1.0, count) for b in BONDS}),
            model=MODEL,
            delta=3.0,
            planned=24,
        )
        assert running["decision"] == "in_progress" and running["evaluable"] is False
        assert running["ended"] is False and running["complete"] is False
        assert running["geometries"]["0.735"]["n"] == count  # a leíró számok megvannak
    full = _series({b: _alternating(0.5, 1.0, 24) for b in BONDS})
    assert ana.h12(full, model=MODEL, delta=3.0, planned=24)["decision"] == "equivalent"
    # a megállás mindkét esetben erősebb: a megállított sorozat lezárva sem kap ítéletet
    stopped = ana.h12(full[:17], model=MODEL, delta=3.0, planned=24, stopped=True, ended=True)
    assert stopped["decision"] == "not_demonstrable"


def test_h12_and_the_interim_look_need_exactly_the_protocol_geometries() -> None:
    """Két geometriából nem születhet „egyenértékű” ítélet (terv 8.1: mindhárom)."""
    bonds = [0.735, 1.5, 2.0]
    full = _series({b: _alternating(0.5, 1.0) for b in BONDS})
    assert ana.h12(full, model=MODEL, delta=3.0, planned=24, bonds=bonds)["decision"] == (
        "equivalent"
    )
    two = _series({b: _alternating(0.5, 1.0) for b in ("0.735", "1.5")})
    assert ana.h12(two, model=MODEL, delta=3.0, planned=24)["decision"] == "equivalent"  # régen
    with pytest.raises(ana.AnalysisError, match="geometri"):
        ana.h12(two, model=MODEL, delta=3.0, planned=24, bonds=bonds)
    with pytest.raises(ana.AnalysisError, match="geometri"):
        ana.interim_look(two, model=MODEL, after=10, planned=24, bonds=bonds)
    extra = _series({b: _alternating(0.5, 1.0) for b in (*BONDS, "2.5")})
    with pytest.raises(ana.AnalysisError, match="geometri"):
        ana.h12(extra, model=MODEL, delta=3.0, planned=24, bonds=bonds)
    one_short = [dict(b) for b in full]
    one_short[7] = _block(8, {"0.735": 0.1, "1.5": 0.1})  # egyetlen blokkból hiányzik a 2,0 Å
    with pytest.raises(ana.AnalysisError, match="J8"):
        ana.h12(one_short, model=MODEL, delta=3.0, planned=24, bonds=bonds)
    with pytest.raises(ana.AnalysisError, match="J8"):
        ana.interim_look(one_short, model=MODEL, after=10, planned=24, bonds=bonds)
    # a tervezetten túli blokk nem számít, a hiányossága sem
    beyond = [*full, _block(25, {"0.735": 0.1})]
    assert ana.h12(beyond, model=MODEL, delta=3.0, planned=24, bonds=bonds)["decision"] == (
        "equivalent"
    )


def test_each_geometry_gets_a_three_way_label() -> None:
    """Az „elutasítva” két külön esetet takar: kimutatott eltérést és el nem dönthetőt."""
    values = {
        "0.735": _alternating(0.5, 2.0),  # az intervallum a sávban
        "1.5": _alternating(6.0, 2.0),  # az intervallum teljesen a sávon kívül
        "2.0": _alternating(2.8, 2.0),  # az intervallum átlóg a sáv szélén
    }
    result = ana.h12(_series(values), model=MODEL, delta=3.0, planned=24)
    labels = {b: g["classification"] for b, g in result["geometries"].items()}
    assert labels == {"0.735": "equivalent", "1.5": "not_equivalent", "2.0": "inconclusive"}
    assert result["decision"] == "rejected"  # a döntési szabály változatlan
    negative = ana.h12(
        _series({b: _alternating(-6.0, 2.0) for b in BONDS}), model=MODEL, delta=3.0, planned=24
    )
    assert negative["geometries"]["1.5"]["classification"] == "not_equivalent"
    wide = ana.h12(
        _series({b: _alternating(0.0, 9.0) for b in BONDS}), model=MODEL, delta=3.0, planned=24
    )
    assert wide["geometries"]["1.5"]["classification"] == "inconclusive"


def test_blocks_beyond_the_planned_number_do_not_enter_the_test() -> None:
    values = {b: [*_alternating(0.5, 2.0), 40.0] for b in BONDS}
    result = ana.h12(_series(values), model=MODEL, delta=3.0, planned=24)
    assert result["decision"] == "equivalent" and len(result["blocks"]) == 24


def test_h12_is_not_demonstrable_once_the_interim_look_stopped_the_series() -> None:
    """Terv 7/3: megállás után az ítélet „nem igazolható” — a további blokkok csak kiegészítők.

    A sorozat itt önmagában „egyenértékű” volna; a megállás ezt nem engedi kimondani.
    """
    blocks = _series({b: _alternating(0.5, 2.0) for b in BONDS})
    free = ana.h12(blocks, model=MODEL, delta=3.0, planned=24)
    stopped = ana.h12(blocks, model=MODEL, delta=3.0, planned=24, stopped=True)
    assert free["decision"] == "equivalent" and free["stopped_by_interim_look"] is False
    assert stopped["decision"] == "not_demonstrable"
    assert stopped["stopped_by_interim_look"] is True
    assert stopped["geometries"] == free["geometries"]  # a leíró számok változatlanul közölve
    short = ana.h12(blocks[:10], model=MODEL, delta=3.0, planned=24, stopped=True)
    assert short["decision"] == "not_demonstrable"


# --- megállási szabály (terv 7.) --------------------------------------------------------------


def _with_sd(sd: float, count: int = 10, mean: float = 0.0) -> list[float]:
    base = np.array(_alternating(0.0, 1.0, count))
    return [float(x) for x in mean + base * sd / np.std(base, ddof=1)]


def test_interim_look_uses_the_documented_numbers() -> None:
    quiet = _series({b: _with_sd(2.0) for b in BONDS})
    look = ana.interim_look(quiet, model=MODEL, after=10, planned=24, delta=3.0)
    assert look["ucl_factor"] == pytest.approx(1.29, abs=0.005)
    assert look["critical_sd"] == pytest.approx(6.6, abs=0.05)
    assert look["stop"] is False
    assert ana.interim_look(quiet, model=MODEL, after=10, planned=20, delta=3.0)[
        "critical_sd"
    ] == pytest.approx(6.0, abs=0.05)


def test_interim_look_stops_exactly_above_the_threshold_on_any_geometry() -> None:
    critical = ana.interim_look(
        _series({b: _with_sd(1.0) for b in BONDS}), model=MODEL, after=10, planned=24, delta=3.0
    )["critical_sd"]
    below = {"0.735": _with_sd(critical * 0.999), "1.5": _with_sd(2.0), "2.0": _with_sd(2.0)}
    above = {"0.735": _with_sd(2.0), "1.5": _with_sd(2.0), "2.0": _with_sd(critical * 1.001)}
    assert (
        ana.interim_look(_series(below), model=MODEL, after=10, planned=24, delta=3.0)["stop"]
        is False
    )
    stopped = ana.interim_look(_series(above), model=MODEL, after=10, planned=24, delta=3.0)
    assert stopped["stop"] is True and stopped["geometries"]["2.0"]["stop"] is True
    assert stopped["geometries"]["0.735"]["stop"] is False


def test_interim_look_ignores_the_mean_and_later_blocks() -> None:
    shifted = {b: [*_with_sd(2.0, mean=25.0), 500.0, -500.0] for b in BONDS}
    look = ana.interim_look(_series(shifted), model=MODEL, after=10, planned=24, delta=3.0)
    assert look["stop"] is False and look["blocks"] == [f"J{i}" for i in range(1, 11)]
    with pytest.raises(ana.AnalysisError, match="10"):
        ana.interim_look(
            _series({b: _with_sd(2.0, 9) for b in BONDS}), model=MODEL, after=10, planned=24
        )


# --- modell-létra és származtatott modellek (F2, F4) -------------------------------------------

LABELS = ["II", "IZ", "ZI", "ZZ", "XX"]
COEFFS = [-1.05237, 0.39794, -0.39794, -0.01128, 0.18093]
_PAULI = {"I": np.eye(2), "X": np.array([[0.0, 1.0], [1.0, 0.0]]), "Z": np.diag([1.0, -1.0])}
_HAMILTONIAN = sum(
    c * np.kron(_PAULI[label[0]], _PAULI[label[1]]) for label, c in zip(LABELS, COEFFS, strict=True)
)
POINT: dict[str, Any] = {
    "bond_length": 0.735,
    "theta_star": [0.0, 0.0, -0.11],
    "pauli_labels": LABELS,
    "pauli_coeffs": COEFFS,
    "energy_offset_ha": 0.71997,
    # az egzakt érték a (kerekített) együtthatók alapállapota — a valódi előrejelzés-fájlban is
    # ez teljesül (a pilotban 1e-9 mHa-en belül), és az MS-ideális modell erre épít
    "full_ci_ha": float(np.linalg.eigvalsh(_HAMILTONIAN)[0]) + 0.71997,
}
SNAPSHOT = {
    "backend": "ibm_test",
    "last_update_date": "2026-12-09T06:00:00+00:00",
    "qubits": {
        "1": {"measure_error": 0.012, "prob_meas1_prep0": 0.005, "prob_meas0_prep1": 0.018},
        "2": {"measure_error": 0.005, "prob_meas1_prep0": 0.002, "prob_meas0_prep1": 0.008},
    },
}
BIG = 100_000_000


def _single(p10: float, p01: float) -> NDArray[np.float64]:
    return np.array([[1 - p10, p01], [p10, 1 - p01]])


def _pre(spec: jit.CircuitSpec, tilt: float = 0.0) -> list[float]:
    if spec.prepared_state is not None:
        return [1.0 if i == spec.prepared_state else 0.0 for i in range(4)]
    if spec.role == "h2" and spec.basis == "Z":
        return [0.004, 0.972 - tilt, 0.020 + tilt, 0.004]
    if spec.role == "h2":
        return [0.27, 0.23, 0.23, 0.27]
    if spec.role == "mirror":
        return [0.970, 0.012, 0.012, 0.006]
    return [0.90, 0.04, 0.05, 0.01] if spec.role == "echo" else [0.02, 0.13, 0.15, 0.70]


def _full_block(
    number: int,
    device: NDArray[np.float64],
    *,
    tilt: float = 0.0,
    name: str | None = None,
    bonds: tuple[float, ...] = (0.735, 1.5, 2.0),
    device_after: NDArray[np.float64] | None = None,
) -> dict[str, Any]:
    """Teljes blokk a valódi kiértékelővel: a „gép” kiolvasása ``device``, kapurésze ``tilt``.

    ``device_after``: a 2048 lövéses („utáni”) kalibráló készlet alatt érvényes kiolvasás, ha
    eltér (a pilotban a két készlet nem egyezett).
    """
    plan = jit.block_plan(number)
    points = [{**POINT, "bond_length": b} for b in bonds]
    forecast = jit.build_forecast(
        block=name or f"J{number}",
        plan=plan,
        digests=[f"{s.index:064x}" for s in plan],
        distributions=[np.array(_pre(s)) for s in plan],
        points=points,
        snapshot=SNAPSHOT,
        logical_to_physical=[1, 2],
        created_utc="2026-12-09T12:00:00Z",
        vqebd_version="1.1.0",
        naive=None,
    )
    counts = [
        {
            format(i, "02b"): round(float(p) * BIG)
            for i, p in enumerate(
                (device_after if device_after is not None and s.role == "cal_after" else device)
                @ _pre(s, tilt)
            )
        }
        for s in plan
    ]
    return {
        "block": forecast["block"],
        "evaluation": jit.evaluate_block(forecast, counts),
        "forecast_data": forecast,
        "circuits": [{"shots": s.shots, "counts": c} for s, c in zip(plan, counts, strict=True)],
    }


def test_model_ladder_summarises_every_model_per_geometry() -> None:
    blocks = [_full_block(n, np.kron(_single(0.03, 0.08), _single(0.02, 0.10))) for n in (1, 2, 3)]
    ladder = ana.model_ladder(blocks, delta=3.0, confidence=0.90)
    assert {"MS-előtte", "MS-együtt", "MSf", "MK", "MKa", "no_readout"} <= set(ladder)
    own = ladder["MS-előtte"]["0.735"]
    assert own["n"] == 3 and own["mean"] == pytest.approx(0.0, abs=1e-3)
    assert own["share_within_delta"] == 1.0
    assert abs(ladder["MK"]["0.735"]["mean"]) > 5.0 and ladder["MK"]["0.735"]["rmse"] > 5.0


def test_naive_forecasts_use_only_earlier_blocks() -> None:
    device = np.kron(_single(0.03, 0.08), _single(0.02, 0.10))
    blocks = ana.add_derived_models(
        [_full_block(n, device, tilt=0.01 * n) for n in (1, 2, 3)], reference=None
    )
    raw = [b["evaluation"]["hardware"]["0.735"]["raw_mha"] for b in blocks]
    delta = [b["evaluation"]["delta_mha"] for b in blocks]
    assert "N-előző" not in delta[0]  # az első blokknak nincs előzménye
    assert delta[1]["N-előző"]["0.735"] == pytest.approx(raw[1] - raw[0])
    assert delta[2]["N-előző"]["0.735"] == pytest.approx(raw[2] - raw[1])
    assert delta[2]["N-átlag"]["0.735"] == pytest.approx(raw[2] - (raw[0] + raw[1]) / 2)


def test_lagged_models_apply_an_older_calibration_to_the_current_block() -> None:
    """MS-k: a k blokkal korábbi saját mátrix a mostani blokk kiolvasás előtti eloszlásán (F4)."""
    old = np.kron(_single(0.03, 0.08), _single(0.02, 0.10))
    new = np.kron(_single(0.06, 0.02), _single(0.01, 0.15))
    blocks = ana.add_derived_models(
        [_full_block(1, old), _full_block(2, old), _full_block(3, new)], reference=None
    )
    assert blocks[1]["evaluation"]["delta_mha"]["MS-1"]["0.735"] == pytest.approx(0.0, abs=1e-3)
    assert abs(blocks[2]["evaluation"]["delta_mha"]["MS-1"]["0.735"]) > 1.0  # a kiolvasás változott
    assert blocks[2]["evaluation"]["delta_mha"]["MS-2"]["0.735"] == pytest.approx(
        blocks[2]["evaluation"]["delta_mha"]["MS-1"]["0.735"]
    )
    assert "MS-1" not in blocks[0]["evaluation"]["delta_mha"]
    validity = ana.calibration_validity(blocks)
    assert validity["by_lag"]["1"]["pairs"] == 2 and validity["by_lag"]["2"]["pairs"] == 1
    assert validity["by_lag"]["1"]["readout_change_pp"] > 0.5


def test_fixed_gate_model_uses_the_reference_forecast() -> None:
    device = np.kron(_single(0.03, 0.08), _single(0.02, 0.10))
    reference = _full_block(0, device, name="P0")["forecast_data"]
    drifted = _full_block(1, device, tilt=0.02)  # a gép kapurésze eltér az előrejelzéstől
    blocks = ana.add_derived_models([drifted], reference=reference)
    delta = blocks[0]["evaluation"]["delta_mha"]
    assert delta["MS-fix"]["0.735"] == pytest.approx(delta["MS-előtte"]["0.735"], abs=1e-6)
    assert abs(delta["MS-fix"]["0.735"]) > 1.0


# --- szórás-felbontás (F6) ---------------------------------------------------------------------


def test_shot_noise_follows_the_multinomial_formula() -> None:
    """Egyetlen ZZ-tagra: Var = c² · (1 − ⟨ZZ⟩²) / lövés."""
    z = np.array([0.4, 0.1, 0.1, 0.4])
    se = ana.shot_noise_mha(["ZZ"], [0.5], z, np.full(4, 0.25), shots_z=1000, shots_x=1000)
    assert se == pytest.approx(0.5 * math.sqrt((1 - 0.6**2) / 1000) * 1e3)
    both = ana.shot_noise_mha(["ZZ", "XX"], [0.5, 0.2], z, z, shots_z=1000, shots_x=4000)
    expected = math.hypot(0.5 * math.sqrt(0.64 / 1000), 0.2 * math.sqrt(0.64 / 4000)) * 1e3
    assert both == pytest.approx(expected)


def test_shot_noise_matches_sampled_energies_for_a_full_hamiltonian() -> None:
    """Több, egymással korreláló tag (ZI, IZ, ZZ, XX): a képlet a mintavételezett szórást adja."""
    labels, coeffs = ["II", "IZ", "ZI", "ZZ", "XX"], [-1.0, 0.4, -0.4, -0.01, 0.18]
    z, x = np.array([0.02, 0.90, 0.05, 0.03]), np.array([0.30, 0.22, 0.20, 0.28])
    rng = np.random.default_rng(7)
    sampled = [
        jit.energy_from_distributions(
            labels, coeffs, rng.multinomial(2048, z) / 2048, rng.multinomial(1024, x) / 1024
        )
        for _ in range(4000)
    ]
    formula = ana.shot_noise_mha(labels, coeffs, z, x, shots_z=2048, shots_x=1024)
    assert formula == pytest.approx(float(np.std(sampled, ddof=1)) * 1e3, rel=0.05)


def test_lag_one_autocorrelation_tells_trend_from_alternation() -> None:
    alternating = ana.lag_one_autocorrelation(_alternating(0.0, 1.0, 12))
    trend = ana.lag_one_autocorrelation([float(i) for i in range(12)])
    assert alternating is not None and alternating < -0.8
    assert trend is not None and trend > 0.6
    assert ana.lag_one_autocorrelation([1.0, 1.0, 1.0]) is None


def test_variance_decomposition_separates_shot_noise_from_real_spread() -> None:
    device = np.kron(_single(0.03, 0.08), _single(0.02, 0.10))
    blocks = [_full_block(n, device, tilt=0.004 * (n % 2)) for n in range(1, 9)]
    parts = ana.variance_decomposition(blocks, model="MS-előtte")["0.735"]
    assert parts["n"] == 8 and parts["sd_observed"] > 0.5
    # a mesterséges gép zajosabb a valódinál (pilot: 3,2 mHa, terv E4: ~3 mHa)
    assert 3.5 < parts["shot_noise_sd"] < 5.0
    assert 0.0 < parts["calibration_noise_sd"] < parts["shot_noise_sd"]
    explained = parts["shot_noise_sd"] ** 2 + parts["calibration_noise_sd"] ** 2
    assert parts["excess_sd"] == pytest.approx(
        math.sqrt(max(0.0, parts["sd_observed"] ** 2 - explained))
    )


# --- kiolvasás: saját ↔ közölt (F1), híd (F7), friss kalibráció (F8) ---------------------------


def test_readout_comparison_reports_own_and_published_per_direction() -> None:
    device = np.kron(_single(0.06, 0.01), _single(0.02, 0.10))
    rows = ana.readout_comparison([_full_block(1, device)])
    first = next(r for r in rows if r["physical_qubit"] == 1)
    assert first["block"] == "J1"
    assert first["own_p10"] == pytest.approx(0.02, abs=1e-6)
    assert first["own_p01"] == pytest.approx(0.10, abs=1e-6)
    assert first["published_p10"] == 0.005 and first["published_p01"] == 0.018
    second = next(r for r in rows if r["physical_qubit"] == 2)
    assert second["own_p10"] == pytest.approx(0.06, abs=1e-6)


def test_bridge_comparison_pairs_sampler_and_estimator_values() -> None:
    pilot = {
        "evaluation": {
            "hardware": {"0.735": {"raw_mha": 27.7, "mitigated_mha": 12.9}},
        },
        "bridge": {"hardware_mha": {"raw": {"0.735": 22.9}, "trex": {"0.735": 6.4}}},
    }
    bridge = ana.bridge_comparison(pilot)
    assert bridge is not None
    assert bridge["0.735"]["sampler_minus_estimator_raw"] == pytest.approx(4.8)
    assert bridge["0.735"]["own_mitigation_minus_trex"] == pytest.approx(6.5)
    assert ana.bridge_comparison({"evaluation": {"hardware": {}}, "bridge": None}) is None


def test_fresh_calibration_subset_keeps_only_blocks_up_to_the_age_limit() -> None:
    blocks = _series({b: _alternating(0.5, 1.0, 20) for b in BONDS})
    ages = {f"J{i}": (10.0 if i <= 17 else 100.0) for i in range(1, 21)}
    subset = ana.fresh_calibration_subset(blocks, ages, model=MODEL, delta=3.0, max_age_hours=48.0)
    assert subset["blocks"] == [f"J{i}" for i in range(1, 18)]
    assert subset["geometries"]["0.735"]["n"] == 17
    assert subset["unknown_age"] == []


# --- hibaköltségvetés (F3), tükör és koherencia (F5), a job belső sorrendje ---------------------


def test_error_budget_splits_the_raw_error_into_readout_and_gate_parts() -> None:
    """F3: nyers = kiolvasási rész + kapu- és koherenciarész, a hardveren és a modellben."""
    device = np.kron(_single(0.03, 0.08), _single(0.02, 0.10))
    blocks = [_full_block(n, device, tilt=0.02) for n in (1, 2, 3)]
    budget = ana.error_budget(blocks)["0.735"]
    hardware = blocks[0]["evaluation"]["hardware"]["0.735"]
    energy = budget["energy_mha"]
    assert energy["hardware_raw"] == pytest.approx(hardware["raw_mha"])
    assert energy["hardware_readout_part"] + energy["hardware_gate_part"] == pytest.approx(
        energy["hardware_raw"]
    )
    assert energy["model_readout_part"] + energy["model_gate_part"] == pytest.approx(
        energy["model_raw"]
    )
    # a két rés összege a gép − modell eltérés; a kapurész eltérése a tesztgépben szándékos
    delta = blocks[0]["evaluation"]["delta_mha"]["MS-együtt"]["0.735"]
    assert energy["readout_gap"] + energy["gate_gap"] == pytest.approx(delta)
    assert abs(energy["gate_gap"]) > 1.0
    exact = ana.error_budget([_full_block(1, device)])["0.735"]["energy_mha"]
    assert exact["readout_gap"] == pytest.approx(0.0, abs=1e-3)  # egyező gép és modell: nincs rés
    assert exact["gate_gap"] == pytest.approx(0.0, abs=1e-3)
    terms = budget["terms"]
    assert set(terms) == {"IZ", "ZI", "ZZ", "XX"}  # az II tag állandó, nincs benne
    assert sum(t["gate_gap_mha"] for t in terms.values()) == pytest.approx(energy["gate_gap"])
    assert sum(t["readout_gap_mha"] for t in terms.values()) == pytest.approx(energy["readout_gap"])
    assert terms["ZZ"]["hardware_raw"] == pytest.approx(hardware["pauli"]["ZZ"])


def test_mirror_and_coherence_summary_compares_device_and_model() -> None:
    """F5: a visszatérési hiány és a koherencia-próba a modell jóslata mellett, blokkátlagban."""
    device = np.kron(_single(0.03, 0.08), _single(0.02, 0.10))
    blocks = [_full_block(n, device) for n in (1, 2)]
    summary = ana.mirror_and_coherence(blocks)
    mirror = blocks[0]["evaluation"]["mirror"]
    assert summary["blocks"] == ["J1", "J2"]
    assert summary["mirror"]["device_deficit"] == pytest.approx(1 - mirror["mitigated_return"])
    assert summary["mirror"]["model_deficit"] == pytest.approx(
        1 - mirror["model_return_pre_readout"]
    )
    assert summary["mirror"]["gap"] == pytest.approx(0.0, abs=1e-4)
    assert len(summary["echo"]["gap"]) == 2 and len(summary["t1"]["gap"]) == 2
    assert summary["t1"]["gap"][0] == pytest.approx(0.0, abs=1e-4)


def _spans(*groups: list[int]) -> list[dict[str, Any]]:
    return [
        {
            "start": f"2026-12-09T13:28:{10 * i:02d}",
            "stop": f"2026-12-09T13:28:{10 * i + 5:02d}",
            "pub_indices": list(g),
        }
        for i, g in enumerate(groups)
    ]


def test_execution_order_reports_whether_calibration_shared_the_span_with_h2() -> None:
    """A pilot tanulsága: a szolgáltató nem a beküldés sorrendjében futtat (IBM-dokumentáció)."""
    interleaved = {
        "block": "J1",
        "job": {"execution_spans": _spans([10], [11, 12, 13, 14, 15, 16], list(range(10)))},
    }
    separate = {
        "block": "J2",
        "job": {
            "execution_spans": _spans(
                [0, 1, 2, 3], [4, 5, 6, 7, 8, 9], [10, 11, 12, 13, 14, 15, 16]
            )
        },
    }
    unknown = {"block": "J3", "job": {"execution_spans": None}}
    rows = ana.execution_order([interleaved, separate, unknown])
    assert rows[0]["cal_before_shares_span_with_h2"] is True
    assert rows[0]["cal_after_shares_span_with_h2"] is False
    assert rows[0]["span_of_role"]["mirror"] == [0] and rows[0]["span_of_role"]["h2"] == [2]
    assert rows[0]["max_gap_cal_before_to_h2_s"] == pytest.approx(0.0)
    assert rows[1]["cal_before_shares_span_with_h2"] is False
    assert rows[1]["max_gap_cal_before_to_h2_s"] == pytest.approx(5.0)  # a szakaszok közti szünet
    assert rows[2]["cal_before_shares_span_with_h2"] is None


# --- előre megnevezett érzékenységi vizsgálatok (terv 6., 12. R10) ----------------------------


def _noisy(mean: float, sd: float, count: int = 24, seed: int = 5) -> list[float]:
    return [float(v) for v in np.random.default_rng(seed).normal(mean, sd, count)]


def _two_models(
    primary: dict[str, list[float]], alternative: dict[str, list[float]]
) -> list[dict[str, Any]]:
    count = len(next(iter(primary.values())))
    return [
        {
            "block": f"J{i + 1}",
            "evaluation": {
                "delta_mha": {
                    MODEL: {b: primary[b][i] for b in primary},
                    "MS-előtte": {b: alternative[b][i] for b in alternative},
                }
            },
        }
        for i in range(count)
    ]


def _sensitivity(blocks: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    return ana.sensitivity(
        blocks, model=MODEL, alternative="MS-előtte", delta=3.0, planned=24, **extra
    )


def test_the_alternative_model_is_evaluated_by_the_same_rule_and_compared() -> None:
    """A pilot után a H12 modellje MS-együtt lett; az MS-előtte érzékenységi vizsgálat marad."""
    good = {b: _alternating(0.5, 2.0) for b in BONDS}
    same = _sensitivity(_two_models(good, good))["alternative_model"]
    assert same["model"] == "MS-előtte" and same["concordant"] is True
    assert same["h12"]["decision"] == "equivalent"
    assert same["h12"] == ana.h12(_two_models(good, good), model="MS-előtte", delta=3.0, planned=24)
    bad = {**good, "0.735": _alternating(3.5, 2.0)}
    differs = _sensitivity(_two_models(good, bad))["alternative_model"]
    assert differs["h12"]["decision"] == "partial" and differs["concordant"] is False
    assert differs["primary_decision"] == "equivalent"
    # a befejezetlen sorozatban egyik modell sem kap ítéletet
    running = _sensitivity(_two_models(good, bad)[:12])["alternative_model"]
    assert running["h12"]["decision"] == "in_progress" and running["concordant"] is True


def test_batch_means_interval_matches_a_direct_computation() -> None:
    """Négy egymást követő blokk átlagai: a blokkok közti lassú sodródásra kevésbé érzékeny."""
    values = {b: _noisy(0.4, 3.0, 24, seed=i) for i, b in enumerate(BONDS)}
    batch = _sensitivity(_series(values))["batch_means"]
    assert batch["batch_size"] == 4 and batch["batches"] == 6 and batch["blocks_left_out"] == []
    means = [float(np.mean(values["1.5"][i : i + 4])) for i in range(0, 24, 4)]
    low, high = stats.t.interval(0.90, 5, loc=np.mean(means), scale=stats.sem(means))
    mine = batch["geometries"]["1.5"]
    assert mine["batch_means"] == pytest.approx(means)
    assert mine["mean"] == pytest.approx(float(np.mean(values["1.5"])))
    assert (mine["ci_low"], mine["ci_high"]) == pytest.approx((low, high))
    assert mine["dof"] == 5 and mine["within_delta"] is bool(low > -3.0 and high < 3.0)
    # csonka sorozat: csak teljes négyesek, a maradék megnevezve; a 24 fölötti blokk nem számít
    partial = _sensitivity(_series({b: v[:18] for b, v in values.items()}))["batch_means"]
    assert partial["batches"] == 4 and partial["blocks_left_out"] == ["J17", "J18"]
    longer = _sensitivity(_series({b: [*v, 99.0] for b, v in values.items()}))["batch_means"]
    assert longer["geometries"] == batch["geometries"]
    few = _sensitivity(_series({b: v[:7] for b, v in values.items()}))["batch_means"]
    assert few["batches"] == 1 and few["geometries"]["1.5"]["ci_low"] is None


def test_trend_and_autocorrelation_are_reported_per_geometry() -> None:
    drift = [0.2 * i + e for i, e in zip(range(1, 25), _noisy(0.0, 1.0, 24, seed=2), strict=True)]
    values = {"0.735": drift, "1.5": _noisy(0.0, 1.0, 24, seed=3), "2.0": _alternating(0.0, 1.0)}
    serial = _sensitivity(_series(values))["serial_dependence"]["geometries"]
    fit = stats.linregress(range(1, 25), drift)
    half = stats.t.ppf(0.95, 22) * fit.stderr
    mine = serial["0.735"]
    assert mine["trend_slope_per_block"] == pytest.approx(fit.slope)
    assert mine["trend_ci_low"] == pytest.approx(fit.slope - half)
    assert mine["trend_ci_high"] == pytest.approx(fit.slope + half)
    assert mine["trend_excludes_zero"] is True and serial["1.5"]["trend_excludes_zero"] is False
    assert mine["lag_one_autocorrelation"] == pytest.approx(ana.lag_one_autocorrelation(drift))
    assert serial["2.0"]["lag_one_autocorrelation"] < -0.8


def _signed_rank_cdf_by_enumeration(n: int) -> list[float]:
    counts = [0] * (n * (n + 1) // 2 + 1)
    for mask in range(2**n):
        counts[sum(rank for rank in range(1, n + 1) if mask >> (rank - 1) & 1)] += 1
    return [float(v) for v in np.cumsum(counts) / 2**n]


def test_hodges_lehmann_interval_is_the_exact_signed_rank_interval() -> None:
    """Robusztus helyzetbecslés: egy kiugró blokk (a Fázis 11 C1-e +31,9 mHa volt) nem viszi el."""
    data = _noisy(0.6, 2.0, 9, seed=11)
    result = ana.hodges_lehmann(data, confidence=0.90)
    walsh = sorted((data[i] + data[j]) / 2 for i in range(9) for j in range(i, 9))
    assert result["estimate"] == pytest.approx(float(np.median(walsh)))
    cdf = _signed_rank_cdf_by_enumeration(9)
    cut = max(k for k in range(len(cdf)) if cdf[k] <= 0.05)  # P(T ≤ cut) ≤ 5%
    assert (result["ci_low"], result["ci_high"]) == pytest.approx((walsh[cut], walsh[-cut - 1]))
    assert result["achieved_confidence"] == pytest.approx(1.0 - 2.0 * cdf[cut])
    assert 0.90 <= result["achieved_confidence"] < 0.95
    # kettősség a Wilcoxon-próbával: az intervallumon belüli érték nem utasítható el, a kívüli igen
    alpha = 1.0 - result["achieved_confidence"]
    inside = (result["ci_low"] + result["ci_high"]) / 2
    for theta, rejected in ((inside, False), (result["ci_low"] - 0.01, True)):
        p = stats.wilcoxon(np.array(data) - theta, method="exact").pvalue
        assert bool(p <= alpha + 1e-12) is rejected
    for theta in (result["ci_low"] + 1e-6, result["ci_high"] - 1e-6):
        assert stats.wilcoxon(np.array(data) - theta, method="exact").pvalue > alpha
    # a 24 blokkos sorozatban; egy kiugró érték alig mozdítja el, az átlagot igen
    base = _noisy(0.5, 1.5, 24, seed=4)
    spiked = [*base[:-1], 32.0]
    robust = _sensitivity(_series(dict.fromkeys(BONDS, spiked)))["robust_location"]["geometries"]
    calm = ana.hodges_lehmann(base)
    assert abs(robust["1.5"]["hodges_lehmann"] - calm["estimate"]) < 0.3
    assert float(np.mean(spiked)) - float(np.mean(base)) > 1.0
    assert robust["1.5"]["n"] == 24 and robust["1.5"]["within_delta"] is True
    assert (
        ana.hodges_lehmann([1.0, 2.0, 3.0])["ci_low"] is None
    )  # 3 pontból nincs 90%-os intervallum


def test_leave_one_out_names_the_blocks_that_decide_the_verdict() -> None:
    steady = {b: _alternating(0.5, 2.0) for b in BONDS}
    calm = _sensitivity(_series(steady))["leave_one_out"]
    assert calm["rule_decision"] == "equivalent" and calm["decision_changes"] == []
    every = [
        stats.t.interval(0.90, 22, loc=np.mean(rest), scale=stats.sem(rest))
        for rest in (steady["1.5"][:i] + steady["1.5"][i + 1 :] for i in range(24))
    ]
    assert calm["geometries"]["1.5"]["ci_low_min"] == pytest.approx(min(e[0] for e in every))
    assert calm["geometries"]["1.5"]["ci_high_max"] == pytest.approx(max(e[1] for e in every))
    assert calm["geometries"]["1.5"]["always_within_delta"] is True
    # egyetlen kiugró blokk dönti el az ítéletet: nélküle egyenértékű, vele nem
    spiked = {**steady, "0.735": [*_alternating(0.5, 2.0, 23), 40.0]}
    fragile = _sensitivity(_series(spiked))["leave_one_out"]
    assert fragile["rule_decision"] == "partial"
    assert fragile["decision_changes"] == [{"block": "J24", "decision": "equivalent"}]
    assert fragile["geometries"]["0.735"]["always_within_delta"] is False


def test_odd_and_even_blocks_are_contrasted_with_a_welch_interval() -> None:
    """A geometriák sorrendje a blokk párossága szerint váltakozik (terv 5.2)."""
    odd, even = _noisy(1.0, 2.0, 12, seed=8), _noisy(-0.5, 0.7, 12, seed=9)
    woven = [v for pair in zip(odd, even, strict=True) for v in pair]  # J1 páratlan, J2 páros …
    contrast = _sensitivity(_series(dict.fromkeys(BONDS, woven)))["odd_even"]["geometries"]["2.0"]
    welch = stats.ttest_ind(odd, even, equal_var=False)
    interval = welch.confidence_interval(0.90)
    assert contrast["n_odd"] == 12 and contrast["n_even"] == 12
    assert contrast["difference"] == pytest.approx(float(np.mean(odd) - np.mean(even)))
    assert (contrast["ci_low"], contrast["ci_high"]) == pytest.approx((interval.low, interval.high))
    assert contrast["dof"] == pytest.approx(welch.df)


def test_sensitivity_analyses_never_carry_a_verdict_of_their_own() -> None:
    """Mind leíró: a kimenetben a H12 ítélete csak a fő modell szabályából származhat."""
    result = _sensitivity(_two_models(*([{b: _alternating(0.5, 2.0) for b in BONDS}] * 2)))
    assert set(result) == {
        "alternative_model",
        "batch_means",
        "serial_dependence",
        "robust_location",
        "leave_one_out",
        "odd_even",
    }
    assert "decision" not in result["batch_means"] and "decision" not in result["robust_location"]


# --- az ideális kapujú összehasonlító modell (MS-ideális) --------------------------------------


def test_ideal_distributions_are_the_ground_state_in_the_project_bit_convention() -> None:
    """Zaj nélkül a θ*-beli ansatz az alapállapot; az index ``2·b1 + b0`` (jobb betű: 0. qubit)."""
    dist_z, dist_x = ana.ideal_distributions(POINT)
    energy = jit.energy_from_distributions(LABELS, COEFFS, dist_z, dist_x)
    assert jit.energy_error_mha(energy, POINT) == pytest.approx(0.0, abs=1e-9)
    assert sum(dist_z) == pytest.approx(1.0) and sum(dist_x) == pytest.approx(1.0)
    assert int(np.argmax(dist_z)) == 1  # ⟨IZ⟩ < 0 < ⟨ZI⟩: a 0. qubit 1, az 1. qubit 0
    # egyetlen taggal a konvenció közvetlenül látszik: az IZ a 0. qubitre hat
    only_q0 = {**POINT, "pauli_labels": ["IZ", "ZI"], "pauli_coeffs": [1.0, -0.5]}
    only_q0["full_ci_ha"] = -1.5 + POINT["energy_offset_ha"]
    assert ana.ideal_distributions(only_q0)[0] == pytest.approx([0.0, 1.0, 0.0, 0.0])
    flipped = {**only_q0, "pauli_coeffs": [-0.5, 1.0]}
    assert ana.ideal_distributions(flipped)[0] == pytest.approx([0.0, 0.0, 1.0, 0.0])
    with_x = {**POINT, "pauli_labels": ["XI", "IX"], "pauli_coeffs": [1.0, -0.5]}
    with_x["full_ci_ha"] = -1.5 + POINT["energy_offset_ha"]
    assert ana.ideal_distributions(with_x)[1] == pytest.approx([0.0, 0.0, 1.0, 0.0])


def test_ideal_distributions_refuse_an_inconsistent_or_degenerate_point() -> None:
    wrong = {**POINT, "full_ci_ha": POINT["full_ci_ha"] + 5e-6}  # 0,005 mHa: nem az alapállapot
    with pytest.raises(ana.AnalysisError, match="alapállapot"):
        ana.ideal_distributions(wrong)
    degenerate = {**POINT, "pauli_labels": ["ZZ"], "pauli_coeffs": [1.0]}
    degenerate["full_ci_ha"] = -1.0 + POINT["energy_offset_ha"]
    with pytest.raises(ana.AnalysisError, match="elfajult"):
        ana.ideal_distributions(degenerate)


def test_the_ideal_gate_model_joins_the_ladder_and_shows_what_the_gate_part_adds() -> None:
    """MS-ideális: a saját összevont mátrix a zajmentes eloszláson — szabad paraméter nélkül.

    Ha ez is a sávba esik, az „egyenértékű” ítélet keveset mond a modell kapurészéről.
    """
    device = np.kron(_single(0.03, 0.08), _single(0.02, 0.10))
    blocks = ana.add_derived_models([_full_block(n, device) for n in (1, 2, 3)], reference=None)
    models = blocks[0]["evaluation"]["models_mha"]
    ideal_z, ideal_x = ana.ideal_distributions(POINT)
    pooled = np.array(blocks[0]["evaluation"]["readout_matrices"]["pooled"])
    assert models["MS-ideális"]["0.735"] == pytest.approx(
        jit.model_error_mha(POINT, pooled, ideal_z, ideal_x)
    )
    delta = blocks[0]["evaluation"]["delta_mha"]
    # a „gép” kapurésze pontosan a modellé, ezért a saját modell talál, az ideális kapujú nem
    assert delta["MS-együtt"]["0.735"] == pytest.approx(0.0, abs=1e-3)
    assert delta["MS-ideális"]["0.735"] == pytest.approx(
        models["MS-együtt"]["0.735"] - models["MS-ideális"]["0.735"], abs=1e-3
    )
    assert abs(delta["MS-ideális"]["0.735"]) > 1.0
    assert "MS-ideális" in ana.model_ladder(blocks, delta=3.0)
    contrast = ana.paired_contrast(blocks, model="MS-együtt", others=["MK", "MKa", "MS-ideális"])
    row = contrast["MS-ideális"]["0.735"]
    assert row["n"] == 3 and row["mean"] == pytest.approx(
        -abs(delta["MS-ideális"]["0.735"]), abs=1e-3
    )
    assert row["ci_high"] < 0.0  # a saját modell közelebb van a géphez
    assert set(contrast) == {"MK", "MKa", "MS-ideális"}


def test_paired_contrast_is_the_mean_difference_of_absolute_errors() -> None:
    mine, other = _noisy(0.5, 2.0, 24, seed=1), _noisy(3.0, 2.0, 24, seed=2)
    blocks = [
        {"block": f"J{i + 1}", "evaluation": {"delta_mha": {MODEL: {"1.5": a}, "MK": {"1.5": b}}}}
        for i, (a, b) in enumerate(zip(mine, other, strict=True))
    ]
    row = ana.paired_contrast(blocks, model=MODEL, others=["MK", "MKa"])["MK"]["1.5"]
    diffs = np.abs(mine) - np.abs(other)
    low, high = stats.t.interval(0.90, 23, loc=diffs.mean(), scale=stats.sem(diffs))
    assert row["mean"] == pytest.approx(float(diffs.mean()))
    assert (row["ci_low"], row["ci_high"]) == pytest.approx((low, high))
    assert ana.paired_contrast(blocks, model=MODEL, others=["MKa"])["MKa"] == {}


# --- a két saját kalibráló készlet egyezése (F4) -----------------------------------------------


def test_calibration_homogeneity_is_the_chi_square_test_of_the_two_sets() -> None:
    """A pilotban a job két saját kalibráló készlete kimutathatóan eltért (p ≈ 0,02)."""
    device = np.kron(_single(0.03, 0.08), _single(0.02, 0.10))
    same = ana.calibration_homogeneity([_full_block(1, device), _full_block(2, device)])
    assert same["blocks"][0]["chi2"] == pytest.approx(0.0, abs=1e-9)
    assert same["blocks"][0]["dof"] == 12 and same["blocks"][0]["p_value"] == pytest.approx(1.0)
    assert same["series"]["dof"] == 24 and same["series"]["p_value"] == pytest.approx(1.0)
    drifted = np.kron(_single(0.031, 0.08), _single(0.02, 0.10))
    block = _full_block(1, device, device_after=drifted)
    # valódi lövésszámokkal: a nagy mesterséges darabszám minden eltérést szignifikánssá tenne
    forecast = block["forecast_data"]
    rng = np.random.default_rng(12)
    for entry, measured in zip(forecast["circuits"], block["circuits"], strict=True):
        if entry["role"] in ("cal_before", "cal_after"):
            probabilities = jit.counts_to_distribution(measured["counts"])
            drawn = rng.multinomial(int(entry["shots"]), probabilities)
            measured["counts"] = {format(i, "02b"): int(v) for i, v in enumerate(drawn) if v}
    block["evaluation"] = jit.evaluate_block(forecast, [c["counts"] for c in block["circuits"]])
    row = ana.calibration_homogeneity([block])["blocks"][0]
    expected_chi2, expected_dof = 0.0, 0
    tables = {
        role: [
            measured["counts"]
            for entry, measured in zip(forecast["circuits"], block["circuits"], strict=True)
            if entry["role"] == role
        ]
        for role in ("cal_before", "cal_after")
    }
    for before, after in zip(tables["cal_before"], tables["cal_after"], strict=True):
        keys = sorted(set(before) | set(after))
        table = [[before.get(k, 0) for k in keys], [after.get(k, 0) for k in keys]]
        chi2, _, dof, _ = stats.chi2_contingency(table, correction=False)
        expected_chi2, expected_dof = expected_chi2 + chi2, expected_dof + dof
    assert row["block"] == "J1" and row["dof"] == expected_dof
    assert row["chi2"] == pytest.approx(expected_chi2)
    assert row["p_value"] == pytest.approx(float(stats.chi2.sf(expected_chi2, expected_dof)))
    assert len(row["per_prepared_state"]) == 4
    assert row["min_expected_count"] > 0.0
    # a modell értéke a két készlettel külön és összevonva
    by_set = row["model_mha"]["0.735"]
    models = block["evaluation"]["models_mha"]
    assert by_set["before"] == pytest.approx(models["MS-előtte"]["0.735"])
    assert by_set["pooled"] == pytest.approx(models["MS-együtt"]["0.735"])
    after = np.array(block["evaluation"]["readout_matrices"]["after"])
    dist_z, dist_x = (
        np.array(_pre(s)) for s in jit.block_plan(1) if s.role == "h2" and s.bond == 0.735
    )
    assert by_set["after"] == pytest.approx(jit.model_error_mha(POINT, after, dist_z, dist_x))


def test_results_are_described_separately_by_execution_span_pattern() -> None:
    """Külön leírás azokra a blokkokra, ahol a kalibráció a H₂-méréssel egy szakaszban futott."""
    shared = _spans([10], [11, 12, 13, 14, 15, 16], list(range(10)))
    apart = _spans([0, 1, 2, 3], [4, 5, 6, 7, 8, 9], [10, 11, 12, 13, 14, 15, 16])
    blocks = []
    for i in range(1, 9):
        block = _block(i, {b: float(i) for b in BONDS})
        block["job"] = {"execution_spans": shared if i <= 5 else (apart if i <= 7 else None)}
        blocks.append(block)
    strata = ana.span_stratification(blocks, model=MODEL, delta=3.0)
    assert strata["shared"]["blocks"] == ["J1", "J2", "J3", "J4", "J5"]
    assert strata["separate"]["blocks"] == ["J6", "J7"] and strata["unknown"]["blocks"] == ["J8"]
    assert strata["shared"]["geometries"]["1.5"]["mean"] == pytest.approx(3.0)
    assert strata["separate"]["geometries"]["1.5"]["n"] == 2
    assert strata["unknown"]["geometries"]["1.5"]["n"] == 1


def test_a_perfect_model_would_not_keep_every_block_within_the_margin() -> None:
    """A lövés- és a kalibrációs zaj egy tökéletes modellnél is kivisz blokkokat a ±δ sávból."""
    device = np.kron(_single(0.03, 0.08), _single(0.02, 0.10))
    blocks = [_full_block(n, device) for n in range(1, 5)]
    plain = ana.variance_decomposition(blocks, model="MS-együtt")["0.735"]
    assert "perfect_model_share_within_delta" not in plain
    parts = ana.variance_decomposition(blocks, model="MS-együtt", delta=3.0)["0.735"]
    sigma = math.hypot(parts["shot_noise_sd"], parts["calibration_noise_sd"])
    expected = 2.0 * stats.norm.cdf(3.0 / sigma) - 1.0
    assert parts["perfect_model_share_within_delta"] == pytest.approx(expected, abs=1e-6)
    assert 0.3 < parts["perfect_model_share_within_delta"] < 0.9
