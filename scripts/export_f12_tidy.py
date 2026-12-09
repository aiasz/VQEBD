#!/usr/bin/env python3
"""Lapos (tidy) CSV-export a Fázis 11 és a Fázis 12 mérési adataiból (terv 5.6, K8).

A blokkfájlok (JSON) tartalmát táblázatkezelővel, R-rel vagy bármi mással feldolgozható CSV-kbe
írja; a kimenet determinisztikus (rögzített sorrend, LF sorvég, a számok teljes pontossággal).
A forrásfájlokat **nem módosítja**. A mezők leírása: ``docs/figures/data/f12/SCHEMA.md`` és
``docs/figures/data/f11/SCHEMA.md`` (angolul).

Használat::

    python scripts/export_f12_tidy.py            # → docs/figures/data/f11/ és f12/

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

DATA_ROOT = Path("docs/figures/data")
_READOUT_SOURCES = {"before": "own_before", "after": "own_after", "pooled": "own_pooled"}
_PUBLISHED_UNITS = {
    "t1_s": "s",
    "t2_s": "s",
    "readout_length_s": "s",
    "readout_error": "probability",
    "measure_error": "probability",
    "prob_meas1_prep0": "probability",
    "prob_meas0_prep1": "probability",
    "sx_error": "probability",
    "x_error": "probability",
}


def _number(value: Any) -> str:
    """Szám teljes pontossággal (a ``repr`` visszaolvasva ugyanazt a lebegőpontos értéket adja)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return repr(value)
    return str(value)


def _write(path: Path, header: Sequence[str], rows: Iterable[Sequence[Any]]) -> Path:
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    for row in rows:
        writer.writerow([_number(v) for v in row])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(buffer.getvalue().encode("utf-8"))
    return path


def _load(path: Path) -> dict[str, Any]:
    payload: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return payload


def _block_order(path: Path) -> tuple[int, int]:
    """A pilot (b0, p0) elöl, utána a többi blokk szám szerint."""
    return (0 if path.stem[0] in "bp" else 1, int(path.stem[1:]))


def f12_blocks(folder: Path) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """A Fázis 12 blokkjai az előrejelzés-fájljukkal, időrendben (P0, J1, J2 …)."""
    files = sorted(
        (f for f in folder.glob("[pj][0-9]*.json") if f.stem[1:].isdigit()), key=_block_order
    )
    return [(_load(f), _load(folder / "forecast" / f.name)) for f in files]


def f11_blocks(folder: Path) -> list[dict[str, Any]]:
    """A Fázis 11 blokkjai időrendben (B0, C1 … C9)."""
    return [_load(f) for f in sorted(folder.glob("[bc][0-9].json"), key=_block_order)]


def _snapshot_rows(block: str, source: str, snapshot: dict[str, Any] | None) -> list[list[Any]]:
    """Egy közölt kalibrációs pillanatkép sorai (qubitenként és cz-irányonként)."""
    if not snapshot:
        return []
    stamp = snapshot.get("last_update_date")
    rows: list[list[Any]] = []
    for qubit, values in snapshot["qubits"].items():
        for quantity, unit in _PUBLISHED_UNITS.items():
            if quantity in values:
                measured = values.get("readout_calibrated") if "meas" in quantity else None
                rows.append(
                    [block, source, qubit, quantity, values[quantity], unit, stamp, measured]
                )
    for pair, value in snapshot.get("cz_errors", {}).items():
        rows.append([block, source, pair, "cz_error", value, "probability", stamp, None])
    return rows


