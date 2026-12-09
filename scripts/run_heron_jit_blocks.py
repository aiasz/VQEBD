#!/usr/bin/env python3
"""Fázis 12 — egy blokk futtatása: saját kiolvasási kalibráció és H₂-mérés **egyetlen jobban**.

Egy blokk = egy Sampler-job 17 áramkörrel (kalibráció a mérés előtt, H₂-mérés, tükör-áramkör,
koherencia-próba, kalibráció a mérés után), fix fizikai qubitpárral. A tervet és a szabályokat
a ``docs/plan/phase_12.md`` rögzíti (5.2, 8.2, 9. fejezet). A pilot (P0) a blokk után a
Fázis 11 két Estimator-jobját is lefuttatja (híd-mérés, 5.5).

Menet blokkonként:

1. ``--dry-run`` (0 QPU-s): a beküldés előtti közölt kalibrációból kiszámítja minden áramkör
   kiolvasás előtti kimeneti eloszlását és a job előtt ismert modelleket (MK, MKa), és megírja
   az **előrejelzés-fájlt** (``forecast/<blokk>.json``);
2. az előrejelzés-fájl commitja és feltöltése (push);
3. valódi futtatás: a futtató a commitolt fájlt **olvassa** (nem számol újra), ellenőrzi, hogy
   commitolva van, nem módosult, friss, és ugyanazokat az áramköröket írja le — csak ezután küld
   be. Az MS-előtte így a commitolt eloszlás és a jobban mért kalibráció rögzített függvénye.

Védőkorlátok (a Fázis 11 futtatójából örökölve, TR-F11 14.3 és 22.):

- beküldés csak ``VQEBD_ALLOW_HARDWARE=true`` mellett;
- **az élő ``usage()`` alapján a blokk után sem lehet a használat a keret 80%-a fölött**;
- sorozatblokk (J1…J24) csak befagyasztott protokollal (``FROZEN``) és az előző blokk mentett
  kimenete után fut; a pilot a befagyasztás **előtt**;
- lefutott blokk kimenete nem írható felül; megszakadt kísérlet részleges mentése megőrzendő;
- a mért adat (gyakoriságok és lövésenkénti bitek) a job után **azonnal** mentésre kerül;
- önellenőrzés: a kalibráló áramkörök leggyakoribb bitstringje az előkészített állapot legyen —
  ha nem, a futtató a mentés után hibakóddal áll meg (kódhiba vagy elcserélt hozzárendelés).

A modul sehol nem ütemez automatikusan (ADR-0008): minden blokkot a szerző indít.

Használat::

    python scripts/run_heron_jit_blocks.py --block P0 --dry-run
    VQEBD_ALLOW_HARDWARE=true python scripts/run_heron_jit_blocks.py --block P0

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import run_hardware_pes as prep
from run_heron_blocks import (
    _optional,
    check_no_partial,
    check_not_measured,
    finalize_usage,
    partial_path,
    read_metrics,
    usage_is_final,
    usage_seconds,
    write_payload,
)
from vqebd import __version__
from vqebd import heron_jit as jit
from vqebd.git_state import committed_state
from vqebd.hardware import (
    QuotaExhaustedError,
    assert_block_within_budget,
    assert_hardware_allowed,
    connect_service,
    quota_summary,
)
from vqebd.heron_model import protocol_fingerprint

PROTOCOL = jit.PROTOCOL_F12
DATA_DIR = Path("docs/figures/data/f12")
BLOCK_RE = re.compile(r"^(P0|J([1-9]|1[0-9]|2[0-4]))$")
BLOCK_SCHEMA_VERSION = 1
SAMPLER_OPTIONS: dict[str, dict[str, bool]] = {
    "twirling": {"enable_gates": False, "enable_measure": False},
    "dynamical_decoupling": {"enable": False},
}
"""A Sampler beállításai (terv 5.2): twirling és dinamikus szétcsatolás kikapcsolva."""
EXIT_QUOTA = 2
EXIT_SELF_CHECK = 3


def block_number(block: str) -> int:
    """0 a pilot (P0), 1…24 a sorozat blokkjai (J1…J24)."""
    return 0 if block == "P0" else int(block[1:])


def forecast_path(data_dir: Path, block: str) -> Path:
    return data_dir / "forecast" / f"{block.lower()}.json"


def shots_path(out: Path) -> Path:
    """A lövésenkénti adat helye (``j3_shots.npz``)."""
    return out.with_name(f"{out.stem}_shots.npz")


def utc_now() -> str:
    return dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def check_frozen(data_dir: Path) -> None:
    """Megtagadja a sorozatblokkot, ha a Fázis 12 protokollja nincs befagyasztva vagy módosult."""
    frozen = data_dir / "FROZEN"
    if not frozen.is_file():
        raise RuntimeError(
            f"a protokoll nincs befagyasztva ({frozen} hiányzik) — beküldés megtagadva"
        )
    if frozen.read_text(encoding="utf-8").split()[0] != protocol_fingerprint(PROTOCOL):
        raise RuntimeError(
            "a protokoll módosult a befagyasztás óta (ujjlenyomat-eltérés) — új protokoll kell, "
            "beküldés megtagadva"
        )


def check_previous_block(data_dir: Path, number: int) -> None:
    """A J(n) csak a J(n−1) mentett kimenete után indulhat (elírt blokknév ellen)."""
    if number >= 2 and not (data_dir / f"j{number - 1}.json").is_file():
        raise RuntimeError(
            f"a J{number - 1} kimenete hiányzik — a J{number} még nem indítható (a blokkok "
            "sorban futnak)"
        )


def check_protocol_arguments(args: argparse.Namespace) -> None:
    """Valódi futtatás csak a protokoll értékeivel (kapcsolóval nem írható felül)."""
    expected = {"backend": PROTOCOL["backend"], "seed": PROTOCOL["seed"]}
    differs = {k: getattr(args, k) for k, v in expected.items() if getattr(args, k) != v}
    if differs:
        raise RuntimeError(
            f"a(z) {differs} eltér a protokolltól ({expected}) — beküldés megtagadva"
        )


def stored_points(prepared: dict[str, Any]) -> list[dict[str, Any]]:
    """A geometriák klasszikus adatai az előrejelzés-fájl számára (Pauli-címkék és együtthatók)."""
    return [
        {
            "bond_length": p["bond_length"],
            "theta_star": list(p["theta_star"]),
            "pauli_labels": p["observable"].paulis.to_labels(),
            "pauli_coeffs": [float(c.real) for c in p["observable"].coeffs],
            "energy_offset_ha": p["energy_offset_ha"],
            "full_ci_ha": p["full_ci_ha"],
        }
        for p in prepared["points"]
    ]


def previous_raw_errors(data_dir: Path, number: int) -> list[dict[str, float]]:
    """A korábbi sorozatblokkok nyers gépi hibája (mHa) időrendben — a naiv jóslatokhoz."""
    errors: list[dict[str, float]] = []
    for n in range(1, number):
        path = data_dir / f"j{n}.json"
        if not path.is_file():
            continue
        hardware = json.loads(path.read_text(encoding="utf-8"))["evaluation"]["hardware"]
        errors.append({bond: float(values["raw_mha"]) for bond, values in hardware.items()})
    return errors


def write_circuit_files(data_dir: Path, circuits: list[Any], digests: list[str]) -> None:
    """A futtatott ISA-áramkörök OpenQASM 3 szövege és QPY-másolata (terv 5.6), egyszer írva.

    A fájlnév az OpenQASM 3 szöveg SHA-256 kivonata — a blokkfájl ezzel hivatkozik az áramkörre.
    """
    from qiskit import qasm3, qpy

    folder = data_dir / "circuits"
    folder.mkdir(parents=True, exist_ok=True)
    for circuit, digest in zip(circuits, digests, strict=True):
        path = folder / f"{digest}.qasm3"
        if not path.exists():
            path.write_bytes(qasm3.dumps(circuit).encode("utf-8"))
        binary = folder / f"{digest}.qpy"
        if not binary.exists():
            with binary.open("wb") as handle:
                qpy.dump(circuit, handle)


def load_committed_forecast(
    repo_root: Path, path: Path, block: str
) -> tuple[dict[str, Any], dict[str, Any]]:
    """A commitolt előrejelzés-fájl és az igazolása; megtagadja a beküldést, ha bármi hiányzik.

    Feltételek (terv 8.2): a fájl létezik, a ``HEAD`` commitban szerepel és azóta nem módosult,
    a commit fel van töltve, a fájl ehhez a blokkhoz és ehhez a protokollhoz készült, és nem
    régebbi a protokoll ``forecast_max_age_hours`` értékénél.
    """
    if not path.is_file():
        raise RuntimeError(
            f"nincs előrejelzés-fájl ({path}) — előbb --dry-run, majd commit és push"
        )
    relative = path.resolve().relative_to(repo_root.resolve()).as_posix()
    state = committed_state(repo_root, relative)
    if not (state["tracked"] and state["matches_head"]):
        raise RuntimeError(
            f"a(z) {relative} nincs commitolva, vagy a commit óta módosult — beküldés megtagadva"
        )
    if not state["pushed"]:
        raise RuntimeError(f"a(z) {relative} commitja nincs feltöltve (push) — beküldés megtagadva")
    raw = path.read_bytes()
    forecast: dict[str, Any] = json.loads(raw)
    if forecast.get("block") != block:
        raise RuntimeError(
            f"az előrejelzés-fájl másik blokkhoz készült ({forecast.get('block')} ≠ {block})"
        )
    if forecast.get("protocol_fingerprint") != protocol_fingerprint(PROTOCOL):
        raise RuntimeError("az előrejelzés-fájl másik protokollhoz készült — új --dry-run kell")
    created = dt.datetime.strptime(forecast["created_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=dt.UTC
    )
    age_hours = (dt.datetime.now(dt.UTC) - created).total_seconds() / 3600.0
    limit = float(PROTOCOL["forecast_max_age_hours"])
    if age_hours > limit:
        raise RuntimeError(
            f"az előrejelzés-fájl {age_hours:.1f} órás, régebbi a megengedett {limit:.0f} óránál "
            "— friss --dry-run, commit és push kell"
        )
    info = {
        "path": relative,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "created_utc": forecast["created_utc"],
        "age_hours_at_submission": age_hours,
        "commit": state["head"],
        "commit_time_utc": state["commit_time_utc"],
        "pushed": bool(state["pushed"]),
    }
    return forecast, info


def check_forecast_circuits(forecast: dict[str, Any], digests: list[str]) -> None:
    """Az előrejelzés ugyanazokat az áramköröket írja-e le, amelyeket most beküldenénk."""
    recorded = [c["sha256"] for c in forecast["circuits"]]
    if recorded != digests:
        raise RuntimeError(
            "az előrejelzés-fájl áramkörei eltérnek a most felépítettektől (kivonat-eltérés) — "
            "friss --dry-run, commit és push kell"
        )


def make_sampler(backend: Any) -> Any:
    """Az IBM Sampler a terv 5.2 beállításaival: twirling és DD kikapcsolva, enyhítés nincs."""
    from qiskit_ibm_runtime import SamplerV2

    sampler = SamplerV2(mode=backend)
    sampler.options.twirling.enable_gates = SAMPLER_OPTIONS["twirling"]["enable_gates"]
    sampler.options.twirling.enable_measure = SAMPLER_OPTIONS["twirling"]["enable_measure"]
    sampler.options.dynamical_decoupling.enable = SAMPLER_OPTIONS["dynamical_decoupling"]["enable"]
    return sampler


def make_bridge(prepared: dict[str, Any], layout: list[int], args: argparse.Namespace) -> Any:
    """A pilot híd-mérésének két Estimator-kiértékelője (nyers, majd TREX) — a Fázis 11 útja."""
    from vqebd.backends.estimators import IBMQpuEnergyEvaluator
    from vqebd.heron_model import PROTOCOL as PROTOCOL_F11

    return {
        level: IBMQpuEnergyEvaluator(
            prepared["circuit"],
            prepared["points"][0]["observable"],
            prepared["seeds"],
            backend_name=args.backend,
            shots=int(PROTOCOL_F11["shots"]),
            resilience_level=level,
            initial_layout=layout,
        )
        for level in (0, 1)
    }


def check_bridge(bridge: dict[int, Any], isa: Any, theta: list[float], layout: list[int]) -> None:
    """A híd-mérés ugyanazt az ISA-áramkört futtassa ugyanazon a páron, mint a Sampler-job."""
    expected = jit.circuit_digest(isa.assign_parameters(theta))
    for level, evaluator in bridge.items():
        if evaluator.physical_qubits != sorted(layout):
            raise RuntimeError(
                f"a híd-mérés {level}. szintje eltért a rögzített qubitpártól: "
                f"{evaluator.physical_qubits} ≠ {layout}"
            )
        if jit.circuit_digest(evaluator.isa_circuit.assign_parameters(theta)) != expected:
            raise RuntimeError(f"a híd-mérés {level}. szintjének ISA-áramköre eltér a blokkétól")


def run_bridge(bridge: dict[int, Any], prepared: dict[str, Any], service: Any) -> dict[str, Any]:
    """A híd-mérés: a Fázis 11 nyers és TREX Estimator-jobja ugyanarra a három geometriára."""
    runs: list[dict[str, Any]] = []
    hardware: dict[str, dict[str, float]] = {"raw": {}, "trex": {}}
    points = prepared["points"]
    try:
        for level, evaluator in bridge.items():
            started = time.perf_counter()
            results = evaluator.evaluate_observables(
                [p["observable"] for p in points], [p["theta_star"] for p in points]
            )
            job_id = evaluator.last_job_id
            metrics = read_metrics(service, job_id)
            label = "raw" if level == 0 else "trex"
            for p, r in zip(points, results, strict=True):
                error = (r["evs"] + p["energy_offset_ha"] - p["full_ci_ha"]) * 1e3
                hardware[label][str(p["bond_length"])] = float(error)
            runs.append(
                {
                    "resilience_level": level,
                    "job_id": job_id,
                    "wall_time_s": time.perf_counter() - started,
                    "quantum_seconds": usage_seconds(metrics),
                    "usage_final": usage_is_final(metrics),
                    "timestamps": metrics.get("timestamps") or {},
                    "points": [
                        {
                            "bond_length": p["bond_length"],
                            "energy_ha": r["evs"] + p["energy_offset_ha"],
                            "stds_ha": r["stds"],
                            "ensemble_standard_error_ha": r["ensemble_standard_error"],
                        }
                        for p, r in zip(points, results, strict=True)
                    ],
                }
            )
            print(f"  híd-mérés, szint {level}: job {job_id}, {runs[-1]['quantum_seconds']} QPU-s")
    except Exception as exc:  # a blokk mért adata fontosabb: a híd hibája nem veszélyeztetheti
        print(f"  FIGYELEM: a híd-mérés megszakadt: {exc!r}", file=sys.stderr)
        return {"runs": runs, "hardware_mha": hardware, "error": repr(exc)}
    return {"runs": runs, "hardware_mha": hardware}


def execution_spans(result: Any) -> list[dict[str, Any]] | None:
    """A job végrehajtási időszakaszai (ha a szolgáltató adja): kezdet, vég, érintett PUB-ok."""
    try:
        spans = result.metadata["execution"]["execution_spans"]
        return [
            {
                "start": span.start.isoformat(),
                "stop": span.stop.isoformat(),
                "size": int(span.size),
                "pub_indices": sorted(int(i) for i in span.pub_idxs),
            }
            for span in spans
        ]
    except Exception as exc:
        print(f"  FIGYELEM: a végrehajtási időszakaszok nem olvashatók: {exc!r}", file=sys.stderr)
        return None


def save_shots(path: Path, result: Any) -> None:
    """A lövésenkénti eredmény (a Sampler ``BitArray``-jének tömbje) tömörítve, atomi írással."""
    import numpy as np

    arrays = {f"c{index:02d}": np.asarray(pub.data.c.array) for index, pub in enumerate(result)}
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    with tmp.open("wb") as handle:
        np.savez_compressed(handle, **arrays)
    tmp.replace(path)


def _print_models(models: dict[str, dict[str, float]]) -> None:
    for label, values in models.items():
        print(f"  modell ({label}): " + ", ".join(f"{g}: {v:+.2f}" for g, v in values.items()))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fázis 12 — egy blokk (egy Sampler-job)")
    parser.add_argument("--block", required=True, help="P0 (pilot) vagy J1…J24 (sorozat)")
    parser.add_argument("--backend", default=PROTOCOL["backend"])
    parser.add_argument("--seed", type=int, default=PROTOCOL["seed"])
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument("--dry-run", action="store_true", help="beküldés nélkül")
    args = parser.parse_args(argv)

    if not BLOCK_RE.match(args.block):
        parser.error("a blokk P0 vagy J1…J24 lehet")
    number = block_number(args.block)
    kind = "pilot" if number == 0 else "confirmatory"
    plan = jit.block_plan(number)
    out = args.data_dir / f"{args.block.lower()}.json"
    forecast_file = forecast_path(args.data_dir, args.block)
    required = jit.estimated_qpu_seconds(plan, bridge=kind == "pilot")
    gate_required = jit.estimated_qpu_seconds(
        plan, bridge=kind == "pilot", safety=PROTOCOL["gate_safety_factor"]
    )
    bridge_note = " + híd-mérés (Estimator nyers + TREX)" if kind == "pilot" else ""
    print(
        f"Blokk {args.block} ({kind}): {len(plan)} áramkör, "
        f"{sum(s.shots for s in plan)} lövés egy Sampler-jobban{bridge_note}"
    )
    print(f"Becsült QPU-igény: {required:.1f} s (a kapu {gate_required:.1f} s-mal számol)")

    layout = [int(q) for q in PROTOCOL["physical_qubits"]]
    prepared = prep.prepare(tuple(float(b) for b in PROTOCOL["bonds"]), args.seed)
    points = stored_points(prepared)

    # kvótakapu az ÉLŐ használat alapján — beküldés nélkül is lefut
    service = connect_service()
    usage = quota_summary(service.usage())
    print(f"Kvóta: {json.dumps(usage, default=str)}")
    try:
        assert_block_within_budget(
            usage, gate_required, max_used_fraction=PROTOCOL["max_used_fraction"]
        )
    except QuotaExhaustedError as exc:
        print(f"MEGTAGADVA: {exc}", file=sys.stderr)
        return EXIT_QUOTA

    forecast: dict[str, Any] = {}
    forecast_info: dict[str, Any] = {}
    if not args.dry_run:
        assert_hardware_allowed()
        if kind != "pilot":
            check_frozen(args.data_dir)
            check_previous_block(args.data_dir, number)
        check_protocol_arguments(args)
        check_not_measured(out)
        check_no_partial(out)
        forecast, forecast_info = load_committed_forecast(args.repo_root, forecast_file, args.block)

    backend = service.backend(args.backend)
    isa = jit.transpile_ansatz(
        prepared["circuit"],
        backend,
        seed_transpiler=prepared["seeds"].transpiler,
        layout=layout,
    )
    physical = jit.logical_to_physical(isa)
    if sorted(physical) != sorted(layout):
        raise RuntimeError(f"a transzpilálás eltért a rögzített qubitpártól: {physical} ≠ {layout}")
    circuits = jit.build_block_circuits(plan, isa, points, backend)
    digests = [jit.circuit_digest(c) for c in circuits]
    print(f"Fizikai qubitek: {physical} (logikai 0. és 1. qubit; a protokollban rögzítve)")

    if args.dry_run:
        snapshot = jit.readout_snapshot(backend, physical)
        print(f"Kalibráció: {snapshot['last_update_date']}")
        for qubit, data in snapshot["qubits"].items():
            print(
                f"  qubit {qubit}: közölt kiolvasási hiba {data['measure_error']:.4f} "
                f"(0→1: {data['prob_meas1_prep0']:.4f}, 1→0: {data['prob_meas0_prep1']:.4f})"
            )
        print("Egzakt modellszámítás (kvóta nélkül)…")
        distributions = jit.exact_distributions(
            circuits, jit.build_exact_simulator(backend), physical
        )
        forecast = jit.build_forecast(
            block=args.block,
            plan=plan,
            digests=digests,
            distributions=distributions,
            points=points,
            snapshot=snapshot,
            logical_to_physical=physical,
            created_utc=utc_now(),
            vqebd_version=__version__,
            naive=jit.naive_forecasts(previous_raw_errors(args.data_dir, number)),
        )
        _print_models(forecast["models_mha"])
        if out.exists():
            print(f"FIGYELEM: a(z) {out} már létezik — az előrejelzés-fájl nem íródik felül")
        elif partial_path(out).exists():
            print(f"FIGYELEM: a(z) {partial_path(out)} megvan — előbb az őrzéséről kell dönteni")
        else:
            write_payload(forecast_file, forecast)
            write_circuit_files(args.data_dir, circuits, digests)
            print(f"Előrejelzés-fájl: {forecast_file} — a beküldés előtt commit és push kell")
        print("Dry run: a kapu elengedi, beküldés nem történt.")
        return 0

    check_forecast_circuits(forecast, digests)
    bridge = make_bridge(prepared, layout, args) if kind == "pilot" else None
    if bridge is not None:
        check_bridge(bridge, isa, list(prepared["points"][0]["theta_star"]), layout)
    snapshot_before = _optional(
        "a beküldés előtti kalibráció", jit.readout_snapshot, backend, physical
    )
    if snapshot_before is not None and (
        snapshot_before["last_update_date"] != forecast["calibration"]["last_update_date"]
    ):
        print(
            "FIGYELEM: a közölt kalibráció az előrejelzés óta frissült "
            f"({forecast['calibration']['last_update_date']} → "
            f"{snapshot_before['last_update_date']}); a modell az előrejelzés-fájl szerint számol"
        )

    sampler = make_sampler(backend)
    started = time.perf_counter()
    job = sampler.run([(c, None, s.shots) for c, s in zip(circuits, plan, strict=True)])
    job_id = str(job.job_id())
    print(f"Sampler-job beküldve: {job_id}")
    base = {"block": args.block, "kind": kind, "partial": True, "job_id": job_id}
    try:  # ha az eredményre várás megszakad, a job azonosítója ne vesszen el
        write_payload(partial_path(out), base)
    except OSError as exc:
        print(f"  FIGYELEM: a részleges mentés nem sikerült: {exc!r}", file=sys.stderr)
    result = job.result()
    counts = jit.counts_from_result(result)
    circuit_records = [
        {**{k: v for k, v in entry.items() if k != "pre_readout_distribution"}, "counts": table}
        for entry, table in zip(forecast["circuits"], counts, strict=True)
    ]
    try:  # a mért adat azonnal biztonságban: gyakoriságok és lövésenkénti bitek
        write_payload(partial_path(out), {**base, "circuits": circuit_records})
        save_shots(shots_path(out), result)
    except OSError as exc:
        print(f"  FIGYELEM: az azonnali mentés nem sikerült: {exc!r}", file=sys.stderr)

    metrics = read_metrics(service, job_id)
    spans = execution_spans(result)
    job_record = {
        "job_id": job_id,
        "wall_time_s": time.perf_counter() - started,
        "quantum_seconds": usage_seconds(metrics),
        "usage_final": usage_is_final(metrics),
        "timestamps": metrics.get("timestamps") or {},
        "execution_spans": spans,
        "calibration_precedes_measurement": jit.calibration_precedes_measurement(plan, spans),
    }
    evaluation = jit.evaluate_block(forecast, counts)
    passed = bool(evaluation["self_check"]["passed"])
    print(f"  job {job_id}: {job_record['quantum_seconds']} QPU-s; önellenőrzés: {passed}")

    bridge_payload = None
    if bridge is not None and passed:
        bridge_payload = run_bridge(bridge, prepared, service)

    snapshot_after = _optional("a blokk utáni kalibráció", jit.readout_snapshot, backend, physical)
    raw_usage_after = _optional("a blokk utáni kvóta", service.usage)
    payload = {
        "schema_version": BLOCK_SCHEMA_VERSION,
        "block": args.block,
        "kind": kind,
        "vqebd_version": __version__,
        "protocol_fingerprint": protocol_fingerprint(PROTOCOL),
        "timestamp": utc_now(),
        "backend": args.backend,
        "seed": args.seed,
        "physical_qubits": sorted(physical),
        "logical_to_physical": physical,
        "clbit_of_logical_qubit": list(range(len(physical))),
        "sampler_options": SAMPLER_OPTIONS,
        "forecast": forecast_info,
        "quota_before": usage,
        "quota_after": None if raw_usage_after is None else quota_summary(raw_usage_after),
        "calibration_before": snapshot_before,
        "calibration_after": snapshot_after,
        "job": job_record,
        "shots_file": shots_path(out).name,
        "circuits": circuit_records,
        "evaluation": evaluation,
        "bridge": bridge_payload,
    }
    write_payload(out, payload)
    partial_path(out).unlink(missing_ok=True)
    print(f"Mentve: {out} és {shots_path(out)}")
    _print_models(evaluation["models_mha"])
    raw = {g: v["raw_mha"] for g, v in evaluation["hardware"].items()}
    print("  gép (nyers): " + ", ".join(f"{g}: {v:+.2f}" for g, v in raw.items()))

    runs = [job_record, *(bridge_payload["runs"] if bridge_payload else [])]
    if not all(run["usage_final"] for run in runs):
        print("A végleges QPU-használat lekérdezése…")
        try:
            if finalize_usage(service, runs):
                write_payload(out, payload)
        except Exception as exc:
            print(f"  FIGYELEM: a véglegesítés megszakadt: {exc!r}", file=sys.stderr)
        for run in runs:
            state = "végleges" if run["usage_final"] else "NEM végleges"
            print(f"  job {run['job_id']}: {run['quantum_seconds']} QPU-s ({state})")
        print(f"Frissítve: {out}")

    if not passed:
        print(
            "HIBA: az önellenőrzés elbukott — egy kalibráló áramkör leggyakoribb bitstringje nem "
            "az előkészített állapot. Kódhiba vagy elcserélt hozzárendelés: a sorozat megáll, "
            f"ki kell vizsgálni ({evaluation['self_check']}).",
            file=sys.stderr,
        )
        return EXIT_SELF_CHECK
    return 0


if __name__ == "__main__":
    sys.exit(main())
