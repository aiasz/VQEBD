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
from typing import Any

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

    def write(
        count: int,
        tilt: Callable[[int], float],
        *,
        names: list[str] | None = None,
        bonds: tuple[float, ...] = (0.735, 1.5, 2.0),
        device_after: Any = None,
    ) -> Path:
        (tmp_path / "forecast").mkdir(exist_ok=True)
        for position in range(count):
            number = position + 1
            name = names[position] if names else f"J{number}"
            block = synthetic._full_block(
                number, device, tilt=tilt(number), name=name, bonds=bonds, device_after=device_after
            )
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
                    "job_id": f"job-{name.lower()}",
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
        "F2_paired_contrast",
        "F3_error_budget",
        "F4_calibration_validity",
        "F4_calibration_homogeneity",
        "F4_span_stratification",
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
    assert result["series"]["h12"]["decision"] == "in_progress"  # 16 blokk, lezárás nélkül
    assert "MS-fix" in result["series"]["descriptive"]["F2_model_ladder"]


def test_no_interim_look_before_the_tenth_block(script: ModuleType, write_series: Writer) -> None:
    result = script.analyze_directory(write_series(9, _quiet))
    assert result["series"]["interim_look"] is None
    assert result["series"]["h12"]["decision"] == "in_progress"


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


