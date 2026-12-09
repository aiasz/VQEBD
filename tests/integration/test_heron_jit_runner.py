"""Fázis 12 — a blokkfuttató védelmei és a zárt hurkú próba „virtuális eszközzel” (K4, K5).

A ``scripts/run_heron_jit_blocks.py`` hálózat és kvóta nélkül: az IBM-szolgáltatás hamis, a
Sampler egy Aer-szimulátor ismert kiolvasási hibával (AC-12.2, AC-12.4, AC-12.6).

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import numpy as np
import pytest
from qiskit.primitives import BackendSamplerV2
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, ReadoutError, depolarizing_error

from vqebd import heron_jit as jit
from vqebd.hardware import HardwareNotAllowedError
from vqebd.heron_model import protocol_fingerprint

pytestmark = pytest.mark.integration

Q1_ERROR = ReadoutError([[0.98, 0.02], [0.10, 0.90]])
Q2_ERROR = ReadoutError([[0.94, 0.06], [0.01, 0.99]])
GOOD_STATE = {
    "head": "a" * 40,
    "branch": "main",
    "commit_time_utc": "2026-12-15T09:00:00Z",
    "tracked": True,
    "matches_head": True,
    "pushed": True,
}


@pytest.fixture(scope="module")
def fake_backend() -> Any:
    from qiskit_ibm_runtime.fake_provider import FakeFez

    return FakeFez()


def _device(backend: Any, *, extra_cz_error: float = 0.0) -> Any:
    """A „virtuális eszköz”: a közölt kapuzaj + ismert, aszimmetrikus kiolvasási hiba."""
    noise = NoiseModel.from_backend(backend, readout_error=False)
    if extra_cz_error:
        error = depolarizing_error(extra_cz_error, 2)
        noise.add_quantum_error(error, ["cz"], [1, 2], warnings=False)
        noise.add_quantum_error(error, ["cz"], [2, 1], warnings=False)
    noise.add_readout_error(Q1_ERROR, [1], warnings=False)
    noise.add_readout_error(Q2_ERROR, [2], warnings=False)
    return AerSimulator(method="density_matrix", noise_model=noise)


@pytest.fixture(scope="module")
def runner_module(repo_root: Path) -> ModuleType:
    path = repo_root / "scripts" / "run_heron_jit_blocks.py"
    if not path.is_file():
        pytest.skip("scripts/ nincs a szállított image-ben")
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location("run_heron_jit_blocks_under_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def prepared(runner_module: ModuleType) -> dict[str, Any]:
    result: dict[str, Any] = runner_module.prep.prepare((0.735, 1.5, 2.0), 20260922)
    return result


class FakeService:
    def __init__(self, backend: Any, consumed: float = 100.0) -> None:
        self._backend = backend
        self.consumed = consumed

    def usage(self) -> dict[str, Any]:
        return {"usage_consumed_seconds": self.consumed, "usage_limit_seconds": 600.0}

    def backend(self, name: str) -> Any:
        return self._backend

    def job(self, job_id: str) -> Any:
        metrics = {
            "usage": {"quantum_seconds": 30, "status": "complete"},
            "timestamps": {"created": "c", "running": "r", "finished": "f"},
        }
        return SimpleNamespace(metrics=lambda: metrics)


@pytest.fixture
def env(
    runner_module: ModuleType,
    fake_backend: Any,
    prepared: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> SimpleNamespace:
    """A futtató hamis szolgáltatással és virtuális eszközzel; a számlálók a hívásokat rögzítik."""
    calls = SimpleNamespace(sampler=0, bridge=0, service=FakeService(fake_backend))
    monkeypatch.setattr(runner_module, "connect_service", lambda: calls.service)
    monkeypatch.setattr(runner_module.prep, "prepare", lambda bonds, seed: prepared)
    monkeypatch.setattr(runner_module, "committed_state", lambda root, rel: dict(GOOD_STATE))

    def make_sampler(backend: Any) -> Any:
        calls.sampler += 1
        return BackendSamplerV2(backend=_device(fake_backend), options={"seed_simulator": 5})

    def make_bridge(prepared_: dict[str, Any], layout: list[int], args: Any) -> dict[int, Any]:
        calls.bridge += 1
        isa = jit.transpile_ansatz(
            prepared_["circuit"],
            fake_backend,
            seed_transpiler=prepared_["seeds"].transpiler,
            layout=layout,
        )

        def evaluate(observables: Any, thetas: Any) -> list[dict[str, float]]:
            return [
                {"evs": -1.85, "stds": 0.003, "ensemble_standard_error": 0.003} for _ in observables
            ]

        return {
            level: SimpleNamespace(
                isa_circuit=isa,
                physical_qubits=[1, 2],
                last_job_id=f"bridge-{level}",
                evaluate_observables=evaluate,
            )
            for level in (0, 1)
        }

    monkeypatch.setattr(runner_module, "make_sampler", make_sampler)
    monkeypatch.setattr(runner_module, "make_bridge", make_bridge)
    monkeypatch.setenv("VQEBD_ALLOW_HARDWARE", "true")
    data_dir = tmp_path / "f12"
    data_dir.mkdir()
    (data_dir / "FROZEN").write_text(
        protocol_fingerprint(jit.PROTOCOL_F12) + "\n", encoding="utf-8"
    )

    def run(*extra: str, block: str = "J1") -> int:
        argv = ["--block", block, "--data-dir", str(data_dir), "--repo-root", str(tmp_path)]
        code: int = runner_module.main([*argv, *extra])
        return code

    return SimpleNamespace(run=run, calls=calls, data_dir=data_dir, module=runner_module)


@pytest.fixture(scope="module")
def forecast_text(
    runner_module: ModuleType,
    fake_backend: Any,
    prepared: dict[str, Any],
    tmp_path_factory: pytest.TempPathFactory,
) -> dict[str, str]:
    """Egy-egy szárazfutás előrejelzés-fájlja (J1 és P0) — a tesztek ezt másolják be."""
    patch = pytest.MonkeyPatch()
    patch.setattr(runner_module, "connect_service", lambda: FakeService(fake_backend))
    patch.setattr(runner_module.prep, "prepare", lambda bonds, seed: prepared)
    texts: dict[str, str] = {}
    try:
        for block in ("J1", "P0"):
            root = tmp_path_factory.mktemp(f"dry_{block.lower()}")
            argv = ["--block", block, "--data-dir", str(root), "--repo-root", str(root)]
            assert runner_module.main([*argv, "--dry-run"]) == 0
            texts[block] = (root / "forecast" / f"{block.lower()}.json").read_text("utf-8")
    finally:
        patch.undo()
    return texts


def _place_forecast(env: SimpleNamespace, text: str, block: str = "J1") -> Path:
    path: Path = env.data_dir / "forecast" / f"{block.lower()}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


# --- szárazfutás --------------------------------------------------------------------------------


def test_dry_run_writes_the_forecast_and_the_circuits_but_sends_nothing(
    env: SimpleNamespace, capsys: pytest.CaptureFixture[str]
) -> None:
    assert env.run("--dry-run") == 0
    forecast = json.loads((env.data_dir / "forecast" / "j1.json").read_text("utf-8"))
    assert forecast["block"] == "J1" and len(forecast["circuits"]) == 17
    assert set(forecast["models_mha"]) == {"MK", "MKa", "no_readout"}
    assert forecast["naive_mha"] is None
    assert forecast["protocol_fingerprint"] == protocol_fingerprint(jit.PROTOCOL_F12)
    files = {p.name for p in (env.data_dir / "circuits").iterdir()}
    digests = {c["sha256"] for c in forecast["circuits"]}
    assert files == {f"{d}.qasm3" for d in digests} | {f"{d}.qpy" for d in digests}
    from qiskit import qpy

    digest = forecast["circuits"][4]["sha256"]  # a QPY-másolat ugyanaz az áramkör (terv 5.6)
    with (env.data_dir / "circuits" / f"{digest}.qpy").open("rb") as handle:
        assert jit.circuit_digest(qpy.load(handle)[0]) == digest
    assert env.calls.sampler == 0 and env.calls.bridge == 0
    assert not (env.data_dir / "j1.json").exists()
    out = capsys.readouterr().out
    assert "30.0 s" in out and "37.5 s" in out and "beküldés nem történt" in out


def test_the_pilot_estimate_includes_the_bridge(
    env: SimpleNamespace, capsys: pytest.CaptureFixture[str]
) -> None:
    assert env.run("--dry-run", block="P0") == 0
    assert "69.0 s" in capsys.readouterr().out


def test_quota_gate_refuses_even_a_dry_run_above_eighty_percent(
    env: SimpleNamespace, capsys: pytest.CaptureFixture[str]
) -> None:
    env.calls.service.consumed = 450.0  # 450 + 37,5 > 480
    assert env.run("--dry-run") == 2
    assert "MEGTAGADVA" in capsys.readouterr().err
    assert not (env.data_dir / "forecast").exists()


# --- a beküldés feltételei ----------------------------------------------------------------------


def test_submission_needs_the_explicit_hardware_permission(
    env: SimpleNamespace, forecast_text: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    _place_forecast(env, forecast_text["J1"])
    monkeypatch.delenv("VQEBD_ALLOW_HARDWARE")
    with pytest.raises(HardwareNotAllowedError):
        env.run()
    assert env.calls.sampler == 0


def test_a_series_block_needs_the_frozen_protocol_but_the_pilot_does_not(
    env: SimpleNamespace, forecast_text: dict[str, str]
) -> None:
    (env.data_dir / "FROZEN").unlink()
    _place_forecast(env, forecast_text["J1"])
    with pytest.raises(RuntimeError, match="nincs befagyasztva"):
        env.run()
    (env.data_dir / "FROZEN").write_text("0" * 64 + "\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="módosult"):
        env.run()
    (env.data_dir / "FROZEN").unlink()
    _place_forecast(env, forecast_text["P0"], "P0")
    assert env.run(block="P0") == 0  # a pilot a befagyasztás előtt fut (terv 5.5)


def test_a_series_block_needs_the_previous_block(
    env: SimpleNamespace, forecast_text: dict[str, str]
) -> None:
    with pytest.raises(RuntimeError, match="J1"):
        env.run(block="J2")


def test_submission_is_refused_without_a_forecast_file(env: SimpleNamespace) -> None:
    with pytest.raises(RuntimeError, match="--dry-run"):
        env.run()
    assert env.calls.sampler == 0


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"tracked": False, "matches_head": False}, "nincs commitolva"),
        ({"matches_head": False}, "nincs commitolva"),
        ({"pushed": False}, "push"),
    ],
)
def test_submission_is_refused_unless_the_forecast_is_committed_and_pushed(
    env: SimpleNamespace,
    forecast_text: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
    change: dict[str, bool],
    message: str,
) -> None:
    _place_forecast(env, forecast_text["J1"])
    monkeypatch.setattr(env.module, "committed_state", lambda root, rel: {**GOOD_STATE, **change})
    with pytest.raises(RuntimeError, match=message):
        env.run()
    assert env.calls.sampler == 0


def test_submission_is_refused_when_the_forecast_is_stale_or_does_not_match(
    env: SimpleNamespace, forecast_text: dict[str, str]
) -> None:
    forecast = json.loads(forecast_text["J1"])
    old = dt.datetime.now(dt.UTC) - dt.timedelta(hours=7)
    stale = {**forecast, "created_utc": old.strftime("%Y-%m-%dT%H:%M:%SZ")}
    _place_forecast(env, json.dumps(stale))
    with pytest.raises(RuntimeError, match="régebbi"):
        env.run()
    other_block = {**forecast, "block": "J3"}
    _place_forecast(env, json.dumps(other_block))
    with pytest.raises(RuntimeError, match="blokk"):
        env.run()
    circuits = [dict(c) for c in forecast["circuits"]]
    circuits[4]["sha256"] = "0" * 64
    _place_forecast(env, json.dumps({**forecast, "circuits": circuits}))
    with pytest.raises(RuntimeError, match="áramkör"):
        env.run()
    _place_forecast(env, json.dumps({**forecast, "protocol_fingerprint": "0" * 64}))
    with pytest.raises(RuntimeError, match="protokoll"):
        env.run()
    assert env.calls.sampler == 0


# --- a teljes blokk a virtuális eszközön (K5) ---------------------------------------------------


def test_a_block_is_measured_saved_and_evaluated(
    env: SimpleNamespace, forecast_text: dict[str, str]
) -> None:
    """AC-12.6: gyakoriságok, lövésenkénti adat, két saját kalibráció, kivonatok, commit."""
    forecast_path = _place_forecast(env, forecast_text["J1"])
    assert env.run() == 0
    assert env.calls.sampler == 1 and env.calls.bridge == 0
    saved = json.loads((env.data_dir / "j1.json").read_text("utf-8"))
    assert saved["block"] == "J1" and saved["kind"] == "confirmatory"
    assert saved["schema_version"] == 1
    assert saved["protocol_fingerprint"] == protocol_fingerprint(jit.PROTOCOL_F12)
    assert saved["logical_to_physical"] == [1, 2]
    assert saved["sampler_options"]["twirling"] == {"enable_gates": False, "enable_measure": False}
    assert saved["forecast"]["commit"] == "a" * 40
    assert saved["forecast"]["path"] == "f12/forecast/j1.json"
    import hashlib

    assert saved["forecast"]["sha256"] == hashlib.sha256(forecast_path.read_bytes()).hexdigest()
    plan = jit.block_plan(1)
    assert [c["shots"] for c in saved["circuits"]] == [s.shots for s in plan]
    assert all(sum(c["counts"].values()) == c["shots"] for c in saved["circuits"])
    assert [c["sha256"] for c in saved["circuits"]] == [
        c["sha256"] for c in json.loads(forecast_text["J1"])["circuits"]
    ]
    assert saved["job"]["quantum_seconds"] == 30 and saved["job"]["usage_final"] is True
    assert saved["evaluation"]["self_check"]["passed"] is True
    assert set(saved["evaluation"]["delta_mha"]["MS-előtte"]) == {"0.735", "1.5", "2.0"}
    assert saved["bridge"] is None
    assert not (env.data_dir / "j1.partial.json").exists()
    with np.load(env.data_dir / "j1_shots.npz") as shots:
        assert sorted(shots.files) == [f"c{i:02d}" for i in range(17)]
        assert [shots[f"c{s.index:02d}"].shape[0] for s in plan] == [s.shots for s in plan]
    with pytest.raises(RuntimeError, match="felülírás"):
        env.run()  # a lefutott blokk nem írható felül
    assert env.calls.sampler == 1


def test_the_pilot_also_runs_the_bridge_measurement(
    env: SimpleNamespace, forecast_text: dict[str, str]
) -> None:
    _place_forecast(env, forecast_text["P0"], "P0")
    assert env.run(block="P0") == 0
    saved = json.loads((env.data_dir / "p0.json").read_text("utf-8"))
    assert saved["kind"] == "pilot" and env.calls.bridge == 1
    assert set(saved["bridge"]["hardware_mha"]) == {"raw", "trex"}
    assert [r["job_id"] for r in saved["bridge"]["runs"]] == ["bridge-0", "bridge-1"]
    assert set(saved["bridge"]["hardware_mha"]["raw"]) == {"0.735", "1.5", "2.0"}


def test_a_failed_self_check_stops_the_series_but_keeps_the_data(
    env: SimpleNamespace,
    forecast_text: dict[str, str],
    fake_backend: Any,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Elcserélt hozzárendelés: a mért adat megmarad, a futtató hibakóddal áll meg."""
    inner = BackendSamplerV2(backend=_device(fake_backend), options={"seed_simulator": 5})

    def swapped(pubs: list[Any]) -> Any:
        pubs = list(pubs)
        pubs[1], pubs[2] = (pubs[2][0], None, pubs[1][2]), (pubs[1][0], None, pubs[2][2])
        return inner.run(pubs)

    monkeypatch.setattr(env.module, "make_sampler", lambda backend: SimpleNamespace(run=swapped))
    _place_forecast(env, forecast_text["P0"], "P0")
    assert env.run(block="P0") == 3
    saved = json.loads((env.data_dir / "p0.json").read_text("utf-8"))
    assert saved["evaluation"]["self_check"]["passed"] is False
    assert saved["bridge"] is None and env.calls.bridge == 1  # előkészítve, de nem futott
    assert "önellenőrzés" in capsys.readouterr().err


