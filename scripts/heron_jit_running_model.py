#!/usr/bin/env python3
"""Fázis 12 — a modell újraszámolása a job indulásakor érvényes közölt kalibrációval (F8).

A blokk előrejelzése a szárazfutáskor látott kalibrációból készül; a job néhány perccel–órával
később indul, és közben az IBM frissíthette a közölt adatokat. Ez a szkript minden mentett
blokkhoz lekérdezi a job **indulásakor** (``running``) érvényes történeti kalibrációt
(``backend.target_history(datetime=…)``), és ezzel számolja újra a modell kapu- és
koherenciarészét; a kiolvasási mátrix a blokk saját, mért mátrixa marad. **Csak olvasás**:
jobot nem küld be, QPU-időt nem használ. Leíró eredmény (terv 6., F8) — a H12 próbájába nem
számít bele, azt a job előtt commitolt előrejelzés dönti el.

Használat::

    python scripts/heron_jit_running_model.py   # → docs/figures/data/f12/running_calibration.json

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

import run_hardware_pes as prep
from vqebd import heron_jit as jit
from vqebd.hardware import connect_service
from vqebd.heron_calibration_age import first_job_running

DATA_DIR = Path("docs/figures/data/f12")
OUT_NAME = "running_calibration.json"
MODELS = {"MS-együtt": "pooled", "MS-előtte": "before", "no_readout": None}


def block_files(data_dir: Path) -> list[Path]:
    """A pilot és a sorozat blokkfájljai időrendben (``p0.json``, ``j1.json`` …)."""
    series = sorted(
        (f for f in data_dir.glob("j[0-9]*.json") if f.stem[1:].isdigit()),
        key=lambda f: int(f.stem[1:]),
    )
    pilot = [data_dir / "p0.json"] if (data_dir / "p0.json").is_file() else []
    return [*pilot, *series]


def running_record(
    block: dict[str, Any], forecast: dict[str, Any], circuits: list[Any], backend: Any
) -> dict[str, Any]:
    """Egy blokk modelljei a job indulásakor érvényes kalibrációval (JSON-szerializálható)."""
    running = first_job_running(block)
    target = backend.target_history(datetime=running)
    physical = [int(q) for q in block["logical_to_physical"]]
    simulator = jit.build_exact_simulator(backend, target=target)
    models: dict[str, dict[str, float]] = {name: {} for name in MODELS}
    delta: dict[str, dict[str, float]] = {name: {} for name in MODELS}
    for point in forecast["points"]:
        key = str(float(point["bond_length"]))
        z_index, x_index = jit.h2_indices(forecast["circuits"], point["bond_length"])
        dist_z, dist_x = jit.exact_distributions(
            [circuits[z_index], circuits[x_index]], simulator, physical
        )
        raw = float(block["evaluation"]["hardware"][key]["raw_mha"])
        for name, matrix_key in MODELS.items():
            matrix = (
                None
                if matrix_key is None
                else np.asarray(block["evaluation"]["readout_matrices"][matrix_key], dtype=float)
            )
            models[name][key] = jit.model_error_mha(point, matrix, dist_z, dist_x)
            delta[name][key] = raw - models[name][key]
    return {
        "block": block["block"],
        "running_utc": running.isoformat(),
        "models_mha": models,
        "delta_mha": delta,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fázis 12 — futáskori kalibráció (csak olvasás)")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    args = parser.parse_args(argv)

    files = block_files(args.data_dir)
    if not files:
        print("Nincs mentett blokk.", file=sys.stderr)
        return 1
    service = connect_service()
    backends: dict[str, Any] = {}
    prepared: dict[int, dict[str, Any]] = {}
    records, failed = [], []
    for path in files:
        block: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        name = str(block.get("block"))
        try:
            forecast = json.loads(
                (args.data_dir / "forecast" / path.name).read_text(encoding="utf-8")
            )
            backend_name, seed = str(block["backend"]), int(block["seed"])
            if backend_name not in backends:
                backends[backend_name] = service.backend(backend_name)
            backend = backends[backend_name]
            if seed not in prepared:
                bonds = tuple(float(p["bond_length"]) for p in forecast["points"])
                prepared[seed] = prep.prepare(tuple(sorted(bonds)), seed)
            isa = jit.transpile_ansatz(
                prepared[seed]["circuit"],
                backend,
                seed_transpiler=prepared[seed]["seeds"].transpiler,
                layout=[int(q) for q in block["physical_qubits"]],
            )
            number = 0 if name == "P0" else int(name[1:])
            circuits = jit.build_block_circuits(
                jit.block_plan(number), isa, forecast["points"], backend
            )
            digests = [jit.circuit_digest(c) for c in circuits]
            if digests != [c["sha256"] for c in block["circuits"]]:
                raise ValueError("a most felépített áramkörök eltérnek a blokkban futtatottaktól")
            record = running_record(block, forecast, circuits, backend)
        except Exception as exc:  # egy blokk hibája ne vesszen el a többi eredménye
            failed.append(name)
            records.append({"block": name, "delta_mha": None, "error": repr(exc)})
            print(f"{name}: HIBA — {exc!r}", file=sys.stderr)
            continue
        records.append(record)
        shown = ", ".join(f"{g}: {v:+.2f}" for g, v in record["delta_mha"]["MS-együtt"].items())
        print(f"{name}: gép − modell (MS-együtt, futáskori kalibráció) {shown} mHa")
    payload = {
        "definition": (
            "a modell kapu- és koherenciarésze a job indulásakor (running) érvényes közölt "
            "kalibrációból; a kiolvasási mátrix a blokk saját, mért mátrixa (phase_12.md, F8)"
        ),
        "source": "backend.target_history(datetime=<a job indulása>), csak olvasás",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "blocks": records,
    }
    out = args.data_dir / OUT_NAME
    out.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"Mentve: {out}")
    if failed:
        print(f"Kimaradt blokkok (hiba): {failed}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
