"""Fázis 12 — az elemző szkript fájlokon, szintetikus sorozaton és a valódi piloton (K6, AC-12.3).

A ``scripts/analyze_heron_jit.py`` a blokkfájlokat és a job előtt commitolt előrejelzés-fájlokat
olvassa; itt ismert tulajdonságú, mesterséges sorozatot írunk lemezre, és azt elemeztetjük.

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest

from vqebd import heron_jit as jit
from vqebd.heron_model import protocol_fingerprint

pytestmark = pytest.mark.integration


def _load(path: Path, name: str) -> ModuleType:
    if not path.is_file():
        pytest.skip(f"{path.name} nincs a szállított image-ben")
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def script() -> ModuleType:
    root = Path(__file__).resolve().parents[2]
    return _load(root / "scripts" / "analyze_heron_jit.py", "analyze_heron_jit_under_test")


@pytest.fixture(scope="module")
def synthetic() -> ModuleType:
    here = Path(__file__).resolve().parents[1]
    return _load(here / "unit" / "test_heron_jit_analysis.py", "f12_synthetic_blocks")


Writer = Callable[..., Path]


@pytest.fixture
def write_series(tmp_path: Path, synthetic: ModuleType) -> Writer:
    """``count`` blokk lemezre írása; a „gép” kapurésze blokkonként ``tilt(n)``-nel tér el."""
    device = np.kron(synthetic._single(0.03, 0.08), synthetic._single(0.02, 0.10))

    def write(count: int, tilt: Callable[[int], float], *, names: list[str] | None = None) -> Path:
        (tmp_path / "forecast").mkdir(exist_ok=True)
        for position in range(count):
            number = position + 1
            name = names[position] if names else f"J{number}"
            block = synthetic._full_block(number, device, tilt=tilt(number), name=name)
            forecast = block.pop("forecast_data")
            raw = (json.dumps(forecast, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
            (tmp_path / "forecast" / f"{name.lower()}.json").write_bytes(raw)
            plan = jit.block_plan(number)
            payload = {
                "schema_version": 1,
                "block": name,
                "kind": "pilot" if name == "P0" else "confirmatory",
                "protocol_fingerprint": protocol_fingerprint(jit.PROTOCOL_F12),
                "physical_qubits": [1, 2],
                "forecast": {
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "commit_time_utc": f"2027-01-{number:02d}T09:00:00Z",
                },
                "job": {
                    "timestamps": {
                        "created": f"2027-01-{number:02d}T09:05:00Z",
                        "running": f"2027-01-{number:02d}T09:05:02Z",
                    },
                    "execution_spans": None,
                },
                "circuits": [
                    {"index": s.index, "role": s.role, **c}
                    for s, c in zip(plan, block["circuits"], strict=True)
                ],
                "evaluation": block["evaluation"],
                "bridge": None,
            }
            (tmp_path / f"{name.lower()}.json").write_text(
                json.dumps(payload, ensure_ascii=False), encoding="utf-8"
            )
        return tmp_path

    return write


def _quiet(n: int) -> float:
    return 0.002 * (n % 2)


def test_a_known_equivalent_series_is_declared_equivalent(
    script: ModuleType, write_series: Writer
) -> None:
    result = script.analyze_directory(write_series(24, _quiet))
    series = result["series"]
    assert series["blocks"] == [f"J{i}" for i in range(1, 25)]
    assert series["h12"]["model"] == jit.PROTOCOL_F12["h12_model"] == "MS-együtt"
    assert series["h12"]["decision"] == "equivalent" and series["h12"]["complete"] is True
    assert series["interim_look"]["stop"] is False
    assert series["interim_look"]["ucl_level"] == jit.PROTOCOL_F12["interim_ucl_level"]
    assert result["protocol"]["interim_ucl_level"] == 0.80
    assert series["interim_look"]["blocks"] == [f"J{i}" for i in range(1, 11)]
    assert set(series["descriptive"]) == {
        "F1_readout",
        "F2_model_ladder",
        "F3_error_budget",
        "F4_calibration_validity",
        "F5_mirror_and_coherence",
        "F6_variance",
        "F7_bridge",
        "F8_fresh_calibration",
        "F8_running_calibration",
    }
    assert series["descriptive"]["F8_running_calibration"] is None  # nincs ilyen fájl
    assert "MS-fix" not in series["descriptive"]["F2_model_ladder"]  # nincs pilot → nincs MS-fix
    assert "N-előző" in series["descriptive"]["F2_model_ladder"]
    assert all(row["forecast_sha256_ok"] for row in series["integrity"])
    assert all(row["forecast_committed_before_job"] for row in series["integrity"])


def test_a_known_model_error_is_rejected(script: ModuleType, write_series: Writer) -> None:
    """A „gép” kapurésze tartósan eltér a modelltől: az eltérés a sávon kívül, elutasítás."""
    result = script.analyze_directory(write_series(24, lambda n: 0.05 + _quiet(n)))
    h12 = result["series"]["h12"]
    assert abs(h12["geometries"]["0.735"]["mean"]) > 3.0
    assert h12["decision"] == "rejected"


def test_the_pilot_never_enters_the_test_but_serves_as_fixed_reference(
    script: ModuleType, write_series: Writer
) -> None:
    names = ["P0", *[f"J{i}" for i in range(1, 17)]]
    directory = write_series(17, _quiet, names=names)
    result = script.analyze_directory(directory)
    assert result["pilot"]["block"] == "P0"
    assert "P0" not in result["series"]["blocks"] and len(result["series"]["blocks"]) == 16
    assert result["series"]["h12"]["evaluable"] is True  # 16 blokk: rövidített, de értékelhető
    assert "MS-fix" in result["series"]["descriptive"]["F2_model_ladder"]


def test_no_interim_look_before_the_tenth_block(script: ModuleType, write_series: Writer) -> None:
    result = script.analyze_directory(write_series(9, _quiet))
    assert result["series"]["interim_look"] is None
    assert result["series"]["h12"]["decision"] == "not_evaluable"


def test_a_modified_forecast_file_stops_the_analysis(
    script: ModuleType, write_series: Writer
) -> None:
    """Az előrejelzés-fájl a job előtt rögzült: ha utólag megváltozott, az elemzés megáll."""
    directory = write_series(3, _quiet)
    path = directory / "forecast" / "j2.json"
    path.write_bytes(path.read_bytes().replace(b'"J2"', b'"J2" '))
    with pytest.raises(script.AnalysisError, match="J2"):
        script.analyze_directory(directory)
    assert script.main(["--data-dir", str(directory)]) == 2


def test_a_gap_in_the_series_stops_the_analysis(script: ModuleType, write_series: Writer) -> None:
    directory = write_series(3, _quiet)
    (directory / "j2.json").unlink()
    with pytest.raises(script.AnalysisError, match="J2"):
        script.analyze_directory(directory)


def test_a_block_from_another_protocol_stops_the_analysis(
    script: ModuleType, write_series: Writer
) -> None:
    directory = write_series(2, _quiet)
    payload = json.loads((directory / "j2.json").read_text(encoding="utf-8"))
    payload["protocol_fingerprint"] = "0" * 64
    (directory / "j2.json").write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(script.AnalysisError, match="protokoll"):
        script.analyze_directory(directory)


def test_a_forecast_committed_after_the_job_is_reported(
    script: ModuleType, write_series: Writer
) -> None:
    """AC-12.5: az előrejelzés commitja megelőzi a jobot — a sértést az elemzés kimutatja."""
    directory = write_series(2, _quiet)
    payload = json.loads((directory / "j1.json").read_text(encoding="utf-8"))
    payload["forecast"]["commit_time_utc"] = "2027-01-01T10:00:00Z"
    (directory / "j1.json").write_text(json.dumps(payload), encoding="utf-8")
    integrity = script.analyze_directory(directory)["series"]["integrity"]
    assert [row["forecast_committed_before_job"] for row in integrity] == [False, True]


def test_fresh_calibration_subset_uses_the_age_file(
    script: ModuleType, write_series: Writer
) -> None:
    directory = write_series(3, _quiet)
    records = [
        {"block": "J1", "age_h": 12.0, "first_job_running_utc": "2027-01-01T09:05:02+00:00"},
        {"block": "J2", "age_h": 80.0, "first_job_running_utc": "2027-01-02T09:05:02+00:00"},
        {"block": "J3", "age_h": 5.0, "first_job_running_utc": "2026-06-01T00:00:00+00:00"},
    ]
    (directory / "calibration_age.json").write_text(json.dumps({"blocks": records}), "utf-8")
    fresh = script.analyze_directory(directory)["series"]["descriptive"]["F8_fresh_calibration"]
    assert fresh["blocks"] == ["J1"]  # a J2 régi; a J3 rekordja nem ehhez a futáshoz tartozik
    assert fresh["unknown_age"] == ["J3"]


def test_the_real_pilot_is_analysed_and_stays_outside_the_series(
    script: ModuleType, repo_root: Path
) -> None:
    data = repo_root / "docs" / "figures" / "data" / "f12"
    if not (data / "p0.json").is_file():
        pytest.skip("a pilot adata nincs a szállított image-ben")
    result = script.analyze_directory(data, allow_other_protocol_pilot=True)
    pilot = result["pilot"]
    assert pilot["block"] == "P0" and pilot["integrity"]["forecast_sha256_ok"] is True
    assert pilot["integrity"]["forecast_committed_before_job"] is True
    assert pilot["execution_order"]["cal_before_shares_span_with_h2"] is True
    assert pilot["execution_order"]["cal_after_shares_span_with_h2"] is False
    assert pilot["F7_bridge"]["0.735"]["sampler_minus_estimator_raw"] == pytest.approx(
        4.84, abs=0.01
    )
    assert pilot["delta_mha"]["MS-együtt"]["0.735"] == pytest.approx(4.67, abs=0.01)
    assert "P0" not in result["series"]["blocks"]


def test_running_time_calibration_variant_is_read_from_its_file(
    script: ModuleType, write_series: Writer
) -> None:
    """F8: a job indulásakor érvényes kalibrációval újraszámolt modell (külön, hálózati lépés)."""
    directory = write_series(3, _quiet)
    records = [
        {"block": f"J{i}", "delta_mha": {"MS-együtt": {"0.735": 1.0 + i, "1.5": 0.5, "2.0": 0.0}}}
        for i in (1, 2, 3)
    ]
    (directory / "running_calibration.json").write_text(json.dumps({"blocks": records}), "utf-8")
    running = script.analyze_directory(directory)["series"]["descriptive"]["F8_running_calibration"]
    assert running["blocks"] == ["J1", "J2", "J3"]
    assert running["geometries"]["0.735"]["mean"] == pytest.approx(3.0)
    assert running["geometries"]["0.735"]["n"] == 3
