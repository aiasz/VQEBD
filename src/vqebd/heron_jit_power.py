"""Fázis 12: a terv előzetes számításai reprodukálható formában (K7; ``phase_12.md`` 3. fejezet).

A tervezéskor eldobható szkriptekből származó számok tesztelt változata. A bemenet a Fázis 11
blokkfájlja (``b0.json``, ``c1.json`` …); a modul csak számol (``scripts/heron_jit_power.py``).

- :func:`cost_per_shot` (E3), :func:`shot_noise` (E4), :func:`gate_part_scatter` (E7),
  :func:`naive_comparison` (E12), :func:`readout_fluctuation` (E13), :func:`rolling_usage` (E17);
- :func:`equivalence_probability` és :func:`total_sd` (E16): mekkora eséllyel ad „egyenértékű”
  ítéletet egy rögzített N blokkos sorozat a Fázis 11 mércéjével.

Az E5, E6, E9 és E10 (zárt hurkú és érzékenységi szimulációk) tesztelt megfelelői a
``tests/integration/test_heron_jit_runner.py`` zárt hurkú tesztjei és az elemzés
kalibrációszaj-becslése (:func:`vqebd.heron_jit_analysis.variance_decomposition`); az E8, E14 és
E15 az elvetett kétszakaszos elrendezéshez készült, a 2.0.0 terv nem épít rájuk.

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import datetime as dt
import math
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
from scipy import stats

__all__ = [
    "cost_per_shot",
    "equivalence_probability",
    "gate_part_scatter",
    "naive_comparison",
    "readout_fluctuation",
    "rolling_usage",
    "shot_noise",
    "total_sd",
]

Block = Mapping[str, Any]


def _bonds(blocks: Sequence[Block]) -> list[str]:
    return list(blocks[0]["hardware_mha"]["raw"])


def _run(block: Block, level: int) -> Mapping[str, Any]:
    run: Mapping[str, Any] = next(r for r in block["runs"] if r["resilience_level"] == level)
    return run


def _standard_error_mha(block: Block, level: int, bond: str) -> float:
    point = next(p for p in _run(block, level)["points"] if str(float(p["bond_length"])) == bond)
    return float(point["ensemble_standard_error_ha"]) * 1e3


def _rms(values: Sequence[float]) -> float:
    return float(math.sqrt(float(np.mean(np.square(np.asarray(values, dtype=float))))))


def _excess(sd: float, noise: float) -> float:
    return float(math.sqrt(max(0.0, sd**2 - noise**2)))


def _job_seconds(blocks: Sequence[Block], level: int) -> list[float]:
    """A jobok QPU-ideje; a 0 s-mal rögzített job helyére a többi blokk mediánja kerül."""
    recorded = [float(_run(b, level)["quantum_seconds"]) for b in blocks]
    positive = [v for v in recorded if v > 0]
    typical = float(np.median(positive)) if positive else 0.0
    return [v if v > 0 else typical for v in recorded]


def cost_per_shot(blocks: Sequence[Block], *, circuits: int) -> dict[str, float]:
    """E3: a job költsége lövésenként és a blokk teljes QPU-ideje.

    Args:
        blocks: A Fázis 11 blokkjai.
        circuits: A jobban mért áramkörök száma (geometriánként egy Z- és egy X-bázisú: 6).
    """
    shots = [circuits * int(b["shots"]) for b in blocks]
    raw, trex = _job_seconds(blocks, 0), _job_seconds(blocks, 1)
    return {
        "raw_ms_per_shot": float(np.mean(np.divide(raw, shots)) * 1e3),
        "trex_ms_per_shot": float(np.mean(np.divide(trex, shots)) * 1e3),
        "block_seconds": float(np.mean(np.add(raw, trex))),
    }


def shot_noise(blocks: Sequence[Block]) -> dict[str, dict[str, float]]:
    """E4: az energia blokkon belüli standard hibája (mHa), a blokkok átlagában.

    Az Estimator ``ensemble_standard_error`` értéke (a TREX-jobnál a randomizációk közti hiba).
    """
    return {
        name: {
            bond: float(np.mean([_standard_error_mha(b, level, bond) for b in blocks]))
            for bond in _bonds(blocks)
        }
        for name, level in (("raw", 0), ("trex", 1))
    }


def gate_part_scatter(blocks: Sequence[Block]) -> dict[str, dict[str, float]]:
    """E7: a TREX-gép − kiolvasás nélküli modell eltérése; szórása a lövészaj levonása után."""
    noise = shot_noise(blocks)["trex"]
    out: dict[str, dict[str, float]] = {}
    for bond in _bonds(blocks):
        values = [
            float(b["hardware_mha"]["trex"][bond]) - float(b["model_mha"]["no_readout"][bond])
            for b in blocks
        ]
        sd = float(np.std(values, ddof=1))
        out[bond] = {
            "n": len(values),
            "mean": float(np.mean(values)),
            "sd": sd,
            "shot_noise": noise[bond],
            "real_sd": _excess(sd, noise[bond]),
        }
    return out


def naive_comparison(blocks: Sequence[Block], *, skip: int = 1) -> dict[str, dict[str, float]]:
    """E12: a naiv jóslatok és a közölt modell négyzetes középhibája a nyers gépi hibára.

    Args:
        blocks: A blokkok időrendben.
        skip: Ennyi kezdő blokk csak előzmény (1: az első blokknak nincs előzménye; 2: a kiugró
            első blokk a pontozásból és az előzményekből is kimarad).
    """
    out: dict[str, dict[str, float]] = {}
    history_start = skip - 1
    for bond in _bonds(blocks):
        raw = [float(b["hardware_mha"]["raw"][bond]) for b in blocks]
        model = [float(b["model_mha"]["readout"][bond]) for b in blocks]
        scored = range(skip, len(blocks))
        out[bond] = {
            "n": len(scored),
            "model_rmse": _rms([raw[i] - model[i] for i in scored]),
            "persistence_rmse": _rms([raw[i] - raw[i - 1] for i in scored]),
            "mean_rmse": _rms([raw[i] - float(np.mean(raw[history_start:i])) for i in scored]),
        }
    return out


def readout_fluctuation(blocks: Sequence[Block]) -> dict[str, dict[str, float]]:
    """E13: a gép kiolvasási hatása mínusz a közölt modellé, blokkonként (felső becslés)."""
    noise = shot_noise(blocks)
    out: dict[str, dict[str, float]] = {}
    for bond in _bonds(blocks):
        values = [
            (float(b["hardware_mha"]["raw"][bond]) - float(b["hardware_mha"]["trex"][bond]))
            - (float(b["model_mha"]["readout"][bond]) - float(b["model_mha"]["no_readout"][bond]))
            for b in blocks
        ]
        sd = float(np.std(values, ddof=1))
        both = math.hypot(noise["raw"][bond], noise["trex"][bond])
        out[bond] = {
            "n": len(values),
            "mean": float(np.mean(values)),
            "sd": sd,
            "shot_noise": both,
            "real_sd": _excess(sd, both),
        }
    return out


def rolling_usage(
    blocks: Sequence[Block], moment_utc: str, *, window_days: float = 28.0
) -> dict[str, Any]:
    """E17: a gördülő keretben lévő QPU-használat egy időpontban, a blokkfájlok jobjaiból.

    A 0 s-mal rögzített job (a C8 TREX-jobja, TR-F11 14.3) helyére a többi blokk mediánja
    kerül; az ilyen blokkot az ``estimated_blocks`` nevezi meg.
    """

    def parse(text: str) -> dt.datetime:
        moment = dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
        return moment if moment.tzinfo is not None else moment.replace(tzinfo=dt.UTC)

    now = parse(moment_utc)
    start = now - dt.timedelta(days=window_days)
    seconds = {level: _job_seconds(blocks, level) for level in (0, 1)}
    inside: dict[str, float] = {}
    estimated: list[str] = []
    for position, block in enumerate(blocks):
        name = str(block["block"])
        for run in block["runs"]:
            if not start < parse(run["timestamps"]["running"]) <= now:
                continue
            inside[name] = inside.get(name, 0.0) + seconds[int(run["resilience_level"])][position]
            if float(run["quantum_seconds"]) <= 0 and name not in estimated:
                estimated.append(name)
    return {
        "moment_utc": now.isoformat(),
        "used_seconds": sum(inside.values()),
        "blocks": inside,
        "estimated_blocks": estimated,
    }


def total_sd(
    *,
    shot: Mapping[str, float],
    calibration: Mapping[str, float],
    gate: Mapping[str, float],
    shot_scale: float = 1.0,
    gate_scale: float = 1.0,
) -> dict[str, float]:
    """A gép − modell eltérés blokkonkénti szórása: lövészaj, kalibrációs zaj és kapu-ingadozás.

    A ``shot_scale`` a lövészajt és a kalibrációs zajt együtt skálázza (más lövésszám), a
    ``gate_scale`` a kapu- és koherenciarész valódi ingadozását.
    """
    return {
        g: math.sqrt(
            (shot[g] * shot_scale) ** 2
            + (calibration[g] * shot_scale) ** 2
            + (gate[g] * gate_scale) ** 2
        )
        for g in shot
    }


def equivalence_probability(
    *,
    bias: Mapping[str, float],
    sd: Mapping[str, float],
    blocks: int,
    delta: float,
    confidence: float = 0.90,
    trials: int = 20000,
    seed: int = 1209,
) -> dict[str, Any]:
    """E16: mekkora eséllyel esik a t-intervallum a ±δ sávba egy N blokkos sorozatban.

    Geometriánként független, normális eloszlású eltérésekkel (átlag ``bias``, szórás ``sd``);
    ``all``: mindegyik geometrián egyszerre (a Fázis 11 „egyenértékű” ítélete).
    """
    rng = np.random.default_rng(seed)
    quantile = float(stats.t.ppf(0.5 + confidence / 2.0, blocks - 1))
    inside_all = np.ones(trials, dtype=bool)
    per_geometry: dict[str, float] = {}
    for geometry in bias:
        samples = rng.normal(bias[geometry], sd[geometry], size=(trials, blocks))
        mean = samples.mean(axis=1)
        half = quantile * samples.std(axis=1, ddof=1) / math.sqrt(blocks)
        inside = (mean - half > -delta) & (mean + half < delta)
        per_geometry[geometry] = float(inside.mean())
        inside_all &= inside
    return {"blocks": blocks, "per_geometry": per_geometry, "all": float(inside_all.mean())}
