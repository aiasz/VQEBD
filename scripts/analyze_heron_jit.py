#!/usr/bin/env python3
"""Fázis 12 — a pilot és a sorozat elemzése a mentett blokkfájlokból (csak olvasás, 0 QPU-s).

A ``docs/figures/data/f12/`` blokkfájljait (``p0.json``, ``j1.json`` …) és a job **előtt**
commitolt előrejelzés-fájlokat (``forecast/*.json``) olvassa. Minden blokknál ellenőrzi, hogy az
előrejelzés-fájl bájtra az-e, amelynek a kivonatát a blokk a beküldéskor rögzítette; ha nem, az
elemzés megáll. A számítás a ``vqebd.heron_jit_analysis`` rögzített szabályai szerint történik:

- **H12** (terv 8.1) a protokoll ``h12_model`` modelljével, a sorozat blokkjain — a pilot (P0)
  **soha** nem része a próbának;
- a **közbenső pillantás** (terv 7.) a 10. blokktól, csak a szórásra;
- az **F1–F8** leíró eredmények (terv 6.), mind, akármit mutatnak.

Használat::

    python scripts/analyze_heron_jit.py                 # a képernyőre
    python scripts/analyze_heron_jit.py --out docs/figures/data/f12/analysis.json

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from analyze_heron import load_ages
from vqebd import heron_jit_analysis as ana
from vqebd.heron_jit import PROTOCOL_F12 as PROTOCOL
from vqebd.heron_jit_analysis import AnalysisError
from vqebd.heron_model import protocol_fingerprint

DATA_DIR = Path("docs/figures/data/f12")
FRESH_MAX_AGE_H = 48.0
"""A közölt kalibráció „friss” határa (óra) az F8-hoz — a Fázis 11 érzékenységi vizsgálatáé."""


def _utc(text: str) -> dt.datetime:
    moment = dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=dt.UTC)


def load_block(data_dir: Path, name: str) -> dict[str, Any]:
    """Egy blokk a hozzá tartozó előrejelzéssel (``forecast_data``).

    Raises:
        AnalysisError: Ha az előrejelzés-fájl hiányzik, vagy nem az a fájl, amelynek a kivonatát
            a blokk a beküldéskor rögzítette.
    """
    block: dict[str, Any] = json.loads((data_dir / f"{name}.json").read_text(encoding="utf-8"))
    label = str(block.get("block"))
    path = data_dir / "forecast" / f"{name}.json"
    if not path.is_file():
        raise AnalysisError(f"a(z) {label} blokk előrejelzés-fájlja hiányzik ({path})")
    raw = path.read_bytes()
    recorded = (block.get("forecast") or {}).get("sha256")
    if hashlib.sha256(raw).hexdigest() != recorded:
        raise AnalysisError(
            f"a(z) {label} blokk előrejelzés-fájlja megváltozott a beküldés óta "
            "(a SHA-256 kivonat nem egyezik a blokkfájlban rögzítettel)"
        )
    block["forecast_data"] = json.loads(raw)
    return block


def load_series(data_dir: Path) -> list[dict[str, Any]]:
    """A sorozat blokkjai (``j1.json`` …) időrendben; hézag vagy idegen protokoll → hiba."""
    numbers = sorted(int(f.stem[1:]) for f in data_dir.glob("j[0-9]*.json") if f.stem[1:].isdigit())
    missing = [f"J{i}" for i in range(1, max(numbers, default=0) + 1) if i not in numbers]
    if missing:
        raise AnalysisError(f"a sorozat hézagos: hiányzik {', '.join(missing)}")
    blocks = [load_block(data_dir, f"j{i}") for i in numbers]
    fingerprint = protocol_fingerprint(PROTOCOL)
    for number, block in zip(numbers, blocks, strict=True):
        if block.get("block") != f"J{number}" or block.get("kind") != "confirmatory":
            raise AnalysisError(f"a(z) j{number}.json nem a J{number} sorozatblokk")
        if block.get("protocol_fingerprint") != fingerprint:
            raise AnalysisError(
                f"a(z) J{number} blokk más protokollal készült — nem elemezhető a sorozattal"
            )
    return blocks


def integrity(block: dict[str, Any]) -> dict[str, Any]:
    """A blokk igazolásai: az előrejelzés kivonata, a commit és a job időrendje (AC-12.5)."""
    forecast, job = block.get("forecast") or {}, block.get("job") or {}
    committed, created = (
        forecast.get("commit_time_utc"),
        (job.get("timestamps") or {}).get("created"),
    )
    before = None if not committed or not created else _utc(committed) < _utc(created)
    return {
        "block": str(block["block"]),
        "forecast_sha256_ok": True,  # a betöltés ellenőrizte; eltérésnél az elemzés megállt
        "forecast_commit": forecast.get("commit"),
        "forecast_commit_time_utc": committed,
        "job_created_utc": created,
        "forecast_committed_before_job": before,
        "self_check_passed": (block["evaluation"].get("self_check") or {}).get("passed"),
    }


def running_calibration(
    data_dir: Path, blocks: list[dict[str, Any]], *, model: str, delta: float, confidence: float
) -> dict[str, Any] | None:
    """F8: a ``running_calibration.json`` (``scripts/heron_jit_running_model.py``) leírása.

    A gép − modell eltérés, ha a modell kapu- és koherenciarésze a job **indulásakor** érvényes
    közölt kalibrációból számol (a saját kiolvasási mátrix változatlan). ``None``, ha a fájl
    még nem készült el.
    """
    path = data_dir / "running_calibration.json"
    if not path.is_file():
        return None
    records = {str(r.get("block")): r for r in json.loads(path.read_text("utf-8"))["blocks"]}
    names = [str(b["block"]) for b in blocks]
    stand_ins = [
        {"block": n, "evaluation": {"delta_mha": records[n].get("delta_mha") or {}}}
        for n in names
        if n in records
    ]
    described = ana.h12(
        stand_ins, model=model, delta=delta, confidence=confidence, planned=len(stand_ins) or 1
    )
    return {
        "model": model,
        "blocks": described["blocks"],
        "missing": [n for n in names if n not in records],
        "geometries": described["geometries"],
    }


def describe_pilot(pilot: dict[str, Any]) -> dict[str, Any]:
    """A pilot leíró eredményei (a próbában nem szerepel; terv 5.5)."""
    model = str(PROTOCOL["h12_model"])
    return {
        "block": str(pilot["block"]),
        "protocol_fingerprint": pilot.get("protocol_fingerprint"),
        "integrity": integrity(pilot),
        "execution_order": ana.execution_order([pilot])[0],
        "delta_mha": pilot["evaluation"]["delta_mha"],
        "F1_readout": ana.readout_comparison([pilot]),
        "F3_error_budget": ana.error_budget([pilot]),
        "F5_mirror_and_coherence": ana.mirror_and_coherence([pilot]),
        "F6_variance": ana.variance_decomposition([pilot], model=model),
        "F7_bridge": ana.bridge_comparison(pilot),
    }


def analyze_directory(
    data_dir: Path, *, allow_other_protocol_pilot: bool = False
) -> dict[str, Any]:
    """A könyvtár teljes elemzése: a pilot leírása és a sorozat (H12, megállás, F1–F8).

    Args:
        data_dir: A blokkfájlok könyvtára.
        allow_other_protocol_pilot: A pilot a befagyasztás **előtt** készült, a protokollja
            eltérhet a véglegestől (terv 8.4) — ekkor is leírható, de MS-fix-nek nem használható.
    """
    delta, confidence = float(PROTOCOL["delta_mha"]), float(PROTOCOL["equivalence_confidence"])
    planned, model = int(PROTOCOL["series_blocks"]), str(PROTOCOL["h12_model"])
    after = int(PROTOCOL["interim_after_block"])
    fingerprint = protocol_fingerprint(PROTOCOL)

    pilot = load_block(data_dir, "p0") if (data_dir / "p0.json").is_file() else None
    same_protocol = pilot is not None and pilot.get("protocol_fingerprint") == fingerprint
    if pilot is not None and not same_protocol and not allow_other_protocol_pilot:
        raise AnalysisError("a pilot más protokollal készült (allow_other_protocol_pilot nélkül)")

    series = load_series(data_dir)
    reference = pilot["forecast_data"] if pilot is not None else None
    blocks = ana.add_derived_models(series, reference=reference)
    for original, derived in zip(series, blocks, strict=True):
        derived["job"] = original.get("job")
    ages = load_ages(data_dir, series)
    descriptive = {
        "F1_readout": ana.readout_comparison(blocks),
        "F2_model_ladder": ana.model_ladder(blocks, delta=delta, confidence=confidence),
        "F3_error_budget": ana.error_budget(blocks),
        "F4_calibration_validity": ana.calibration_validity(blocks),
        "F5_mirror_and_coherence": ana.mirror_and_coherence(blocks) if blocks else None,
        "F6_variance": ana.variance_decomposition(blocks, model=model),
        "F7_bridge": ana.bridge_comparison(pilot) if pilot is not None else None,
        "F8_fresh_calibration": ana.fresh_calibration_subset(
            blocks, ages, model=model, delta=delta, max_age_hours=FRESH_MAX_AGE_H
        ),
        "F8_running_calibration": running_calibration(
            data_dir, blocks, model=model, delta=delta, confidence=confidence
        ),
    }
    return {
        "schema_version": 1,
        "protocol_fingerprint": fingerprint,
        "protocol": {
            "h12_model": model,
            "delta_mha": delta,
            "equivalence_confidence": confidence,
            "series_blocks": planned,
            "interim_after_block": after,
            "h12_min_blocks": int(PROTOCOL["h12_min_blocks"]),
            "interim_ucl_level": float(PROTOCOL["interim_ucl_level"]),
        },
        "pilot": describe_pilot(pilot) if pilot is not None else None,
        "series": {
            "blocks": [str(b["block"]) for b in blocks],
            "integrity": [integrity(b) for b in series],
            "h12": ana.h12(
                blocks,
                model=model,
                delta=delta,
                confidence=confidence,
                planned=planned,
                minimum=int(PROTOCOL["h12_min_blocks"]),
            ),
            "interim_look": ana.interim_look(
                blocks,
                model=model,
                after=after,
                planned=planned,
                delta=delta,
                confidence=confidence,
                ucl_level=float(PROTOCOL["interim_ucl_level"]),
            )
            if len(blocks) >= after
            else None,
            "execution_order": ana.execution_order(blocks),
            "descriptive": descriptive,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fázis 12 elemzés (csak olvasás)")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    try:
        result = analyze_directory(args.data_dir, allow_other_protocol_pilot=True)
    except AnalysisError as exc:
        print(f"Az elemzés nem végezhető el: {exc}", file=sys.stderr)
        return 2
    series = result["series"]
    late = [r["block"] for r in series["integrity"] if r["forecast_committed_before_job"] is False]
    if late:
        print(f"FIGYELEM: az előrejelzés commitja NEM előzi meg a jobot: {late}", file=sys.stderr)
    if not series["h12"]["complete"]:
        print(
            f"FIGYELEM: {len(series['blocks'])} sorozatblokk a tervezett "
            f"{result['protocol']['series_blocks']} helyett — ez nem a végleges elemzés",
            file=sys.stderr,
        )
    text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.out is not None:
        args.out.write_text(text, encoding="utf-8", newline="\n")
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
