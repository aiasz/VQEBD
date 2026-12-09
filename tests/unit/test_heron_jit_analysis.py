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
    short = ana.h12(sixteen, model=MODEL, delta=3.0, planned=24)
    assert short["evaluable"] is True and short["complete"] is False
    assert short["decision"] == "equivalent"
    too_short = ana.h12(fifteen, model=MODEL, delta=3.0, planned=24)
    assert too_short["evaluable"] is False and too_short["decision"] == "not_evaluable"
    assert too_short["geometries"]["0.735"]["n"] == 15  # leíróként azért közölve


def test_blocks_beyond_the_planned_number_do_not_enter_the_test() -> None:
    values = {b: [*_alternating(0.5, 2.0), 40.0] for b in BONDS}
    result = ana.h12(_series(values), model=MODEL, delta=3.0, planned=24)
    assert result["decision"] == "equivalent" and len(result["blocks"]) == 24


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
POINT = {
    "bond_length": 0.735,
    "theta_star": [0.0, 0.0, -0.11],
    "pauli_labels": LABELS,
    "pauli_coeffs": [-1.05237, 0.39794, -0.39794, -0.01128, 0.18093],
    "energy_offset_ha": 0.71997,
    "full_ci_ha": -1.13731,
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
    number: int, device: NDArray[np.float64], *, tilt: float = 0.0, name: str | None = None
) -> dict[str, Any]:
    """Teljes blokk a valódi kiértékelővel: a „gép” kiolvasása ``device``, kapurésze ``tilt``."""
    plan = jit.block_plan(number)
    points = [{**POINT, "bond_length": b} for b in (0.735, 1.5, 2.0)]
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
        {format(i, "02b"): round(float(p) * BIG) for i, p in enumerate(device @ _pre(s, tilt))}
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