def export_f12(folder: Path, out_dir: Path) -> list[Path]:
    """A Fázis 12 négy CSV-je: gyakoriságok, energiák, kalibráció, Hamilton-együtthatók."""
    blocks = f12_blocks(folder)
    counts, energies, calibration = [], [], []
    hamiltonian: dict[float, list[list[Any]]] = {}
    for block, forecast in blocks:
        name, kind = block["block"], block["kind"]
        for circuit in block["circuits"]:
            for bitstring in ("00", "01", "10", "11"):
                counts.append(
                    [
                        name,
                        circuit["index"],
                        circuit["role"],
                        circuit["bond"],
                        circuit["basis"],
                        circuit["prepared_state"],
                        circuit["shots"],
                        bitstring,
                        int(circuit["counts"].get(bitstring, 0)),
                    ]
                )
        evaluation = block["evaluation"]
        for bond, values in evaluation["hardware"].items():
            energies.append([name, kind, bond, "hardware", "raw", values["raw_mha"]])
            energies.append(
                [name, kind, bond, "hardware", "mitigated_own_matrix", values["mitigated_mha"]]
            )
        for category, table in (("model", "models_mha"), ("difference", "delta_mha")):
            for model, per_bond in evaluation[table].items():
                for bond, value in per_bond.items():
                    energies.append([name, kind, bond, category, model, value])
        bridge = (block.get("bridge") or {}).get("hardware_mha") or {}
        for level, per_bond in bridge.items():
            for bond, value in per_bond.items():
                energies.append([name, kind, bond, "bridge_estimator", level, value])
        physical = [int(q) for q in block["logical_to_physical"]]
        pair = "-".join(str(q) for q in physical)
        for key, source in _READOUT_SOURCES.items():
            matrix = evaluation["readout_matrices"][key]
            for measured in range(4):
                for prepared in range(4):
                    quantity = f"assignment_measured_{measured:02b}_prepared_{prepared:02b}"
                    calibration.append(
                        [
                            name,
                            source,
                            pair,
                            quantity,
                            matrix[measured][prepared],
                            "probability",
                            block["timestamp"],
                            None,
                        ]
                    )
        calibration += _snapshot_rows(name, "published_at_forecast", forecast["calibration"])
        calibration += _snapshot_rows(name, "published_at_submission", block["calibration_before"])
        calibration += _snapshot_rows(name, "published_after_job", block["calibration_after"])
        for point in forecast["points"]:
            rows = [
                [point["bond_length"], label, coeff, point["energy_offset_ha"], point["full_ci_ha"]]
                for label, coeff in zip(point["pauli_labels"], point["pauli_coeffs"], strict=True)
            ]
            known = hamiltonian.setdefault(float(point["bond_length"]), rows)
            if known != rows:
                raise ValueError(f"a(z) {name} blokk Hamilton-operátora eltér a korábbiaktól")
    return [
        _write(
            out_dir / "f12_counts.csv",
            [
                "block",
                "circuit_index",
                "role",
                "bond_length_angstrom",
                "basis",
                "prepared_state",
                "shots",
                "bitstring",
                "count",
            ],
            counts,
        ),
        _write(
            out_dir / "f12_energies.csv",
            ["block", "kind", "bond_length_angstrom", "category", "name", "value_mha"],
            energies,
        ),
        _write(
            out_dir / "f12_calibration.csv",
            [
                "block",
                "source",
                "physical_qubit",
                "quantity",
                "value",
                "unit",
                "snapshot_last_update_utc",
                "readout_calibrated_utc",
            ],
            calibration,
        ),
        _write(
            out_dir / "f12_hamiltonian.csv",
            [
                "bond_length_angstrom",
                "pauli_label",
                "coefficient_ha",
                "energy_offset_ha",
                "full_ci_ha",
            ],
            [row for bond in sorted(hamiltonian) for row in hamiltonian[bond]],
        ),
    ]


def export_f11(folder: Path, out_dir: Path) -> list[Path]:
    """A Fázis 11 három CSV-je: energiahibák, a jobok pontjai, a közölt kalibráció."""
    energies, runs, calibration = [], [], []
    for block in f11_blocks(folder):
        name, kind = block["block"], block["kind"]
        for category, table in (("hardware", "hardware_mha"), ("model", "model_mha")):
            for series, per_bond in block[table].items():
                for bond, value in per_bond.items():
                    energies.append([name, kind, bond, category, series, value])
        for run in block["runs"]:
            for point in run["points"]:
                runs.append(
                    [
                        name,
                        run["resilience_level"],
                        run["job_id"],
                        run["quantum_seconds"],
                        run["timestamps"].get("running"),
                        point["bond_length"],
                        point["energy_ha"],
                        point["stds_ha"],
                        point["ensemble_standard_error_ha"],
                    ]
                )
        calibration += _snapshot_rows(name, "published_before", block["calibration_before"])
        calibration += _snapshot_rows(name, "published_after", block["calibration_after"])
    return [
        _write(
            out_dir / "f11_energies.csv",
            ["block", "kind", "bond_length_angstrom", "category", "name", "value_mha"],
            energies,
        ),
        _write(
            out_dir / "f11_runs.csv",
            [
                "block",
                "resilience_level",
                "job_id",
                "quantum_seconds",
                "running_utc",
                "bond_length_angstrom",
                "energy_ha",
                "stds_ha",
                "ensemble_standard_error_ha",
            ],
            runs,
        ),
        _write(
            out_dir / "f11_calibration.csv",
            [
                "block",
                "source",
                "physical_qubit",
                "quantity",
                "value",
                "unit",
                "snapshot_last_update_utc",
                "readout_calibrated_utc",
            ],
            calibration,
        ),
    ]


def export_all(data_root: Path, out_root: Path | None = None) -> list[Path]:
    """Mindkét fázis exportja. ``out_root`` nélkül a CSV-k az adatkönyvtárakba kerülnek."""
    f11_out = data_root / "f11" if out_root is None else out_root
    f12_out = data_root / "f12" if out_root is None else out_root
    return [*export_f12(data_root / "f12", f12_out), *export_f11(data_root / "f11", f11_out)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lapos CSV-export (Fázis 11 és 12)")
    parser.add_argument("--data-root", type=Path, default=DATA_ROOT)
    parser.add_argument("--out-dir", type=Path, default=None, help="alapból az adatkönyvtárak")
    args = parser.parse_args(argv)
    for path in export_all(args.data_root, args.out_dir):
        print(f"Mentve: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
