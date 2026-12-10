"""Fázis 12 — a blokkfuttató védelmei és a zárt hurkú próba „virtuális eszközzel” (K4, K5).

A ``scripts/run_heron_jit_blocks.py`` hálózat és kvóta nélkül: az IBM-szolgáltatás hamis, a
Sampler egy Aer-szimulátor ismert kiolvasási hibával (AC-12.2, AC-12.4, AC-12.6).

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import datetime as dt
import hashlib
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
METRICS = {
    "usage": {"quantum_seconds": 30, "status": "complete"},
    "timestamps": {"created": "c", "running": "r", "finished": "f"},
}


def _place_manifest(data_dir: Path, repo_root: Path) -> Path:
    """A befagyasztott áramkörök jegyzéke a teszt adatkönyvtárába (a valódi, a pilotból)."""
    source = repo_root / "docs" / "figures" / "data" / "f12" / "circuits" / "MANIFEST.json"
    if not source.is_file():
        pytest.skip("a mérési adat nincs a szállított image-ben")
    target = data_dir / "circuits" / "MANIFEST.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(source.read_bytes())
    return target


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
        self.jobs: dict[str, Any] = {}

    def usage(self) -> dict[str, Any]:
        return {"usage_consumed_seconds": self.consumed, "usage_limit_seconds": 600.0}

    def backend(self, name: str) -> Any:
        return self._backend

    def job(self, job_id: str) -> Any:
        if job_id in self.jobs:
            return self.jobs[job_id]
        return SimpleNamespace(metrics=lambda: dict(METRICS))


@pytest.fixture
def env(
    runner_module: ModuleType,
    fake_backend: Any,
    prepared: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    repo_root: Path,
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
    _place_manifest(data_dir, repo_root)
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
    repo_root: Path,
) -> dict[str, str]:
    """Egy-egy szárazfutás előrejelzés-fájlja (J1 és P0) — a tesztek ezt másolják be."""
    patch = pytest.MonkeyPatch()
    patch.setattr(runner_module, "connect_service", lambda: FakeService(fake_backend))
    patch.setattr(runner_module.prep, "prepare", lambda bonds, seed: prepared)
    texts: dict[str, str] = {}
    try:
        for block in ("J1", "P0"):
            root = tmp_path_factory.mktemp(f"dry_{block.lower()}")
            _place_manifest(root, repo_root)
            argv = ["--block", block, "--data-dir", str(root), "--repo-root", str(root)]
            assert runner_module.main([*argv, "--dry-run"]) == 0
            texts[block] = (root / "forecast" / f"{block.lower()}.json").read_text("utf-8")
    finally:
        patch.undo()
    return texts


def _assert_matches_schema(repo_root: Path, document: dict[str, Any], name: str) -> None:
    """A futtató kimenete megfelel a közzétett sémának (``block`` vagy ``forecast``)."""
    import jsonschema  # type: ignore[import-untyped]

    folder = repo_root / "docs" / "figures" / "data" / "f12" / "schema"
    if not folder.is_dir():
        pytest.skip("a mérési adat nincs a szállított image-ben")
    schema = json.loads((folder / f"{name}.schema.json").read_text("utf-8"))
    jsonschema.validate(document, schema)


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
    assert files == (
        {f"{d}.qasm3" for d in digests} | {f"{d}.qpy" for d in digests} | {"MANIFEST.json"}
    )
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


def test_the_next_block_is_refused_after_a_failed_self_check(env: SimpleNamespace) -> None:
    """Terv 5.2: bukott önellenőrzés után a sorozat áll, amíg az ok ki nem derül."""
    failed = {"block": "J1", "evaluation": {"self_check": {"passed": False}}}
    (env.data_dir / "j1.json").write_text(json.dumps(failed), encoding="utf-8")
    with pytest.raises(RuntimeError, match=r"önellenőrzés.*megáll"):
        env.run(block="J2")
    (env.data_dir / "j1.json").write_text(json.dumps({"block": "J1"}), encoding="utf-8")
    with pytest.raises(RuntimeError, match="önellenőrzés"):
        env.run(block="J2")  # ami nem igazolja az önellenőrzést, az sem elég
    assert env.calls.sampler == 0


# --- a befagyasztott áramkörök jegyzéke (terv 5.6) ----------------------------------------------


def test_a_series_block_is_refused_when_a_circuit_differs_from_the_frozen_manifest(
    env: SimpleNamespace, forecast_text: dict[str, str]
) -> None:
    """A sorozat minden blokkja ugyanazokat az áramköröket futtatja, mint a pilot."""
    manifest_path = env.data_dir / "circuits" / "MANIFEST.json"
    original = manifest_path.read_bytes()
    manifest = json.loads(original)
    assert len(manifest["slots"]) == 17 and len(set(manifest["slots"].values())) == 13
    manifest["slots"]["h2|1.5|X|-"] = "0" * 64
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(RuntimeError, match=r"h2\|1\.5\|X"):
        env.run("--dry-run")
    assert not (env.data_dir / "forecast").exists()  # előrejelzés sem készül
    _place_forecast(env, forecast_text["J1"])
    with pytest.raises(RuntimeError, match="jegyzék"):
        env.run()
    assert env.calls.sampler == 0
    (env.data_dir / "forecast" / "j1.json").unlink()
    (env.data_dir / "forecast").rmdir()
    assert env.run("--dry-run", block="P0") == 0  # a pilot a jegyzék forrása, nem tárgya

    manifest_path.unlink()
    with pytest.raises(RuntimeError, match="jegyzék"):
        env.run("--dry-run")
    manifest_path.write_bytes(original)
    assert env.run("--dry-run") == 0
    assert env.run("--dry-run", block="J2") == 0  # a váltakozó geometria-sorrend nem számít


def test_dry_run_says_which_earlier_blocks_are_missing_for_the_naive_forecast(
    env: SimpleNamespace, capsys: pytest.CaptureFixture[str]
) -> None:
    assert env.run("--dry-run", block="J3") == 0
    out = capsys.readouterr().out
    assert "naiv" in out and "J1, J2" in out
    forecast = json.loads((env.data_dir / "forecast" / "j3.json").read_text("utf-8"))
    assert forecast["naive_mha"] is None


def test_a_forecast_written_before_an_earlier_block_finished_cannot_be_submitted(
    env: SimpleNamespace, capsys: pytest.CaptureFixture[str]
) -> None:
    """A naiv jóslat az összes korábbi blokkból készül — a hiányosan írt előrejelzés nem elég."""
    assert env.run("--dry-run", block="J2") == 0  # a J1 még nem futott le
    assert "J1" in capsys.readouterr().out
    forecast_file = env.data_dir / "forecast" / "j2.json"
    assert json.loads(forecast_file.read_text("utf-8"))["naive_mha"] is None
    hardware = {bond: {"raw_mha": 1 + i} for i, bond in enumerate(("0.735", "1.5", "2.0"))}
    earlier = {"block": "J1", "evaluation": {"self_check": {"passed": True}, "hardware": hardware}}
    (env.data_dir / "j1.json").write_text(json.dumps(earlier), encoding="utf-8")
    with pytest.raises(RuntimeError, match="naiv"):
        env.run(block="J2")
    assert env.calls.sampler == 0
    assert env.run("--dry-run", block="J2") == 0  # friss előrejelzés, már a J1 ismeretében
    naive = json.loads(forecast_file.read_text("utf-8"))["naive_mha"]
    assert naive["N-előző"] == {"0.735": 1.0, "1.5": 2.0, "2.0": 3.0}
    assert env.run(block="J2") == 0 and env.calls.sampler == 1
    saved = json.loads((env.data_dir / "j2.json").read_text("utf-8"))
    first = next(c for c in saved["circuits"] if c["role"] == "h2")
    assert first["bond"] == 2.0  # páros blokk: csökkenő geometria-sorrend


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
    assert saved["previous_attempts"] == [] and "recovered" not in saved
    assert saved["shots_file"] == "j1_shots.npz"


def test_the_block_file_records_what_actually_ran(
    env: SimpleNamespace, forecast_text: dict[str, str], fake_backend: Any, repo_root: Path
) -> None:
    """A beállítások és a szoftver a blokkfájlban — utólag nem pótolható adatok."""
    _place_forecast(env, forecast_text["J1"])
    assert env.run() == 0
    saved = json.loads((env.data_dir / "j1.json").read_text("utf-8"))
    settings = saved["execution_settings"]
    assert settings["backend"] == {
        "default_rep_delay": fake_backend.default_rep_delay,
        "rep_delay_range": list(fake_backend.rep_delay_range),
        "dt": fake_backend.dt,
    }
    assert settings["sampler_options"]["seed_simulator"] == 5  # a valódi objektum, nem konstans
    software = saved["software"]
    assert set(software) == {
        "python",
        "qiskit",
        "qiskit_ibm_runtime",
        "qiskit_aer",
        "numpy",
        "scipy",
        "vqebd",
        "code_commit",
    }
    import qiskit

    assert software["qiskit"] == qiskit.__version__ and software["numpy"] == np.__version__
    assert software["code_commit"] == "a" * 40
    assert software["python"].count(".") == 2
    dt.datetime.strptime(saved["submitted_utc"], "%Y-%m-%dT%H:%M:%SZ")
    assert saved["calibration_before"]["instructions"]
    _assert_matches_schema(repo_root, saved, "block")
    forecast = json.loads(forecast_text["J1"])
    assert set(forecast["software"]) == set(software) and forecast["calibration"]["instructions"]
    _assert_matches_schema(repo_root, forecast, "forecast")


def test_the_settings_dump_shows_what_was_set_and_what_was_left_to_the_provider(
    runner_module: ModuleType, fake_backend: Any
) -> None:
    dump = runner_module.execution_settings(runner_module.make_sampler(fake_backend), fake_backend)
    options = dump["sampler_options"]
    assert options["twirling"]["enable_gates"] is False
    assert options["twirling"]["enable_measure"] is False
    assert options["dynamical_decoupling"]["enable"] is False
    assert options["execution"] == {
        "init_qubits": "Unset",
        "rep_delay": "Unset",
        "meas_type": "Unset",
    }  # a szolgáltató alapértéke érvényes — ezért kell a backend default_rep_delay értéke is
    json.dumps(dump)
    bare = runner_module.execution_settings(SimpleNamespace(), SimpleNamespace())
    assert bare == {
        "sampler_options": None,
        "backend": {"default_rep_delay": None, "rep_delay_range": None, "dt": None},
    }


def test_the_noise_model_can_be_rebuilt_from_the_stored_snapshot_alone(
    runner_module: ModuleType, fake_backend: Any, prepared: dict[str, Any]
) -> None:
    """A pillanatkép a pár minden utasításának hibáját és idejét tartalmazza: ebből — a
    szolgáltató megkérdezése nélkül — ugyanaz a zajmodell építhető fel (terv 5.6)."""
    from qiskit import QuantumCircuit
    from qiskit.circuit import Delay, Measure, Parameter, Reset
    from qiskit.circuit.library import CZGate, IGate, RZGate, SXGate, XGate
    from qiskit.providers import QubitProperties
    from qiskit.transpiler import InstructionProperties, Target

    snapshot = json.loads(json.dumps(jit.readout_snapshot(fake_backend, [1, 2], refresh=False)))
    assert {(i["name"], tuple(i["qubits"])) for i in snapshot["instructions"]} >= {
        ("cz", (1, 2)),
        ("cz", (2, 1)),
        ("sx", (1,)),
        ("x", (2,)),
        ("rz", (1,)),
        ("measure", (2,)),
    }
    assert all(set(i["qubits"]) <= {1, 2} for i in snapshot["instructions"])
    gates = {
        "cz": CZGate(),
        "id": IGate(),
        "rz": RZGate(Parameter("t")),
        "sx": SXGate(),
        "x": XGate(),
        "measure": Measure(),
        "reset": Reset(),
        "delay": Delay(Parameter("d")),
    }
    qubits = [QubitProperties(t1=1.0, t2=1.0)] + [
        QubitProperties(t1=snapshot["qubits"][q]["t1_s"], t2=snapshot["qubits"][q]["t2_s"])
        for q in ("1", "2")
    ]
    target = Target(num_qubits=3, dt=snapshot["dt_s"], qubit_properties=qubits)
    grouped: dict[str, dict[tuple[int, ...], Any]] = {}
    for entry in snapshot["instructions"]:
        bare = entry["error"] is None and entry["duration_s"] is None
        grouped.setdefault(entry["name"], {})[tuple(entry["qubits"])] = (
            None
            if bare
            else InstructionProperties(error=entry["error"], duration=entry["duration_s"])
        )
    for name, properties in grouped.items():
        target.add_instruction(gates[name], properties, name=name)
    rebuilt = SimpleNamespace(
        version=2, target=target, dt=target.dt, operation_names=list(target.operation_names)
    )
    rebuilt.name = "pillanatképből"

    isa = jit.transpile_ansatz(
        prepared["circuit"],
        fake_backend,
        seed_transpiler=prepared["seeds"].transpiler,
        layout=[1, 2],
    )
    circuits = jit.build_block_circuits(
        jit.block_plan(1), isa, runner_module.stored_points(prepared), fake_backend
    )
    small = []
    for circuit in circuits:  # ugyanaz az áramkör egy háromqubites regiszteren
        copy = QuantumCircuit(3, circuit.num_clbits)
        for item in circuit.data:
            copy.append(
                item.operation,
                [circuit.find_bit(q).index for q in item.qubits],
                [circuit.find_bit(c).index for c in item.clbits],
            )
        small.append(copy)
    expected = jit.exact_distributions(circuits, jit.build_exact_simulator(fake_backend), [1, 2])
    again = jit.exact_distributions(small, jit.build_exact_simulator(rebuilt), [1, 2])
    for one, other in zip(expected, again, strict=True):
        assert np.allclose(one, other, atol=1e-12)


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


# --- lefutott job helyreállítása újramérés helyett (terv 6.) -------------------------------------


def _lossy_sampler(
    env: SimpleNamespace,
    fake_backend: Any,
    monkeypatch: pytest.MonkeyPatch,
    *,
    job_id: str = "lost-1",
    outcome: Any = None,
    status: str = "DONE",
    fewer_shots: int = 0,
    delivered: bool = False,
) -> SimpleNamespace:
    """Sampler, amelynek a jobja a „szolgáltatónál” lefut, de az eredménye nem ér vissza.

    A lefutott job a hamis szolgáltatásból azonosító alapján lekérhető (``service.job``).
    ``delivered``: az eredmény mégis megérkezik (a ``fewer_shots`` hibás lövésszámához).
    """
    inner = BackendSamplerV2(backend=_device(fake_backend), options={"seed_simulator": 5})
    held = SimpleNamespace(result_calls=0, error=outcome or ConnectionError("megszakadt"))

    def fetch() -> Any:
        held.result_calls += 1
        return held.job.result()

    def lost() -> Any:
        if delivered:
            return held.job.result()
        if isinstance(held.error, BaseException):
            raise held.error
        return None

    def run(pubs: list[Any]) -> Any:
        env.calls.sampler += 1
        pubs = [(c, p, s - fewer_shots if i == 5 else s) for i, (c, p, s) in enumerate(pubs)]
        held.job = inner.run(pubs)
        env.calls.service.jobs[job_id] = SimpleNamespace(
            status=lambda: status, result=fetch, metrics=lambda: dict(METRICS)
        )
        return SimpleNamespace(job_id=lambda: job_id, result=lost)

    monkeypatch.setattr(env.module, "make_sampler", lambda backend: SimpleNamespace(run=run))
    return held


def _no_submission(env: SimpleNamespace, monkeypatch: pytest.MonkeyPatch) -> None:
    """Innentől bármilyen beküldési kísérlet a teszt bukása."""

    def forbidden(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("a helyreállítás nem küldhet be jobot")

    monkeypatch.setattr(env.module, "make_sampler", forbidden)
    monkeypatch.setattr(env.module, "make_bridge", forbidden)
    monkeypatch.delenv("VQEBD_ALLOW_HARDWARE", raising=False)


def test_a_lost_result_leaves_a_partial_that_binds_the_job_to_its_forecast(
    env: SimpleNamespace,
    forecast_text: dict[str, str],
    fake_backend: Any,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    forecast_path = _place_forecast(env, forecast_text["J1"])
    _lossy_sampler(env, fake_backend, monkeypatch)
    assert env.run() == env.module.EXIT_NO_RESULT == 5
    assert not (env.data_dir / "j1.json").exists()
    partial = json.loads((env.data_dir / "j1.partial.json").read_text("utf-8"))
    assert partial["job_id"] == "lost-1" and partial["block"] == "J1" and partial["partial"]
    assert partial["forecast"]["sha256"] == hashlib.sha256(forecast_path.read_bytes()).hexdigest()
    assert partial["forecast"]["commit"] == "a" * 40
    assert partial["forecast"]["commit_time_utc"] == GOOD_STATE["commit_time_utc"]
    assert partial["circuit_digests"] == [
        c["sha256"] for c in json.loads(forecast_text["J1"])["circuits"]
    ]
    dt.datetime.strptime(partial["submitted_utc"], "%Y-%m-%dT%H:%M:%SZ")
    err = capsys.readouterr().err
    assert "--recover" in err and "lost-1" in err
    with pytest.raises(RuntimeError, match="--recover"):
        env.run()  # újramérés helyett helyreállítás
    assert env.calls.sampler == 1


def test_a_missing_result_is_treated_like_a_lost_one(
    env: SimpleNamespace,
    forecast_text: dict[str, str],
    fake_backend: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A szolgáltató könyvtára üres eredménynél ``None``-t ad vissza — ez sem veszhet el."""
    _place_forecast(env, forecast_text["J1"])
    held = _lossy_sampler(env, fake_backend, monkeypatch)
    held.error = "none"
    assert env.run() == 5
    assert json.loads((env.data_dir / "j1.partial.json").read_text("utf-8"))["job_id"] == "lost-1"


