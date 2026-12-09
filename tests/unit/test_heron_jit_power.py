"""Fázis 12 — a terv 3. fejezetének számításai tesztelt formában (K7).

A ``vqebd.heron_jit_power`` a tervezéskor eldobható szkriptekből származó számokat (E3, E4, E7,
E12, E13, E16, E17) számolja újra a Fázis 11 blokkfájljaiból és szimulációval.

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import math
import random
import statistics
from typing import Any

import pytest
from scipy import stats

from vqebd import heron_jit_power as power

pytestmark = pytest.mark.unit

BOND = "0.735"


def _block(
    name: str,
    raw: float,
    trex: float,
    readout: float,
    no_readout: float,
    *,
    se_raw: float = 0.003,
    se_trex: float = 0.004,
    seconds: tuple[int, int] = (15, 24),
    day: int = 1,
) -> dict[str, Any]:
    def run(level: int, se: float, quantum: int) -> dict[str, Any]:
        return {
            "resilience_level": level,
            "quantum_seconds": quantum,
            "timestamps": {"running": f"2026-11-{day:02d}T10:00:00Z"},
            "points": [{"bond_length": 0.735, "stds_ha": se, "ensemble_standard_error_ha": se}],
        }

    return {
        "block": name,
        "kind": "confirmatory",
        "shots": 8192,
        "hardware_mha": {"raw": {BOND: raw}, "trex": {BOND: trex}},
        "model_mha": {"readout": {BOND: readout}, "no_readout": {BOND: no_readout}},
        "runs": [run(0, se_raw, seconds[0]), run(1, se_trex, seconds[1])],
    }


def test_cost_per_shot_is_seconds_over_shots_of_the_raw_job() -> None:
    blocks = [_block("C1", 20, 5, 18, 4), _block("C2", 20, 5, 18, 4)]
    cost = power.cost_per_shot(blocks, circuits=6)
    assert cost["raw_ms_per_shot"] == pytest.approx(15 / (6 * 8192) * 1e3)
    assert cost["block_seconds"] == 39


def test_shot_noise_is_the_mean_reported_standard_error_in_mha() -> None:
    blocks = [_block("C1", 20, 5, 18, 4, se_raw=0.002), _block("C2", 20, 5, 18, 4, se_raw=0.004)]
    noise = power.shot_noise(blocks)
    assert noise["raw"][BOND] == pytest.approx(3.0)
    assert noise["trex"][BOND] == pytest.approx(4.0)


def test_shot_noise_uses_the_ensemble_standard_error() -> None:
    """A TREX-jobnál a két közölt hiba eltér: a randomizációk közti (ensemble) érték számít."""
    block = _block("C1", 20, 5, 18, 4)
    block["runs"][1]["points"][0]["stds_ha"] = 0.009
    assert power.shot_noise([block])["trex"][BOND] == pytest.approx(4.0)


def test_gate_part_scatter_subtracts_the_shot_noise() -> None:
    """E7: TREX-gép − kiolvasás nélküli modell; a „valódi” szórás a lövészaj levonása után."""
    blocks = [_block(f"C{i + 1}", 20, 4 + d, 18, 4) for i, d in enumerate((-6.0, 0.0, 6.0))]
    gate = power.gate_part_scatter(blocks)[BOND]
    assert gate["mean"] == pytest.approx(0.0) and gate["sd"] == pytest.approx(6.0)
    assert gate["shot_noise"] == pytest.approx(4.0)
    assert gate["real_sd"] == pytest.approx(math.sqrt(36.0 - 16.0))


def test_naive_forecasts_are_scored_against_the_published_model() -> None:
    """E12: perzisztencia és futó átlag a közölt modell (MK) mellett, négyzetes középhibával."""
    blocks = [
        _block("C1", 30, 5, 20, 4),
        _block("C2", 20, 5, 21, 4),
        _block("C3", 22, 5, 19, 4),
    ]
    scores = power.naive_comparison(blocks, skip=1)[BOND]
    assert scores["n"] == 2
    assert scores["model_rmse"] == pytest.approx(math.sqrt(((20 - 21) ** 2 + (22 - 19) ** 2) / 2))
    assert scores["persistence_rmse"] == pytest.approx(
        math.sqrt(((20 - 30) ** 2 + (22 - 20) ** 2) / 2)
    )
    assert scores["mean_rmse"] == pytest.approx(math.sqrt(((20 - 30) ** 2 + (22 - 25) ** 2) / 2))


def test_readout_fluctuation_compares_device_and_model_readout_effects() -> None:
    """E13: (nyers − TREX) − (modell kiolvasással − kiolvasás nélkül), blokkonként."""
    blocks = [_block(f"C{i + 1}", 20 + d, 5, 18, 4) for i, d in enumerate((0.0, 6.0, 12.0))]
    result = power.readout_fluctuation(blocks)[BOND]
    assert result["mean"] == pytest.approx((1.0 + 7.0 + 13.0) / 3)
    assert result["sd"] == pytest.approx(6.0)
    assert result["shot_noise"] == pytest.approx(5.0)  # √(3² + 4²): a két job lövészaja
    assert result["real_sd"] == pytest.approx(math.sqrt(36.0 - 25.0))


def test_rolling_usage_counts_only_jobs_inside_the_window() -> None:
    """E17: a gördülő 28 napos keretben lévő használat egy adott napon."""
    blocks = [_block("C1", 20, 5, 18, 4, day=1), _block("C2", 20, 5, 18, 4, day=20)]
    assert power.rolling_usage(blocks, "2026-11-25T00:00:00Z")["used_seconds"] == 78
    assert power.rolling_usage(blocks, "2026-12-05T00:00:00Z")["used_seconds"] == 39
    assert power.rolling_usage(blocks, "2026-12-25T00:00:00Z")["used_seconds"] == 0


def test_rolling_usage_replaces_a_job_recorded_with_zero_seconds() -> None:
    """A C8 TREX-jobja 0 s-mal van rögzítve (TR-F11 14.3): a többi blokk értéke áll a helyére."""
    blocks = [
        _block("C1", 20, 5, 18, 4, day=20),
        _block("C2", 20, 5, 18, 4, day=21, seconds=(15, 0)),
    ]
    usage = power.rolling_usage(blocks, "2026-11-25T00:00:00Z")
    assert usage["used_seconds"] == 78 and usage["estimated_blocks"] == ["C2"]


def _slow_reference(bias: float, sd: float, n: int, delta: float, trials: int) -> float:
    """Független, lassú megvalósítás (a tervezéskori eldobható szkript módszere)."""
    rng = random.Random(5)
    quantile = float(stats.t.ppf(0.95, n - 1))
    hits = 0
    for _ in range(trials):
        xs = [rng.gauss(bias, sd) for _ in range(n)]
        half = quantile * statistics.stdev(xs) / math.sqrt(n)
        mean = statistics.fmean(xs)
        hits += (mean - half > -delta) and (mean + half < delta)
    return hits / trials


def test_equivalence_probability_agrees_with_an_independent_simulation() -> None:
    fast = power.equivalence_probability(
        bias={BOND: 0.57}, sd={BOND: 4.39}, blocks=24, delta=3.0, trials=40000, seed=1
    )
    slow = _slow_reference(0.57, 4.39, 24, 3.0, 8000)
    assert fast["per_geometry"][BOND] == pytest.approx(slow, abs=0.02)
    assert fast["all"] == fast["per_geometry"][BOND]  # egyetlen geometria


def test_equivalence_probability_behaves_sensibly_at_the_limits() -> None:
    def chance(bias: dict[str, float], sd: dict[str, float], blocks: int) -> float:
        result = power.equivalence_probability(
            bias=bias, sd=sd, blocks=blocks, delta=3.0, trials=4000, seed=2
        )
        return float(result["all"])

    sure = chance({"a": 0.0}, {"a": 0.1}, 10)
    never = chance({"a": 4.0}, {"a": 1.0}, 24)
    few = chance({"a": 0.5}, {"a": 4.0}, 10)
    many = chance({"a": 0.5}, {"a": 4.0}, 24)
    two = chance({"a": 0.5, "b": 0.5}, {"a": 4.0, "b": 4.0}, 24)
    assert sure == 1.0 and never < 0.01
    assert few < many
    assert two < many  # több geometria együtt nehezebb
    assert two == pytest.approx(many**2, abs=0.05)  # a geometriák függetlenek


def test_total_sd_adds_the_noise_sources_in_quadrature() -> None:
    sd = power.total_sd(shot={"a": 3.0}, calibration={"a": 4.0}, gate={"a": 12.0})
    assert sd["a"] == pytest.approx(13.0)
    scaled = power.total_sd(
        shot={"a": 3.0}, calibration={"a": 4.0}, gate={"a": 12.0}, shot_scale=2.0, gate_scale=0.0
    )
    assert scaled["a"] == pytest.approx(10.0)