# --- zárt hurok nagy lövésszámmal (AC-12.2) -----------------------------------------------------


@pytest.mark.slow
def test_closed_loop_on_a_virtual_device_with_known_readout_and_gate_noise(
    fake_backend: Any, forecast_text: dict[str, str], prepared: dict[str, Any]
) -> None:
    """Ismert kiolvasási mátrix: az MS-előtte eltérése statisztikailag nulla, a közölt mátrixé nem;
    a megnövelt kapuzajt a tükör-áramkör kimutatja (E5, E10)."""
    forecast = json.loads(forecast_text["J1"])
    isa = jit.transpile_ansatz(
        prepared["circuit"],
        fake_backend,
        seed_transpiler=prepared["seeds"].transpiler,
        layout=[1, 2],
    )
    points = [{**p, "theta_star": p["theta_star"]} for p in prepared["points"]]
    circuits = jit.build_block_circuits(jit.block_plan(1), isa, points, fake_backend)
    shots = 400_000

    def measure(device: Any) -> dict[str, Any]:
        sampler = BackendSamplerV2(backend=device, options={"seed_simulator": 21})
        result = sampler.run([(c, None, shots) for c in circuits]).result()
        return jit.evaluate_block(forecast, jit.counts_from_result(result))

    faithful = measure(_device(fake_backend))
    truth = np.kron(np.asarray(Q2_ERROR.probabilities).T, np.asarray(Q1_ERROR.probabilities).T)
    assert np.allclose(faithful["readout_matrices"]["before"], truth, atol=0.003)
    for bond in ("0.735", "1.5", "2.0"):
        assert abs(faithful["delta_mha"]["MS-előtte"][bond]) < 2.0  # ~5 standard hiba
        assert abs(faithful["delta_mha"]["MK"][bond]) > 10.0  # az elrontott „közölt” mátrix
    mirror = faithful["mirror"]
    standard_error = float(np.sqrt(0.03 * 0.97 / shots))
    assert abs(mirror["mitigated_return"] - mirror["model_return_pre_readout"]) < 6 * standard_error

    noisier = measure(_device(fake_backend, extra_cz_error=0.005))["mirror"]
    assert noisier["model_return_pre_readout"] - noisier["mitigated_return"] > 20 * standard_error