def test_recover_fetches_the_finished_job_and_never_submits(
    env: SimpleNamespace,
    forecast_text: dict[str, str],
    fake_backend: Any,
    monkeypatch: pytest.MonkeyPatch,
    repo_root: Path,
) -> None:
    """A lefutott job eredménye azonosító alapján lekérve — ugyanaz a mentés és kiértékelés."""
    _place_forecast(env, forecast_text["J1"])
    held = _lossy_sampler(env, fake_backend, monkeypatch)
    assert env.run() == 5
    partial = json.loads((env.data_dir / "j1.partial.json").read_text("utf-8"))
    _no_submission(env, monkeypatch)
    env.calls.service.consumed = 590.0  # a kvótakapu a helyreállítást nem érinti: nincs beküldés
    stale = json.loads(forecast_text["J1"])  # a 6 órás korlát sem: a kötés a kivonat
    assert env.run("--recover") == 0
    assert env.calls.sampler == 1 and held.result_calls == 1
    saved = json.loads((env.data_dir / "j1.json").read_text("utf-8"))
    assert saved["recovered"] is True and saved["job"]["job_id"] == "lost-1"
    dt.datetime.strptime(saved["recovery_utc"], "%Y-%m-%dT%H:%M:%SZ")
    assert saved["forecast"] == partial["forecast"]
    assert saved["job"]["quantum_seconds"] == 30 and saved["job"]["wall_time_s"] is None
    counts = jit.counts_from_result(held.job.result())
    assert [c["counts"] for c in saved["circuits"]] == counts
    assert saved["evaluation"] == json.loads(json.dumps(jit.evaluate_block(stale, counts)))
    assert saved["evaluation"]["self_check"]["passed"] is True
    assert saved["shots_file"] == "j1_shots.npz" and (env.data_dir / "j1_shots.npz").is_file()
    assert saved["bridge"] is None and saved["previous_attempts"] == []
    assert saved["execution_settings"] == partial["execution_settings"]
    assert saved["quota_before"] == partial["quota_before"]
    assert saved["software"] == partial["software"]  # ami beküldte; a kiértékelőé külön mező
    assert set(saved["recovery_software"]) == set(saved["software"])
    assert saved["timestamp"] == saved["submitted_utc"] == partial["submitted_utc"]
    assert saved["calibration_after"] is None and saved["quota_after"] is None
    assert saved["calibration_before"] == partial["calibration_before"]
    _assert_matches_schema(repo_root, saved, "block")
    assert not (env.data_dir / "j1.partial.json").exists()
    with pytest.raises(RuntimeError, match="már"):
        env.run("--recover")  # a kész blokk nem írható felül