def test_a_stored_evaluation_that_the_raw_counts_do_not_reproduce_stops_the_analysis(
    script: ModuleType, write_series: Writer
) -> None:
    """Terv 8.2/3: a modell értéke az előrejelzés és a mért gyakoriságok rögzített függvénye.

    Az elemzés ezért nem a blokkfájlba mentett számnak hisz: újraszámolja a nyers adatból.
    """
    directory = write_series(3, _quiet)
    integrity = script.analyze_directory(directory)["series"]["integrity"]
    assert all(row["evaluation_reproduced"] is True for row in integrity)
    payload = json.loads((directory / "j2.json").read_text(encoding="utf-8"))
    payload["evaluation"]["delta_mha"]["MS-együtt"]["0.735"] -= 2.0
    (directory / "j2.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(script.AnalysisError, match=r"J2.*kiértékelés"):
        script.analyze_directory(directory)
    assert script.main(["--data-dir", str(directory)]) == 2


def test_altered_counts_no_longer_match_the_stored_evaluation(
    script: ModuleType, write_series: Writer
) -> None:
    directory = write_series(2, _quiet)
    payload = json.loads((directory / "j1.json").read_text(encoding="utf-8"))
    h2 = next(c for c in payload["circuits"] if c["role"] == "h2")
    top = max(h2["counts"], key=h2["counts"].get)
    other = next(k for k in ("00", "01", "10", "11") if k != top)
    moved = h2["counts"][top] // 10
    h2["counts"][top] -= moved
    h2["counts"][other] = h2["counts"].get(other, 0) + moved
    (directory / "j1.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(script.AnalysisError, match=r"J1.*kiértékelés"):
        script.analyze_directory(directory)


def test_a_series_stopped_by_the_interim_look_gets_no_verdict_from_later_blocks(
    script: ModuleType, write_series: Writer
) -> None:
    """Terv 7/3: ha a 10. blokk utáni szabály megállít, a H12 ítélete „nem igazolható”,
    akkor is, ha a sorozat (kiegészítő blokkokkal) folytatódott."""

    def restless_start(n: int) -> float:
        return (0.25 if n % 2 else -0.25) if n <= 10 else _quiet(n)

    result = script.analyze_directory(write_series(24, restless_start))
    series = result["series"]
    assert series["interim_look"]["stop"] is True
    assert series["h12"]["decision"] == "not_demonstrable"
    assert series["h12"]["stopped_by_interim_look"] is True
    assert series["h12"]["geometries"]["0.735"]["n"] == 24  # leíróként minden blokk közölve
    calm = script.analyze_directory(write_series(24, _quiet))["series"]["h12"]
    assert calm["stopped_by_interim_look"] is False and calm["decision"] == "equivalent"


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
    assert pilot["integrity"]["evaluation_reproduced"] is True  # a valódi nyers adatból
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


# --- ítélet csak lezárt sorozatból (terv 7/6) --------------------------------------------------


def _declare_end(directory: Path, **fields: Any) -> None:
    declaration = {
        "declared_utc": "2027-02-10T08:00:00Z",
        "last_block": "J17",
        "reason": "device_retired",
        "description": "a szolgáltató bejelentette az eszköz kivonását",
        **fields,
    }
    (directory / "SERIES_ENDED.json").write_text(json.dumps(declaration), encoding="utf-8")


def test_a_running_series_gets_no_verdict_until_its_end_is_declared(
    script: ModuleType, write_series: Writer, capsys: pytest.CaptureFixture[str]
) -> None:
    """A 16–23 blokkos sorozat nem kap ítéletet attól, hogy éppen kedvezően áll."""
    directory = write_series(17, _quiet)
    running = script.analyze_directory(directory)["series"]
    assert running["h12"]["decision"] == "in_progress" and running["h12"]["evaluable"] is False
    assert running["ended"] is None
    assert running["h12"]["geometries"]["0.735"]["n"] == 17
    assert script.main(["--data-dir", str(directory)]) == 0
    assert "folyamatban" in capsys.readouterr().err
    _declare_end(directory)
    ended = script.analyze_directory(directory)["series"]
    assert ended["h12"]["decision"] == "equivalent" and ended["h12"]["ended"] is True
    assert ended["ended"]["reason"] == "device_retired" and ended["ended"]["last_block"] == "J17"
    assert ended["ended"]["declared_utc"] == "2027-02-10T08:00:00Z"


def test_the_end_of_the_series_must_be_declared_with_a_listed_external_reason(
    script: ModuleType, write_series: Writer
) -> None:
    directory = write_series(17, _quiet)
    _declare_end(directory, reason="the_results_look_good")
    with pytest.raises(script.AnalysisError, match="the_results_look_good"):
        script.analyze_directory(directory)
    _declare_end(directory, last_block="J16")  # nem az utolsó mentett blokk
    with pytest.raises(script.AnalysisError, match="J16"):
        script.analyze_directory(directory)
    _declare_end(directory, declared_utc="tegnap")
    with pytest.raises(script.AnalysisError, match="declared_utc"):
        script.analyze_directory(directory)
    (directory / "SERIES_ENDED.json").write_text("[]", encoding="utf-8")
    with pytest.raises(script.AnalysisError, match="SERIES_ENDED"):
        script.analyze_directory(directory)
    assert script.main(["--data-dir", str(directory)]) == 2
    for reason in ("device_retired", "device_unavailable", "access_terminated", "end_date_reached"):
        _declare_end(directory, reason=reason, declared_utc="2027-05-01T08:00:00Z")
        assert script.analyze_directory(directory)["series"]["h12"]["evaluable"] is True


def test_the_end_date_cannot_be_invoked_before_the_end_date(
    script: ModuleType, write_series: Writer
) -> None:
    """A határnapra hivatkozó lezárás (terv 7/6 d) a határnap előtt nem mondható ki."""
    directory = write_series(17, _quiet)
    _declare_end(directory, reason="end_date_reached", declared_utc="2027-04-29T23:59:59Z")
    with pytest.raises(script.AnalysisError, match="2027-04-30"):
        script.analyze_directory(directory)
    assert script.main(["--data-dir", str(directory)]) == 2
    _declare_end(directory, reason="end_date_reached", declared_utc="2027-04-30T00:00:00Z")
    assert script.analyze_directory(directory)["series"]["h12"]["evaluable"] is True
    _declare_end(directory, reason="device_retired", declared_utc="2027-02-10T08:00:00Z")
    assert script.analyze_directory(directory)["series"]["h12"]["evaluable"] is True


def test_the_end_cannot_be_declared_before_the_last_block_ran(
    script: ModuleType, write_series: Writer
) -> None:
    """A nyilatkozat a sorozat végét mondja ki: nem kelhet az utolsó blokk jobja előtt."""
    directory = write_series(17, _quiet)  # a J17 jobja 2027-01-17T09:05:00Z-kor jött létre
    _declare_end(directory, declared_utc="2027-01-17T09:05:00Z")
    with pytest.raises(script.AnalysisError, match="J17"):
        script.analyze_directory(directory)
    _declare_end(directory, declared_utc="2027-01-17T09:05:01Z")
    assert script.analyze_directory(directory)["series"]["h12"]["evaluable"] is True


def test_a_declared_end_before_the_sixteenth_block_gives_no_verdict(
    script: ModuleType, write_series: Writer
) -> None:
    directory = write_series(15, _quiet)
    _declare_end(directory, last_block="J15")
    h12 = script.analyze_directory(directory)["series"]["h12"]
    assert h12["decision"] == "not_evaluable" and h12["ended"] is True


# --- mely blokkok számítanak (terv 6.) ---------------------------------------------------------


def test_only_canonically_named_block_files_enter_the_series(
    script: ModuleType, write_series: Writer
) -> None:
    """Egy ``j01.json`` a J1-et kétszer számoltatná, és a J24-et kiszorítaná a próbából."""
    directory = write_series(3, _quiet)
    alias = directory / "j01.json"
    alias.write_bytes((directory / "j1.json").read_bytes())
    with pytest.raises(script.AnalysisError, match=r"j01\.json"):
        script.analyze_directory(directory)
    alias.unlink()
    beyond = directory / "j25.json"
    beyond.write_bytes((directory / "j1.json").read_bytes())
    with pytest.raises(script.AnalysisError, match=r"j25\.json"):
        script.analyze_directory(directory)
    beyond.unlink()
    partial = directory / "j4.partial.json"
    partial.write_text("{}", encoding="utf-8")
    # befejezetlen blokk: az üzenet megmondja a teendőt (nem "szabálytalan név")
    with pytest.raises(script.AnalysisError, match=r"j4\.partial\.json.*befejezetlen.*--recover"):
        script.analyze_directory(directory)
    partial.unlink()
    for kept in ("j2_onellenorzes_1.json", "j3_megszakadt_1.partial.json"):
        (directory / kept).write_text("{}", encoding="utf-8")
    series = script.analyze_directory(directory)["series"]
    assert series["blocks"] == ["J1", "J2", "J3"]
    assert series["preserved_attempts"] == [
        "j2_onellenorzes_1.json",
        "j3_megszakadt_1.partial.json",
    ]


def _rewrite(directory: Path, name: str, change: Callable[[dict[str, Any]], None]) -> None:
    path = directory / f"{name}.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    change(payload)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def test_the_same_job_cannot_be_counted_as_two_blocks(
    script: ModuleType, write_series: Writer
) -> None:
    directory = write_series(3, _quiet)
    _rewrite(directory, "j3", lambda p: p["job"].update(job_id="job-j2"))
    with pytest.raises(script.AnalysisError, match="job-j2"):
        script.analyze_directory(directory)
    _rewrite(directory, "j3", lambda p: p["job"].pop("job_id"))
    with pytest.raises(script.AnalysisError, match="J3"):
        script.analyze_directory(directory)


def test_the_job_of_the_pilot_cannot_be_counted_as_a_series_block(
    script: ModuleType, write_series: Writer
) -> None:
    """A pilot soha nem része a próbának — más néven, sorozatblokként sem."""
    directory = write_series(3, _quiet, names=["P0", "J1", "J2"])
    assert script.analyze_directory(directory)["series"]["blocks"] == ["J1", "J2"]
    _rewrite(directory, "j2", lambda p: p["job"].update(job_id="job-p0"))
    with pytest.raises(script.AnalysisError, match=r"J2.*job-p0"):
        script.analyze_directory(directory)


def test_blocks_must_follow_each_other_in_time(script: ModuleType, write_series: Writer) -> None:
    directory = write_series(3, _quiet)
    _rewrite(
        directory, "j3", lambda p: p["job"]["timestamps"].update(created="2027-01-02T09:05:00Z")
    )
    with pytest.raises(script.AnalysisError, match="időrend"):
        script.analyze_directory(directory)
    _rewrite(directory, "j3", lambda p: p["job"]["timestamps"].pop("created"))
    with pytest.raises(script.AnalysisError, match="J3"):
        script.analyze_directory(directory)


def test_a_forecast_written_for_another_block_is_refused(
    script: ModuleType, write_series: Writer
) -> None:
    directory = write_series(3, _quiet)
    forecast = directory / "forecast" / "j2.json"
    raw = forecast.read_bytes().replace(b'"block": "J2"', b'"block": "J3"')
    assert raw != forecast.read_bytes()
    forecast.write_bytes(raw)
    _rewrite(
        directory, "j2", lambda p: p["forecast"].update(sha256=hashlib.sha256(raw).hexdigest())
    )
    with pytest.raises(script.AnalysisError, match=r"J2.*J3"):
        script.analyze_directory(directory)


def test_a_block_with_a_failed_self_check_does_not_enter_the_test(
    script: ModuleType, write_series: Writer
) -> None:
    """Terv 5.2 és 6.: a bukott önellenőrzésű blokknak nincs érvényes adata — meg kell ismételni."""
    directory = write_series(3, _quiet)
    forecast = json.loads((directory / "forecast" / "j2.json").read_text(encoding="utf-8"))

    def swap_calibration(payload: dict[str, Any]) -> None:
        first, second = [c for c in payload["circuits"] if c["role"] == "cal_before"][:2]
        first["counts"], second["counts"] = second["counts"], first["counts"]
        payload["evaluation"] = jit.evaluate_block(
            forecast, [c["counts"] for c in payload["circuits"]]
        )

    _rewrite(directory, "j2", swap_calibration)
    saved = json.loads((directory / "j2.json").read_text(encoding="utf-8"))
    assert saved["evaluation"]["self_check"]["passed"] is False  # a mentett kiértékelés önazonos
    with pytest.raises(script.AnalysisError, match=r"J2.*j2_onellenorzes_K\.json"):
        script.analyze_directory(directory)
    assert script.main(["--data-dir", str(directory)]) == 2
    (directory / "j2.json").rename(directory / "j2_onellenorzes_1.json")
    with pytest.raises(
        script.AnalysisError, match="hiányzik J2"
    ):  # megőrizve, de még nincs megismételve
        script.analyze_directory(directory)


def test_a_series_without_all_three_geometries_gets_no_verdict(
    script: ModuleType, write_series: Writer
) -> None:
    directory = write_series(24, _quiet, bonds=(0.735, 1.5))
    with pytest.raises(script.AnalysisError, match="geometri"):
        script.analyze_directory(directory)


def _on_evaluation(
    change: Callable[[dict[str, Any]], None],
) -> Callable[[dict[str, Any]], None]:
    def apply(payload: dict[str, Any]) -> None:
        change(payload["evaluation"])

    return apply


def test_every_stored_number_is_checked_against_the_raw_counts(
    script: ModuleType, write_series: Writer
) -> None:
    """Nem csak a H12 bemenete: a leíró eredmények (F1, F3–F5) forrása sem írható át."""
    changes: list[Callable[[dict[str, Any]], None]] = [
        lambda e: e["readout_matrices"]["after"][0].__setitem__(0, 0.5),
        lambda e: e["readout_matrices"]["pooled"][1].__setitem__(1, 0.9),
        lambda e: e["hardware"]["0.735"].__setitem__("mitigated_mha", 0.0),
        lambda e: e["mirror"].__setitem__("mitigated_return", 0.999),
        lambda e: e["coherence"]["echo"]["mitigated_p0"].__setitem__(0, 0.5),
        lambda e: e["self_check"].__setitem__("passed", False),
        lambda e: e.__setitem__("extra", 1),
        lambda e: e.pop("mirror"),
        lambda e: e["hardware"]["0.735"]["pauli"].__setitem__("ZZ", "0.9"),
    ]
    for change in changes:
        directory = write_series(2, _quiet)
        _rewrite(directory, "j2", _on_evaluation(change))
        with pytest.raises(script.AnalysisError, match=r"J2.*kiértékelés"):
            script.analyze_directory(directory)
    # egyetlen lövésnyi változás sem fér a tűrésbe; a kerekítési zaj igen
    directory = write_series(2, _quiet)
    _rewrite(
        directory,
        "j2",
        lambda p: p["evaluation"]["delta_mha"]["MS-együtt"].__setitem__(
            "0.735", p["evaluation"]["delta_mha"]["MS-együtt"]["0.735"] + 1e-12
        ),
    )
    script.analyze_directory(directory)
    _rewrite(
        directory,
        "j2",
        lambda p: p["evaluation"]["delta_mha"]["MS-együtt"].__setitem__(
            "0.735", p["evaluation"]["delta_mha"]["MS-együtt"]["0.735"] + 1e-6
        ),
    )
    with pytest.raises(script.AnalysisError, match=r"J2.*kiértékelés"):
        script.analyze_directory(directory)


def test_a_malformed_block_file_ends_as_an_analysis_error_not_a_traceback(
    script: ModuleType, write_series: Writer
) -> None:
    breakers: list[Callable[[dict[str, Any]], None]] = [
        lambda p: p.pop("circuits"),
        lambda p: p.pop("evaluation"),
        lambda p: p.pop("job"),
        lambda p: p["circuits"][0].__setitem__("counts", {"0x1": 5}),
        lambda p: p["circuits"][0].__setitem__("counts", {}),
        lambda p: p["circuits"].pop(),
        lambda p: p.__setitem__("circuits", "nincs"),
    ]
    for breaker in breakers:
        directory = write_series(2, _quiet)
        _rewrite(directory, "j2", breaker)
        with pytest.raises(script.AnalysisError, match=r"J2|j2"):
            script.analyze_directory(directory)
        assert script.main(["--data-dir", str(directory)]) == 2
    directory = write_series(2, _quiet)
    (directory / "j2.json").write_text("{nem json", encoding="utf-8")
    with pytest.raises(script.AnalysisError, match="j2"):
        script.analyze_directory(directory)
    assert script.main(["--data-dir", str(directory)]) == 2
    (directory / "j2.json").write_text("[1, 2]", encoding="utf-8")
    assert script.main(["--data-dir", str(directory)]) == 2
    # a betöltés után, a számolás közben kiderülő szerkezeti hiba is elemzési hiba
    directory = write_series(2, _quiet)
    _rewrite(directory, "j2", lambda p: p["job"].__setitem__("execution_spans", [{"start": "x"}]))
    with pytest.raises(script.AnalysisError, match="hibás szerkezetű"):
        script.analyze_directory(directory)
    assert script.main(["--data-dir", str(directory)]) == 2


# --- az előre megnevezett érzékenységi vizsgálatok és összehasonlítók a kimenetben -------------


def test_the_full_series_carries_the_named_sensitivity_analyses(
    script: ModuleType, write_series: Writer
) -> None:
    result = script.analyze_directory(write_series(24, _quiet))
    series = result["series"]
    sensitivity = series["sensitivity"]
    assert set(sensitivity) == {
        "alternative_model",
        "batch_means",
        "serial_dependence",
        "robust_location",
        "leave_one_out",
        "odd_even",
    }
    assert sensitivity["alternative_model"]["model"] == "MS-előtte"
    assert sensitivity["alternative_model"]["concordant"] is True
    assert sensitivity["batch_means"]["batches"] == 6
    assert sensitivity["batch_means"]["geometries"]["0.735"]["within_delta"] is True
    assert sensitivity["robust_location"]["geometries"]["2.0"]["n"] == 24
    assert sensitivity["leave_one_out"]["decision_changes"] == []
    assert series["h12"]["geometries"]["0.735"]["classification"] == "equivalent"
    ladder = series["descriptive"]["F2_model_ladder"]
    assert "MS-ideális" in ladder and abs(ladder["MS-ideális"]["0.735"]["mean"]) > 1.0
    assert set(series["descriptive"]["F2_paired_contrast"]) == {"MK", "MKa", "MS-ideális"}
    homogeneity = series["descriptive"]["F4_calibration_homogeneity"]
    assert len(homogeneity["blocks"]) == 24 and homogeneity["series"]["p_value"] > 0.99
    strata = series["descriptive"]["F4_span_stratification"]
    assert len(strata["unknown"]["blocks"]) == 24  # a mesterséges blokkokban nincs szakaszadat
    share = series["descriptive"]["F6_variance"]["0.735"]["perfect_model_share_within_delta"]
    assert 0.3 < share < 0.9
    assert series["preserved_attempts"] == [] and series["ended"] is None


def test_a_verdict_that_depends_on_the_calibration_set_is_flagged(
    script: ModuleType,
    write_series: Writer,
    synthetic: ModuleType,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Ha az MS-együtt és az MS-előtte más ítéletet ad, az elemzés ezt kiírja (terv 5.7, 8.4)."""
    other = np.kron(synthetic._single(0.15, 0.08), synthetic._single(0.02, 0.10))
    directory = write_series(24, _quiet, device_after=other)
    series = script.analyze_directory(directory)["series"]
    alternative = series["sensitivity"]["alternative_model"]
    assert series["h12"]["decision"] == "rejected"  # az összevont mátrix nem a mérés alatti
    assert alternative["h12"]["decision"] == "equivalent" and alternative["concordant"] is False
    assert series["descriptive"]["F4_calibration_homogeneity"]["series"]["p_value"] < 1e-6
    capsys.readouterr()
    assert script.main(["--data-dir", str(directory)]) == 0
    assert "kalibráló készlet" in capsys.readouterr().err


def test_the_real_pilot_shows_the_two_calibration_sets_disagree(
    script: ModuleType, repo_root: Path
) -> None:
    """A pilot két saját kalibráló készlete kimutathatóan eltér (χ² = 21,27; 10 szabadsági fok)."""
    data = repo_root / "docs" / "figures" / "data" / "f12"
    if not (data / "p0.json").is_file():
        pytest.skip("a pilot adata nincs a szállított image-ben")
    pilot = script.analyze_directory(data, allow_other_protocol_pilot=True)["pilot"]
    row = pilot["F4_calibration_homogeneity"]["blocks"][0]
    assert row["chi2"] == pytest.approx(21.27, abs=0.01) and row["dof"] == 10
    assert row["p_value"] == pytest.approx(0.019, abs=0.001)
    per_state = [(round(s["chi2"], 2), s["dof"]) for s in row["per_prepared_state"]]
    assert per_state == [(8.67, 2), (11.54, 3), (0.5, 2), (0.56, 3)]
    by_set = row["model_mha"]["0.735"]
    assert by_set["before"] == pytest.approx(21.34, abs=0.01)
    assert by_set["after"] == pytest.approx(29.93, abs=0.01)
    assert by_set["pooled"] == pytest.approx(23.06, abs=0.01)
    assert set(pilot["delta_mha"]) >= {"MS-együtt", "MS-előtte", "MK", "MKa", "MS-ideális"}


def test_the_real_forecast_points_give_the_ground_state_and_the_right_bit_order(
    script: ModuleType, repo_root: Path
) -> None:
    """Az MS-ideális alapja: a zajmentes eloszlás az alapállapoté, a projekt bitsorrendjében.

    A valódi előrejelzés-fájl kiolvasás előtti (kapuzajos) eloszlása ettől alig tér el; a
    felcserélt qubitekkel számolt változat viszont nagyon.
    """
    path = repo_root / "docs" / "figures" / "data" / "f12" / "forecast" / "p0.json"
    if not path.is_file():
        pytest.skip("a pilot adata nincs a szállított image-ben")
    forecast = json.loads(path.read_text(encoding="utf-8"))
    for point in forecast["points"]:
        dist_z, dist_x = script.ana.ideal_distributions(point)
        energy = jit.energy_from_distributions(
            point["pauli_labels"], point["pauli_coeffs"], dist_z, dist_x
        )
        assert abs(jit.energy_error_mha(energy, point)) < 1e-3
        z_index, x_index = jit.h2_indices(forecast["circuits"], point["bond_length"])
        pre_z = np.array(forecast["circuits"][z_index]["pre_readout_distribution"])
        pre_x = np.array(forecast["circuits"][x_index]["pre_readout_distribution"])
        assert np.abs(np.array(dist_z) - pre_z).max() < 0.01
        assert np.abs(np.array(dist_x) - pre_x).max() < 0.01
        assert np.abs(np.array(dist_z)[[0, 2, 1, 3]] - pre_z).max() > 0.3  # felcserélt qubitek


def test_noise_free_simulation_of_the_measuring_circuits_gives_the_ideal_distributions(
    script: ModuleType, repo_root: Path
) -> None:
    """A valóban futtatott mérőáramkörök zaj nélkül pontosan az MS-ideális eloszlásait adják."""
    from qiskit_aer import AerSimulator
    from qiskit_ibm_runtime.fake_provider import FakeFez

    prepare = repo_root / "scripts" / "run_hardware_pes.py"
    if not prepare.is_file():
        pytest.skip("scripts/ nincs a szállított image-ben")
    module = _load(prepare, "run_hardware_pes_for_ideal_model")
    prepared = module.prepare((0.735, 1.5, 2.0), 20260922)
    backend = FakeFez()
    isa = jit.transpile_ansatz(
        prepared["circuit"], backend, seed_transpiler=prepared["seeds"].transpiler, layout=[1, 2]
    )
    for number in (1, 2):  # a páros blokkban a geometriák sorrendje fordított
        plan = jit.block_plan(number)
        circuits = jit.build_block_circuits(plan, isa, prepared["points"], backend)
        simulated = jit.exact_distributions(circuits, AerSimulator(method="density_matrix"), [1, 2])
        for prepared_point in prepared["points"]:
            point = {  # ugyanúgy, ahogy a futtató az előrejelzés-fájlba írja
                **prepared_point,
                "pauli_labels": prepared_point["observable"].paulis.to_labels(),
                "pauli_coeffs": [float(c.real) for c in prepared_point["observable"].coeffs],
            }
            dist_z, dist_x = script.ana.ideal_distributions(point)
            index = {
                s.basis: s.index
                for s in plan
                if s.role == "h2" and s.bond == float(point["bond_length"])
            }
            assert np.abs(simulated[index["Z"]] - np.array(dist_z)).max() < 1e-4
            assert np.abs(simulated[index["X"]] - np.array(dist_x)).max() < 1e-4
