"""A mérési adatcsomag (terv 5.6, K8, AC-12.10): séma, lapos CSV, áramkörök, a Fázis 11 adata.

Az adat akkor hasznos tovább, ha a projekt kódja nélkül is érthető és újraszámolható. Ezek a
tesztek a repóban lévő **valódi** adatfájlokat ellenőrzik.

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import jsonschema  # type: ignore[import-untyped]
import pytest

pytestmark = pytest.mark.unit


@pytest.fixture(scope="module")
def data(repo_root: Path) -> Path:
    return repo_root / "docs" / "figures" / "data"


@pytest.fixture(scope="module")
def exporter(repo_root: Path) -> ModuleType:
    path = repo_root / "scripts" / "export_f12_tidy.py"
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location("export_f12_tidy_under_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


_F12_BLOCK_FILE = re.compile(r"^(p0|j[1-9][0-9]?)\.json$")
"""Csak a blokkfájlok: a megőrzött kísérletek (``j3_megszakadt_1.partial.json``,
``j3_onellenorzes_1.json``) nem a sorozat blokkjai."""


def _f12_blocks(data: Path) -> list[Path]:
    return sorted(p for p in (data / "f12").iterdir() if _F12_BLOCK_FILE.match(p.name))


def test_only_block_files_count_as_blocks() -> None:
    for name in ("p0.json", "j1.json", "j24.json"):
        assert _F12_BLOCK_FILE.match(name)
    for name in (
        "j3_onellenorzes_1.json",
        "j3_megszakadt_1.partial.json",
        "j3.partial.json",
        "j01.json",
        "p0_shots.npz",
    ):
        assert not _F12_BLOCK_FILE.match(name)


def _f11_blocks(data: Path) -> list[Path]:
    return sorted((data / "f11").glob("[bc][0-9].json"))


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


# --- séma -----------------------------------------------------------------------------------------


def test_every_phase_12_block_and_forecast_file_matches_its_schema(data: Path) -> None:
    block_schema = _json(data / "f12" / "schema" / "block.schema.json")
    forecast_schema = _json(data / "f12" / "schema" / "forecast.schema.json")
    jsonschema.Draft202012Validator.check_schema(block_schema)
    jsonschema.Draft202012Validator.check_schema(forecast_schema)
    blocks = _f12_blocks(data)
    assert blocks, "nincs Fázis 12 blokkfájl"
    for path in blocks:
        jsonschema.validate(_json(path), block_schema)
        jsonschema.validate(_json(data / "f12" / "forecast" / path.name), forecast_schema)


def test_the_phase_12_schema_rejects_a_damaged_block(data: Path) -> None:
    """Negatív kontroll: a séma nem enged át akármit."""
    schema = _json(data / "f12" / "schema" / "block.schema.json")
    good = _json(data / "f12" / "p0.json")
    for damage in ("missing", "counts", "shots", "matrix"):
        block = json.loads(json.dumps(good))
        if damage == "missing":
            del block["circuits"]
        elif damage == "counts":
            block["circuits"][4]["counts"]["2"] = 5  # nem kétbites bitstring
        elif damage == "shots":
            block["circuits"][4]["shots"] = "8192"
        else:
            block["evaluation"]["readout_matrices"]["before"] = [[1.0, 0.0]]
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(block, schema)


def test_every_phase_11_block_matches_the_retrofitted_schema(data: Path) -> None:
    schema = _json(data / "f11" / "schema" / "block.schema.json")
    jsonschema.Draft202012Validator.check_schema(schema)
    blocks = _f11_blocks(data)
    assert len(blocks) == 10  # B0 és C1…C9
    for path in blocks:
        jsonschema.validate(_json(path), schema)
    broken = _json(blocks[0])
    del broken["hardware_mha"]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(broken, schema)


def test_schema_documents_describe_every_top_level_field(data: Path) -> None:
    """Az angol mezőleírás minden felső szintű mezőt megnevez (kód nélkül is érthető adat)."""
    for phase, sample in (("f12", "p0.json"), ("f11", "c1.json")):
        text = (data / phase / "SCHEMA.md").read_text(encoding="utf-8")
        for field in _json(data / phase / sample):
            assert f"`{field}`" in text, f"{phase}/SCHEMA.md: hiányzik a(z) {field} mező leírása"
    forecast_text = (data / "f12" / "SCHEMA.md").read_text(encoding="utf-8")
    for field in _json(data / "f12" / "forecast" / "p0.json"):
        assert f"`{field}`" in forecast_text
    assert (data / "f12" / "README.md").is_file()


# --- lapos CSV ------------------------------------------------------------------------------------


def test_committed_csv_files_are_exactly_what_the_exporter_writes(
    data: Path, exporter: ModuleType, tmp_path: Path
) -> None:
    written = exporter.export_all(data, tmp_path)
    names = {p.name for p in written}
    assert names == {
        "f12_counts.csv",
        "f12_energies.csv",
        "f12_calibration.csv",
        "f12_hamiltonian.csv",
        "f11_energies.csv",
        "f11_runs.csv",
        "f11_calibration.csv",
    }
    for path in written:
        committed = data / path.name[:3] / path.name
        assert committed.read_bytes() == path.read_bytes(), f"{committed} elavult — újra kell írni"
        assert b"\r" not in path.read_bytes()


def test_energies_are_recomputable_from_the_csv_files_without_project_code(data: Path) -> None:
    """A bitstring-gyakoriságokból és a Hamilton-együtthatókból, csak a CSV-kből (AC-12.10)."""
    hamiltonian: dict[str, list[dict[str, str]]] = {}
    for row in _rows(data / "f12" / "f12_hamiltonian.csv"):
        hamiltonian.setdefault(row["bond_length_angstrom"], []).append(row)
    counts: dict[tuple[str, str, str], dict[str, int]] = {}
    for row in _rows(data / "f12" / "f12_counts.csv"):
        if row["role"] == "h2":
            key = (row["block"], row["bond_length_angstrom"], row["basis"])
            counts.setdefault(key, {})[row["bitstring"]] = int(row["count"])
    published = {
        (r["block"], r["bond_length_angstrom"]): float(r["value_mha"])
        for r in _rows(data / "f12" / "f12_energies.csv")
        if r["category"] == "hardware" and r["name"] == "raw"
    }
    assert published
    for (block, bond), expected in published.items():
        energy = 0.0
        for term in hamiltonian[bond]:
            label = term["pauli_label"]
            letters = set(label) - {"I"}
            if not letters:
                energy += float(term["coefficient_ha"])
                continue
            table = counts[(block, bond, "Z" if letters == {"Z"} else "X")]
            total = sum(table.values())
            value = 0.0
            for bitstring, count in table.items():
                # a bitstring bal oldali jegye az 1., a jobb oldali a 0. logikai qubit
                parity = sum(
                    int(bit) for bit, letter in zip(bitstring, label, strict=True) if letter != "I"
                )
                value += (-1.0 if parity % 2 else 1.0) * count / total
            energy += float(term["coefficient_ha"]) * value
        first = hamiltonian[bond][0]
        error = (energy + float(first["energy_offset_ha"]) - float(first["full_ci_ha"])) * 1e3
        assert error == pytest.approx(expected, abs=1e-9)
        stored = _json(data / "f12" / f"{block.lower()}.json")["evaluation"]["hardware"]
        assert error == pytest.approx(stored[str(float(bond))]["raw_mha"], abs=1e-9)


def test_phase_11_csv_matches_the_block_files(data: Path) -> None:
    rows = _rows(data / "f11" / "f11_energies.csv")
    for path in _f11_blocks(data):
        block = _json(path)
        mine = {
            (r["category"], r["name"], r["bond_length_angstrom"]): float(r["value_mha"])
            for r in rows
            if r["block"] == block["block"]
        }
        for name, table in block["hardware_mha"].items():
            for bond, value in table.items():
                assert mine[("hardware", name, bond)] == value
        for name, table in block["model_mha"].items():
            for bond, value in table.items():
                assert mine[("model", name, bond)] == value


# --- áramkörök és változatlanság ------------------------------------------------------------------


def test_every_executed_circuit_is_stored_under_its_own_digest(data: Path) -> None:
    by_slot: dict[tuple[Any, ...], set[str]] = {}
    for path in _f12_blocks(data):
        block = _json(path)
        for circuit in block["circuits"]:
            stored = data / "f12" / "circuits" / f"{circuit['sha256']}.qasm3"
            assert hashlib.sha256(stored.read_bytes()).hexdigest() == circuit["sha256"]
            slot = (circuit["role"], circuit["bond"], circuit["basis"], circuit["prepared_state"])
            if block["kind"] != "pilot":
                by_slot.setdefault(slot, set()).add(circuit["sha256"])
    # a sorozat minden blokkja ugyanazokat az áramköröket futtatta (a pilot a befagyasztás előtti)
    assert all(len(digests) == 1 for digests in by_slot.values())


def _slot(circuit: dict[str, Any]) -> str:
    bond = "-" if circuit["bond"] is None else str(float(circuit["bond"]))
    basis = "-" if circuit["basis"] is None else str(circuit["basis"])
    state = "-" if circuit["prepared_state"] is None else str(int(circuit["prepared_state"]))
    return f"{circuit['role']}|{bond}|{basis}|{state}"


def test_the_circuit_manifest_is_the_pilot_and_every_series_block_ran_it(data: Path) -> None:
    """A befagyasztott áramkörök jegyzéke (``circuits/MANIFEST.json``): a pilot 17 áramköre
    szerep, geometria, bázis és előkészített állapot szerint — a sorozat ettől nem térhet el."""
    path = data / "f12" / "circuits" / "MANIFEST.json"
    raw = path.read_bytes()
    assert b"\r" not in raw and raw.endswith(b"\n")
    manifest = json.loads(raw)
    slots = manifest["slots"]
    assert list(slots) == sorted(slots) and len(slots) == 17
    assert len(set(slots.values())) == 13
    pilot = _json(data / "f12" / "p0.json")
    assert manifest["source_block"] == pilot["block"] == "P0"
    assert slots == {_slot(c): c["sha256"] for c in pilot["circuits"]}
    for digest in slots.values():
        assert (data / "f12" / "circuits" / f"{digest}.qasm3").is_file()
    for path in _f12_blocks(data):
        block = _json(path)
        if block["kind"] == "pilot":
            continue
        assert {_slot(c): c["sha256"] for c in block["circuits"]} == slots, path.name


def test_phase_11_data_files_are_byte_identical_to_the_released_ones(data: Path) -> None:
    """AC-12.9: a Fázis 11 mérési fájljai nem változtak (a `v1.1.0` kiadás kivonataival)."""
    lines = (data / "f11" / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    listed: dict[str, str] = {}
    for line in lines:
        if line.strip():
            digest, name = line.split("  ", 1)
            listed[name] = digest
    assert {"FROZEN", "analysis.json", "b0.json", *[f"c{i}.json" for i in range(1, 10)]} <= set(
        listed
    )
    for name, digest in listed.items():
        assert hashlib.sha256((data / "f11" / name).read_bytes()).hexdigest() == digest, name
