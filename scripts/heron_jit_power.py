#!/usr/bin/env python3
"""Fázis 12 — a terv előzetes számításai (3. fejezet) újraszámolva (K7; csak olvasás, 0 QPU-s).

A Fázis 11 blokkfájljaiból (``docs/figures/data/f11``) és szimulációval számolja újra a terv
E3, E4, E7, E12, E13, E16 és E17 sorát; ha megvan a Fázis 12 pilotja, az E16-ot a pilotban
**mért** lövész- és kalibrációs zajjal is. Az eredmény a ``design_checks.json``.

Használat::

    python scripts/heron_jit_power.py     # → docs/figures/data/f12/design_checks.json

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from vqebd import heron_jit_analysis as ana
from vqebd import heron_jit_power as power
from vqebd.heron_jit import PROTOCOL_F12 as PROTOCOL

F11_DIR = Path("docs/figures/data/f11")
F12_DIR = Path("docs/figures/data/f12")
OUT_NAME = "design_checks.json"
CALIBRATION_NOISE_E6 = {"0.735": 1.6, "1.5": 0.7, "2.0": 0.7}
"""A saját mátrix zaja (mHa) a terv E6 zárt hurkú szimulációjából (állapotonként 8192 lövés)."""
SERIES_SIZES = (10, 16, 20, 24)
E17_MOMENT = "2026-12-09T12:00:00Z"


def load_f11(folder: Path) -> list[dict[str, Any]]:
    """A Fázis 11 megerősítő és kiegészítő blokkjai időrendben (C1 … C9)."""
    files = sorted(folder.glob("c[0-9].json"), key=lambda f: int(f.stem[1:]))
    return [json.loads(f.read_text(encoding="utf-8")) for f in files]


def scenarios(
    bias: dict[str, float],
    shot: dict[str, float],
    calibration: dict[str, float],
    gate: dict[str, float],
    *,
    delta: float,
    confidence: float,
    trials: int,
) -> dict[str, Any]:
    """Az E16 táblázata: a sorozat mérete szerint, és N = 20-nál más feltevésekkel."""

    def chance(blocks: int, **changes: Any) -> dict[str, Any]:
        shifted = dict(bias)
        scale = float(changes.pop("bias_scale", 1.0))
        shifted = {g: v * scale for g, v in shifted.items()}
        first = next(iter(shifted))
        shifted[first] += float(changes.pop("bias_add_first", 0.0))
        sd = power.total_sd(shot=shot, calibration=calibration, gate=gate, **changes)
        return power.equivalence_probability(
            bias=shifted, sd=sd, blocks=blocks, delta=delta, confidence=confidence, trials=trials
        )

    return {
        "by_series_size": {str(n): chance(n) for n in SERIES_SIZES},
        "alternatives_at_20": {
            "no_bias": chance(20, bias_scale=0.0),
            "double_bias": chance(20, bias_scale=2.0),
            "extra_1p5_mha_at_first_geometry": chance(20, bias_add_first=1.5),
            "half_gate_scatter": chance(20, gate_scale=0.5),
            "one_and_a_half_gate_scatter": chance(20, gate_scale=1.5),
            "double_shots": chance(20, shot_scale=2**-0.5),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fázis 12 — a terv előzetes számításai")
    parser.add_argument("--f11-dir", type=Path, default=F11_DIR)
    parser.add_argument("--f12-dir", type=Path, default=F12_DIR)
    parser.add_argument("--trials", type=int, default=20000)
    parser.add_argument("--no-write", action="store_true", help="csak a képernyőre")
    args = parser.parse_args(argv)

    blocks = load_f11(args.f11_dir)
    if len(blocks) < 3:
        print("Nincs elég Fázis 11 blokk.", file=sys.stderr)
        return 1
    delta, confidence = float(PROTOCOL["delta_mha"]), float(PROTOCOL["equivalence_confidence"])
    noise = power.shot_noise(blocks)
    gate_all = power.gate_part_scatter(blocks)
    bias = {g: v["mean"] for g, v in gate_all.items()}
    gate = {g: v["real_sd"] for g, v in gate_all.items()}
    result: dict[str, Any] = {
        "source": "docs/figures/data/f11/c1.json … c9.json (a v1.1.0 kiadás adatai)",
        "E3_cost": power.cost_per_shot(blocks, circuits=2 * len(PROTOCOL["bonds"])),
        "E4_shot_noise_mha": noise,
        "E7_gate_part_c1_c8": power.gate_part_scatter(blocks[:8]),
        "E7_gate_part_c1_c9": gate_all,
        "E12_naive_c2_c9": power.naive_comparison(blocks, skip=1),
        "E12_naive_c3_c9": power.naive_comparison(blocks[1:], skip=1),
        "E13_readout_fluctuation_c1_c9": power.readout_fluctuation(blocks),
        "E13_readout_fluctuation_c2_c9": power.readout_fluctuation(blocks[1:]),
        "E16_inputs": {
            "bias_mha": bias,
            "shot_noise_mha": noise["raw"],
            "calibration_noise_mha": CALIBRATION_NOISE_E6,
            "gate_scatter_mha": gate,
            "delta_mha": delta,
            "confidence": confidence,
            "trials": args.trials,
        },
        "E16_equivalence_probability": scenarios(
            bias,
            noise["raw"],
            CALIBRATION_NOISE_E6,
            gate,
            delta=delta,
            confidence=confidence,
            trials=args.trials,
        ),
        "E17_rolling_usage": power.rolling_usage(blocks, E17_MOMENT),
    }
    pilot_path = args.f12_dir / "p0.json"
    if pilot_path.is_file():
        pilot = json.loads(pilot_path.read_text(encoding="utf-8"))
        pilot["forecast_data"] = json.loads(
            (args.f12_dir / "forecast" / "p0.json").read_text(encoding="utf-8")
        )
        model = str(PROTOCOL["h12_model"])
        measured = ana.variance_decomposition([pilot], model=model)
        shot = {g: float(v["shot_noise_sd"]) for g, v in measured.items()}
        calibration = {g: float(v["calibration_noise_sd"]) for g, v in measured.items()}
        result["E16_with_pilot_noise"] = {
            "model": model,
            "shot_noise_mha": shot,
            "calibration_noise_mha": calibration,
            "equivalence_probability": scenarios(
                bias,
                shot,
                calibration,
                gate,
                delta=delta,
                confidence=confidence,
                trials=args.trials,
            ),
        }
    text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if not args.no_write:
        out = args.f12_dir / OUT_NAME
        out.write_text(text, encoding="utf-8", newline="\n")
        print(f"Mentve: {out}", file=sys.stderr)
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