@pytest.mark.parametrize("status", ["RUNNING", "QUEUED", "ERROR", "CANCELLED"])
def test_recover_refuses_a_job_the_provider_does_not_report_as_done(
    env: SimpleNamespace,
    forecast_text: dict[str, str],
    fake_backend: Any,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    status: str,
) -> None:
    _place_forecast(env, forecast_text["J1"])
    held = _lossy_sampler(env, fake_backend, monkeypatch, status=status)
    assert env.run() == 5
    before = (env.data_dir / "j1.partial.json").read_bytes()
    _no_submission(env, monkeypatch)
    assert env.run("--recover") == 5
    assert held.result_calls == 0  # az eredményt csak kész jobtól kérjük el
    assert (env.data_dir / "j1.partial.json").read_bytes() == before
    assert not (env.data_dir / "j1.json").exists()
    assert status in capsys.readouterr().err


def test_recover_refuses_an_empty_result(
    env: SimpleNamespace,
    forecast_text: dict[str, str],
    fake_backend: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _place_forecast(env, forecast_text["J1"])
    _lossy_sampler(env, fake_backend, monkeypatch)
    assert env.run() == 5
    env.calls.service.jobs["lost-1"].result = lambda: None
    before = (env.data_dir / "j1.partial.json").read_bytes()
    assert env.run("--recover") == 5
    assert (env.data_dir / "j1.partial.json").read_bytes() == before
    assert not (env.data_dir / "j1.json").exists()


def test_recover_needs_the_forecast_that_was_bound_to_the_job(
    env: SimpleNamespace,
    forecast_text: dict[str, str],
    fake_backend: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    forecast_path = _place_forecast(env, forecast_text["J1"])
    held = _lossy_sampler(env, fake_backend, monkeypatch)
    assert env.run() == 5
    forecast_path.write_text(forecast_text["J1"] + " ", encoding="utf-8")
    with pytest.raises(RuntimeError, match="előrejelzés"):
        env.run("--recover")
    forecast_path.write_text(forecast_text["J1"], encoding="utf-8")

    partial_path = env.data_dir / "j1.partial.json"
    partial = json.loads(partial_path.read_text("utf-8"))
    unbound = {k: v for k, v in partial.items() if k != "forecast"}
    partial_path.write_text(json.dumps(unbound), encoding="utf-8")
    with pytest.raises(RuntimeError, match="kötés"):
        env.run("--recover")  # régi részleges mentés: nem igazolható, melyik előrejelzésé
    other = {**partial, "block": "J2"}
    partial_path.write_text(json.dumps(other), encoding="utf-8")
    with pytest.raises(RuntimeError, match="J2"):
        env.run("--recover")
    partial_path.unlink()
    with pytest.raises(RuntimeError, match="részleges"):
        env.run("--recover")
    assert held.result_calls == 0 and not (env.data_dir / "j1.json").exists()
    with pytest.raises(SystemExit):
        env.run("--recover", "--dry-run")


def test_an_evaluation_error_keeps_the_data_and_recover_finalizes_it(
    env: SimpleNamespace,
    forecast_text: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Ha a kiértékelés a job után hibára fut, a mért adat megmarad, és később véglegesíthető."""
    _place_forecast(env, forecast_text["J1"])

    def singular(forecast: Any, counts: Any) -> Any:
        raise np.linalg.LinAlgError("Singular matrix")

    with monkeypatch.context() as patch:
        patch.setattr(env.module.jit, "evaluate_block", singular)
        assert env.run() == env.module.EXIT_EVALUATION == 4
    assert not (env.data_dir / "j1.json").exists()
    partial = json.loads((env.data_dir / "j1.partial.json").read_text("utf-8"))
    plan = jit.block_plan(1)
    assert [sum(c["counts"].values()) for c in partial["circuits"]] == [s.shots for s in plan]
    assert partial["forecast"]["sha256"] and len(partial["circuit_digests"]) == 17
    assert (env.data_dir / "j1_shots.npz").is_file()
    err = capsys.readouterr().err
    assert "Singular matrix" in err and "--recover" in err
    with pytest.raises(RuntimeError, match="J1"):
        env.run(block="J2")  # a sorozat nem léphet tovább

    _no_submission(env, monkeypatch)

    def never(*args: Any) -> Any:
        raise AssertionError("a gyakoriságok megvannak — az eredményt nem kell újra lekérni")

    env.calls.service.jobs[partial["job_id"]] = SimpleNamespace(
        status=never, result=never, metrics=lambda: dict(METRICS)
    )
    assert env.run("--recover") == 0  # a gyakoriságok a részleges mentésből, lekérés nélkül
    saved = json.loads((env.data_dir / "j1.json").read_text("utf-8"))
    assert saved["recovered"] is True
    assert [c["counts"] for c in saved["circuits"]] == [c["counts"] for c in partial["circuits"]]
    assert saved["evaluation"] == json.loads(
        json.dumps(
            jit.evaluate_block(
                json.loads(forecast_text["J1"]), [c["counts"] for c in partial["circuits"]]
            )
        )
    )
    assert saved["shots_file"] == "j1_shots.npz"
    assert saved["job"]["job_id"] == partial["job_id"] and saved["job"]["quantum_seconds"] == 30
    assert not (env.data_dir / "j1.partial.json").exists()
    assert env.calls.sampler == 1


def test_recover_from_counts_does_not_name_a_shots_file_that_does_not_exist(
    env: SimpleNamespace,
    forecast_text: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
    repo_root: Path,
) -> None:
    _place_forecast(env, forecast_text["J1"])

    def broken(forecast: Any, counts: Any) -> Any:
        raise ValueError("üres táblázat")

    with monkeypatch.context() as patch:
        patch.setattr(env.module.jit, "evaluate_block", broken)
        assert env.run() == 4
    (env.data_dir / "j1_shots.npz").unlink()
    assert env.run("--recover") == 0
    saved = json.loads((env.data_dir / "j1.json").read_text("utf-8"))
    assert saved["shots_file"] is None
    assert saved["job"]["wall_time_s"] > 0  # a mérés ideje a részleges mentésből
    _assert_matches_schema(repo_root, saved, "block")


def test_counts_that_do_not_add_up_to_the_planned_shots_are_kept_but_not_accepted(
    env: SimpleNamespace,
    forecast_text: dict[str, str],
    fake_backend: Any,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _place_forecast(env, forecast_text["J1"])
    _lossy_sampler(
        env, fake_backend, monkeypatch, job_id="short-1", fewer_shots=100, delivered=True
    )
    assert env.run() == 4
    assert not (env.data_dir / "j1.json").exists()
    partial = json.loads((env.data_dir / "j1.partial.json").read_text("utf-8"))
    assert sum(partial["circuits"][5]["counts"].values()) == 8192 - 100
    err = capsys.readouterr().err
    assert "8092" in err and "8192" in err
    assert env.run("--recover") == 4  # ugyanaz az adat: ettől nem lesz elfogadható
    assert not (env.data_dir / "j1.json").exists()
    assert (env.data_dir / "j1.partial.json").is_file()


def test_earlier_attempts_of_a_block_are_recorded_in_its_file(
    env: SimpleNamespace, forecast_text: dict[str, str]
) -> None:
    """Megőrzött megszakadt kísérlet és bukott önellenőrzésű blokk: a jobjuk nyoma megmarad."""
    lost = {"block": "J1", "kind": "confirmatory", "partial": True, "job_id": "old-1"}
    (env.data_dir / "j1_megszakadt_1.partial.json").write_text(json.dumps(lost), "utf-8")
    failed = {
        "block": "J1",
        "job": {"job_id": "old-2"},
        "evaluation": {"self_check": {"passed": False}},
    }
    (env.data_dir / "j1_onellenorzes_1.json").write_text(json.dumps(failed), "utf-8")
    (env.data_dir / "j2_megszakadt_1.partial.json").write_text(
        json.dumps({**lost, "block": "J2", "job_id": "other"}), "utf-8"
    )
    (env.data_dir / "j1_onellenorzes_regi.json").write_text(json.dumps(failed), "utf-8")
    _place_forecast(env, forecast_text["J1"])
    assert env.run() == 0  # a megőrzött fájlok nem tiltják az ismétlést; a szabálytalan nevű nem az
    saved = json.loads((env.data_dir / "j1.json").read_text("utf-8"))
    assert saved["previous_attempts"] == [
        {"file": "j1_megszakadt_1.partial.json", "job_id": "old-1"},
        {"file": "j1_onellenorzes_1.json", "job_id": "old-2"},
    ]


def test_a_rerun_does_not_overwrite_the_per_shot_data_of_an_earlier_attempt(
    env: SimpleNamespace, forecast_text: dict[str, str]
) -> None:
    """A bukott önellenőrzésű blokk fájlját átnevezve a lövésenkénti adatát is meg kell őrizni."""
    _place_forecast(env, forecast_text["J1"])
    (env.data_dir / "j1_shots.npz").write_bytes(b"korabbi kiserlet")
    with pytest.raises(RuntimeError, match="lövésenkénti"):
        env.run()
    assert env.calls.sampler == 0
    assert (env.data_dir / "j1_shots.npz").read_bytes() == b"korabbi kiserlet"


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