# --- az IBM Sampler helyi módban ---------------------------------------------------------------


@pytest.mark.filterwarnings("ignore:Options .* have no effect in local testing mode")
def test_the_runtime_sampler_accepts_the_block_with_the_planned_options(
    runner_module: ModuleType, fake_backend: Any, prepared: dict[str, Any]
) -> None:
    """Az IBM ``SamplerV2`` (helyi mód, hamis Heron) ISA-áramkörként elfogadja mind a 17 áramkört,
    a késleltetéseket és a tükör-áramkört is; a twirling és a DD ki van kapcsolva (terv 5.2)."""
    sampler = runner_module.make_sampler(fake_backend)
    assert sampler.options.twirling.enable_gates is False
    assert sampler.options.twirling.enable_measure is False
    assert sampler.options.dynamical_decoupling.enable is False
    isa = jit.transpile_ansatz(
        prepared["circuit"],
        fake_backend,
        seed_transpiler=prepared["seeds"].transpiler,
        layout=[1, 2],
    )
    plan = jit.block_plan(1)
    points = runner_module.stored_points(prepared)
    circuits = jit.build_block_circuits(plan, isa, points, fake_backend)
    result = sampler.run([(c, None, 256) for c in circuits]).result()
    counts = jit.counts_from_result(result)
    assert len(counts) == 17 and all(sum(c.values()) == 256 for c in counts)
    assert jit.calibration_self_check(counts[:4]) == [True, True, True, True]


def test_execution_spans_are_read_from_the_runtime_result_metadata(
    runner_module: ModuleType,
) -> None:
    """A szolgáltató ``ExecutionSpans`` objektumából a kezdet, a vég és az érintett PUB-ok."""
    from qiskit_ibm_runtime.execution_span import DoubleSliceSpan, ExecutionSpans

    def span(start: int, stop: int, pubs: list[int]) -> DoubleSliceSpan:
        day = dt.datetime(2026, 12, 15, 10, 0, tzinfo=dt.UTC)
        slices = {i: ((1, 8192), slice(0, 1), slice(0, 8192)) for i in pubs}
        return DoubleSliceSpan(
            day + dt.timedelta(seconds=start), day + dt.timedelta(seconds=stop), slices
        )

    spans = ExecutionSpans([span(0, 10, [0, 1, 2, 3]), span(10, 25, [4, 5, 6, 7, 8, 9])])
    result = SimpleNamespace(metadata={"execution": {"execution_spans": spans}})
    read = runner_module.execution_spans(result)
    assert read is not None and [s["pub_indices"] for s in read] == [
        [0, 1, 2, 3],
        [4, 5, 6, 7, 8, 9],
    ]
    assert read[0]["start"] == "2026-12-15T10:00:00+00:00" and read[0]["size"] == 4 * 8192
    assert jit.calibration_precedes_measurement(jit.block_plan(1), read) is True
    assert runner_module.execution_spans(SimpleNamespace(metadata={})) is None


# --- F8: a modell a job indulásakor érvényes (történeti) kalibrációval ---------------------------


class _HistoryBackend:
    """Backend, amely a történeti lekérdezésre egy megadott ``Target``-et ad vissza."""

    def __init__(self, backend: Any, target: Any) -> None:
        self._backend, self._target = backend, target
        self.asked: list[Any] = []

    def __getattr__(self, name: str) -> Any:
        return getattr(self._backend, name)

    def target_history(self, datetime: Any = None) -> Any:
        self.asked.append(datetime)
        return self._target


@pytest.fixture(scope="module")
def running_module(repo_root: Path, runner_module: ModuleType) -> ModuleType:
    path = repo_root / "scripts" / "heron_jit_running_model.py"
    spec = importlib.util.spec_from_file_location("heron_jit_running_model_under_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_running_time_model_reproduces_the_forecast_and_follows_the_gate_data(
    env: SimpleNamespace,
    forecast_text: dict[str, str],
    running_module: ModuleType,
    fake_backend: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Változatlan kalibrációval a futáskori modell az előrejelzésé; romló cz-hibával nő."""
    import copy

    _place_forecast(env, forecast_text["J1"])
    assert env.run() == 0
    saved = json.loads((env.data_dir / "j1.json").read_text("utf-8"))
    saved["job"]["timestamps"]["running"] = "2027-01-05T09:05:02Z"
    (env.data_dir / "j1.json").write_text(json.dumps(saved), encoding="utf-8")

    same = _HistoryBackend(fake_backend, fake_backend.target)
    env.calls.service = FakeService(same)
    monkeypatch.setattr(running_module, "connect_service", lambda: env.calls.service)
    assert running_module.main(["--data-dir", str(env.data_dir)]) == 0
    payload = json.loads((env.data_dir / "running_calibration.json").read_text("utf-8"))
    record = payload["blocks"][0]
    assert record["block"] == "J1" and same.asked[0].isoformat().startswith("2027-01-05T09:05:02")
    for bond, value in saved["evaluation"]["delta_mha"]["MS-együtt"].items():
        assert record["delta_mha"]["MS-együtt"][bond] == pytest.approx(value, abs=1e-6)

    worse_target = copy.deepcopy(fake_backend.target)
    for pair in ((1, 2), (2, 1)):
        if pair in worse_target["cz"]:
            properties = worse_target["cz"][pair]
            properties.error = float(properties.error) + 0.02
            worse_target.update_instruction_properties("cz", pair, properties)
    env.calls.service = FakeService(_HistoryBackend(fake_backend, worse_target))
    assert running_module.main(["--data-dir", str(env.data_dir)]) == 0
    worse = json.loads((env.data_dir / "running_calibration.json").read_text("utf-8"))["blocks"][0]
    # rosszabb közölt kapu → nagyobb modellhiba → kisebb gép − modell eltérés
    before, after = record["models_mha"]["MS-együtt"], worse["models_mha"]["MS-együtt"]
    assert after["0.735"] > before["0.735"] + 1.0
    assert worse["delta_mha"]["MS-együtt"]["0.735"] < record["delta_mha"]["MS-együtt"]["0.735"] - 1
