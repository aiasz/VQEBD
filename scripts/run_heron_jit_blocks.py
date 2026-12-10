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
- sorozatblokk csak akkor fut (és előrejelzés is csak akkor készül), ha minden áramköre
  bájtra azonos a pilotban futtatottal (``circuits/MANIFEST.json``);
- lefutott blokk kimenete nem írható felül; megszakadt kísérlet részleges mentése megőrzendő;
- a mért adat (gyakoriságok és lövésenkénti bitek) a job után **azonnal** mentésre kerül;
- önellenőrzés: a kalibráló áramkörök leggyakoribb bitstringje az előkészített állapot legyen —
  ha nem, a futtató a mentés után hibakóddal áll meg (kódhiba vagy elcserélt hozzárendelés),
  és a következő blokk nem indítható, amíg a bukott blokk fájlja a helyén van.

**Helyreállítás újramérés helyett** (``--recover``): a beküldés után azonnal készülő részleges
mentés a job azonosítóját az előrejelzés-fájl kivonatához köti. Ha az eredmény nem ér vissza
(megszakadt kapcsolat, leállt gép), vagy a kiértékelés hibára fut, a blokk **nem mérendő újra**:
a ``--recover`` a szolgáltatónál kész job eredményét azonosító alapján kéri le (vagy a már
mentett gyakoriságokból dolgozik), és ugyanazon a mentési és kiértékelési úton véglegesít.
A helyreállítás soha nem küld be jobot.

A modul sehol nem ütemez automatikusan (ADR-0008): minden blokkot a szerző indít.

Kilépési kódok: 0 rendben; 2 a kvótakapu megtagadta; 3 a blokk mentve, de az önellenőrzés
elbukott; 4 a mért adat megvan (részleges mentés), de nem véglegesíthető (kiértékelési hiba vagy
hibás lövésszám); 5 a job eredménye nem érkezett meg (a részleges mentés őrzi az azonosítót).

Használat::

    python scripts/run_heron_jit_blocks.py --block P0 --dry-run
    VQEBD_ALLOW_HARDWARE=true python scripts/run_heron_jit_blocks.py --block P0
    python scripts/run_heron_jit_blocks.py --block J3 --recover

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import hashlib
import importlib
import json
import os
import platform
import re
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import run_hardware_pes as prep
from run_heron_blocks import (
    _optional,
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
EXIT_EVALUATION = 4
"""A mért adat megvan (részleges mentés), de a blokk nem véglegesíthető."""
EXIT_NO_RESULT = 5
"""A job eredménye nem érkezett meg; a részleges mentés őrzi a job azonosítóját."""
MANIFEST_NAME = "MANIFEST.json"
JOB_DONE = "DONE"
SOFTWARE_MODULES = ("qiskit", "qiskit_ibm_runtime", "qiskit_aer", "numpy", "scipy")
BACKEND_SETTINGS = ("default_rep_delay", "rep_delay_range", "dt")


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
    """A J(n) csak a J(n−1) mentett kimenete és **sikeres önellenőrzése** után indulhat.

    Bukott önellenőrzés kódhibát vagy elcserélt hozzárendelést jelez: a sorozat áll, amíg az ok
    ki nem derül (terv 5.2). A bukott blokk fájlja más néven megőrzendő, a blokk megismétlendő.
    """
    if number < 2:
        return
    previous = data_dir / f"j{number - 1}.json"
    if not previous.is_file():
        raise RuntimeError(
            f"a J{number - 1} kimenete hiányzik — a J{number} még nem indítható (a blokkok "
            "sorban futnak)"
        )
    try:
        passed = json.loads(previous.read_text(encoding="utf-8"))["evaluation"]["self_check"][
            "passed"
        ]
    except (ValueError, KeyError, TypeError):
        passed = None
    if passed is not True:
        raise RuntimeError(
            f"a J{number - 1} önellenőrzése nem igazoltan sikeres ({passed!r}) — a sorozat megáll, "
            f"amíg az ok ki nem derül; a J{number} nem indítható. A bukott blokk fájlját más "
            f"néven meg kell őrizni (j{number - 1}_onellenorzes_K.json, a lövésenkénti adatát "
            f"j{number - 1}_onellenorzes_K_shots.npz néven), és a J{number - 1}-t meg kell "
            "ismételni"
        )


def check_no_partial(out: Path, block: str) -> None:
    """Megtagadja a futtatást, ha a blokknak részleges mentése van: előbb helyreállítás."""
    partial = partial_path(out)
    if partial.exists():
        raise RuntimeError(
            f"a(z) {partial} egy korábbi kísérlet részleges mentése. Először mindig: "
            f"`--block {block} --recover` — beküldés nélkül véglegesíti a lefutott jobot, vagy "
            "megmondja a job állapotát. A blokkot NEM kell újramérni, amíg a job lefuthat. Csak "
            "ha a szolgáltató szerint a job hibára futott vagy törölték: őrizd meg a fájlt "
            f"{out.stem}_megszakadt_K.partial.json néven (K = 1, 2, …) — utána indítható újra"
        )


def check_no_stale_shots(out: Path) -> None:
    """Megtagadja a futtatást, ha egy korábbi kísérlet lövésenkénti adata felülíródna."""
    shots = shots_path(out)
    if shots.exists():
        raise RuntimeError(
            f"a(z) {shots} egy korábbi kísérlet lövésenkénti adata — a blokk új futtatása "
            "felülírná. Előbb őrizd meg a blokkfájljával azonos néven (pl. "
            f"{out.stem}_onellenorzes_K_shots.npz)"
        )


def slot_key(spec: Any) -> str:
    """Egy áramkör helye a blokkban, a futási sorrendtől függetlenül: szerep|R|bázis|állapot."""
    read = spec.get if isinstance(spec, dict) else lambda name: getattr(spec, name)
    bond, basis, state = read("bond"), read("basis"), read("prepared_state")
    return "|".join(
        [
            str(read("role")),
            "-" if bond is None else str(float(bond)),
            "-" if basis is None else str(basis),
            "-" if state is None else str(int(state)),
        ]
    )


def check_manifest(data_dir: Path, plan: list[Any], digests: list[str]) -> None:
    """A sorozat minden blokkja bájtra ugyanazokat az áramköröket futtatja, mint a pilot.

    A ``circuits/MANIFEST.json`` a pilot áramköreinek kivonata helyenként (``slot_key``); eltérés
    vagy hiányzó jegyzék esetén sem előrejelzés nem készül, sem beküldés nem történik (terv 5.6).
    """
    path = data_dir / "circuits" / MANIFEST_NAME
    if not path.is_file():
        raise RuntimeError(
            f"a befagyasztott áramkörök jegyzéke ({path}) hiányzik — sorozatblokk nem indítható"
        )
    try:
        slots = dict(json.loads(path.read_text(encoding="utf-8"))["slots"])
    except (ValueError, KeyError, TypeError) as exc:
        raise RuntimeError(
            f"a befagyasztott áramkörök jegyzéke ({path}) nem olvasható: {exc!r}"
        ) from exc
    built = {slot_key(spec): digest for spec, digest in zip(plan, digests, strict=True)}
    for slot, digest in built.items():
        if slots.get(slot) != digest:
            raise RuntimeError(
                f"a(z) {slot} áramköre eltér a befagyasztott jegyzéktől ({path.name}): most "
                f"{digest[:12]}…, a jegyzékben {str(slots.get(slot))[:12]}… — a sorozat "
                "ugyanazokat az áramköröket futtatja, mint a pilot; megtagadva. Az áramkörök "
                "szövege csak a rögzített környezetben (a projekt konténerképe, PYTHONHASHSEED=0) "
                "épül fel bájtra azonosan; most PYTHONHASHSEED="
                f"{os.environ.get('PYTHONHASHSEED')!r}"
            )
    if len(built) != len(plan) or set(slots) != set(built):
        raise RuntimeError(
            f"a befagyasztott jegyzék ({path.name}) helyei nem a blokk tervének helyei: "
            f"{sorted(set(slots) ^ set(built))} — megtagadva"
        )


def check_naive_forecast(forecast: dict[str, Any], data_dir: Path, number: int) -> None:
    """Az előrejelzés naiv jóslata az **összes** korábbi blokkból készült-e.

    A korábbi blokkok hiányában írt előrejelzés naiv jóslata más blokkra vonatkozna, mint amit a
    neve állít (az „előző” a kettővel korábbi lenne) — ilyenkor friss előrejelzés kell.
    """
    current = jit.naive_forecasts(previous_raw_errors(data_dir, number))
    if forecast.get("naive_mha") != current:
        raise RuntimeError(
            "az előrejelzés-fájl naiv jóslata nem a most meglévő korábbi blokkokból számolt "
            "érték (az előrejelzés egy korábbi blokk kimenete előtt készült) — friss --dry-run, "
            "commit és push kell"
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


def missing_previous_blocks(data_dir: Path, number: int) -> list[str]:
    """A sorozat korábbi blokkjai közül azok, amelyeknek nincs mentett kimenete."""
    return [f"J{n}" for n in range(1, number) if not (data_dir / f"j{n}.json").is_file()]


def previous_attempts(out: Path) -> list[dict[str, Any]]:
    """A blokk megőrzött korábbi kísérletei (megszakadt job, bukott önellenőrzés) és a jobjuk.

    A megőrzés nevei pontosan ``<blokk>_megszakadt_K.partial.json`` és
    ``<blokk>_onellenorzes_K.json`` (K = 1, 2, …) — az elemzés is csak ezt a két mintát fogadja el
    megőrzött kísérletként, minden más blokkfájlnak látszó névre hibát ad.
    """
    pattern = re.compile(
        rf"^{re.escape(out.stem)}_(megszakadt_[1-9][0-9]*\.partial|onellenorzes_[1-9][0-9]*)\.json$"
    )
    found = [p for p in out.parent.iterdir() if p.is_file() and pattern.match(p.name)]
    attempts: list[dict[str, Any]] = []
    for path in sorted(found, key=lambda p: p.name):
        job_id = None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            job_id = data.get("job_id") or (data.get("job") or {}).get("job_id")
        except (OSError, ValueError, AttributeError) as exc:
            print(f"  FIGYELEM: a(z) {path.name} nem olvasható: {exc!r}", file=sys.stderr)
        attempts.append({"file": path.name, "job_id": None if job_id is None else str(job_id)})
    return attempts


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


def _plain(value: Any) -> Any:
    """JSON-ba írható másolat (a nem beállított érték a szövege szerint, pl. ``"Unset"``)."""
    return json.loads(json.dumps(value, default=str))


def execution_settings(sampler: Any, backend: Any) -> dict[str, Any]:
    """Ami ténylegesen futott: a Sampler valódi beállítás-objektuma és a backend időzítése.

    A nem beállított értékeknél a szolgáltató alapértéke érvényes (például az ismétlési
    késleltetésnél a backend ``default_rep_delay`` értéke) — ezért kerül ide az is. Minden
    olvasás védett: ami nem olvasható, ``None``.
    """
    options = None
    try:
        raw = getattr(sampler, "options", None)
        if dataclasses.is_dataclass(raw) and not isinstance(raw, type):
            options = _plain(dataclasses.asdict(raw))
        elif raw is not None:
            options = _plain(dict(raw) if isinstance(raw, dict) else vars(raw))
    except Exception as exc:
        print(f"  FIGYELEM: a Sampler beállításai nem olvashatók: {exc!r}", file=sys.stderr)
    values: dict[str, Any] = {}
    for name in BACKEND_SETTINGS:
        try:
            values[name] = _plain(getattr(backend, name, None))
        except Exception as exc:
            print(f"  FIGYELEM: a backend {name} értéke nem olvasható: {exc!r}", file=sys.stderr)
            values[name] = None
    return {"sampler_options": options, "backend": values}


def head_commit(repo_root: Path, path: Path) -> str | None:
    """A ``HEAD`` commit azonosítója ``git`` program nélkül; ``None``, ha nem olvasható."""
    try:
        relative = path.resolve().relative_to(repo_root.resolve()).as_posix()
        return str(committed_state(repo_root, relative)["head"])
    except Exception:
        return None


def software_versions(code_commit: str | None) -> dict[str, Any]:
    """A futtató szoftverkörnyezet: a Python és a számítást meghatározó csomagok verziója.

    ``code_commit``: a tároló ``HEAD`` commitja a futtatáskor. A futtató csak az előrejelzés-fájl
    commitolt állapotát ellenőrzi — azt nem, hogy a kód munkapéldánya azonos-e ezzel a committal.
    """
    versions: dict[str, Any] = {"python": platform.python_version()}
    for module in SOFTWARE_MODULES:
        try:
            versions[module] = str(importlib.import_module(module).__version__)
        except Exception:
            versions[module] = None
    versions["vqebd"] = __version__
    versions["code_commit"] = code_commit
    return versions


def job_status(job: Any) -> str:
    """A job állapota a szolgáltatónál, nagybetűs szövegként (``DONE``, ``RUNNING``, …)."""
    status = job.status()
    return str(getattr(status, "name", status)).upper()


def recover_command(block: str) -> str:
    return f"python scripts/run_heron_jit_blocks.py --block {block} --recover"


def store_measurement(
    out: Path,
    base: dict[str, Any],
    forecast: dict[str, Any],
    result: Any,
    wall_time_s: float | None,
) -> dict[str, Any]:
    """A megérkezett eredmény **azonnali** mentése: gyakoriságok, időszakaszok, lövésenkénti bitek.

    Visszaadja a részleges mentés tartalmát — a véglegesítés (``finalize_block``) ebből dolgozik,
    a rendes futtatásnál és a helyreállításnál egyaránt. Ha az eredmény áramköreinek száma nem a
    tervezett, a gyakoriságok ``unmatched_counts`` néven őrződnek meg (nem vesznek el).
    """
    counts = jit.counts_from_result(result)
    state = {
        **base,
        "result_saved_utc": utc_now(),
        "wall_time_s": wall_time_s,
        "execution_spans": execution_spans(result),
    }
    state.pop("unmatched_counts", None)
    if len(counts) == len(forecast["circuits"]):
        state["circuits"] = [
            {**{k: v for k, v in entry.items() if k != "pre_readout_distribution"}, "counts": table}
            for entry, table in zip(forecast["circuits"], counts, strict=True)
        ]
    else:
        state["unmatched_counts"] = counts
    try:
        write_payload(partial_path(out), state)
    except Exception as exc:  # a véglegesítés a memóriában lévő adatból ettől még megtörténhet
        print(f"  FIGYELEM: az azonnali mentés nem sikerült: {exc!r}", file=sys.stderr)
    try:
        save_shots(shots_path(out), result)
    except Exception as exc:  # a gyakoriságok már megvannak: ez nem állíthatja meg a mentést
        print(f"  FIGYELEM: a lövésenkénti adat mentése nem sikerült: {exc!r}", file=sys.stderr)
    return state


def shot_mismatches(records: list[dict[str, Any]]) -> list[str]:
    """Azok az áramkörök, amelyek gyakoriságainak összege nem a tervezett lövésszám."""
    problems = []
    for record in records:
        total = sum(int(v) for v in record["counts"].values())
        if total != int(record["shots"]):
            problems.append(
                f"{record['index']}. áramkör ({slot_key(record)}): a gyakoriságok összege "
                f"{total}, a tervezett lövésszám {record['shots']}"
            )
    return problems


def finalize_block(
    *,
    args: argparse.Namespace,
    kind: str,
    plan: list[Any],
    out: Path,
    forecast: dict[str, Any],
    state: dict[str, Any],
    service: Any,
    recovered: bool,
    run_bridge_measurement: Callable[[], dict[str, Any]] | None = None,
    read_after: Callable[[], tuple[Any, Any]] | None = None,
) -> int:
    """A mentett mérésből (``state``, a részleges mentés tartalma) a végleges blokkfájl.

    A rendes futtatás és a helyreállítás **ugyanezen** az úton megy át: lövésszám-ellenőrzés,
    kiértékelés a commitolt előrejelzés ellen, mentés, a részleges mentés törlése. Ha a blokk nem
    véglegesíthető, a részleges mentés (benne a mért adat és az előrejelzés kötése) megmarad.
    """
    partial = partial_path(out)
    job_id = str(state["job_id"])
    kept = f"a mért adat megmaradt: {partial}"
    records = state.get("circuits")
    if records is None:
        print(
            f"HIBA: a(z) {job_id} job eredménye nem {len(plan)} áramkört tartalmaz — {kept}. "
            "A blokk nem véglegesíthető; ki kell vizsgálni.",
            file=sys.stderr,
        )
        return EXIT_EVALUATION
    problems = shot_mismatches(records)
    if problems:
        print(
            f"HIBA: a(z) {job_id} job lövésszáma nem a tervezett — {'; '.join(problems)}. "
            f"A blokk nem véglegesíthető ({kept}); ki kell vizsgálni.",
            file=sys.stderr,
        )
        return EXIT_EVALUATION
    try:
        evaluation = jit.evaluate_block(forecast, [record["counts"] for record in records])
    except Exception as exc:
        print(
            f"HIBA: a kiértékelés hibára futott: {exc!r} — {kept}. A blokkot NEM kell újramérni: "
            f"az ok elhárítása után beküldés nélkül véglegesíthető: {recover_command(args.block)}",
            file=sys.stderr,
        )
        return EXIT_EVALUATION
    passed = bool(evaluation["self_check"]["passed"])

    metrics = read_metrics(service, job_id)
    spans = state.get("execution_spans")
    job_record = {
        "job_id": job_id,
        "wall_time_s": state.get("wall_time_s"),
        "quantum_seconds": usage_seconds(metrics),
        "usage_final": usage_is_final(metrics),
        "timestamps": metrics.get("timestamps") or {},
        "execution_spans": spans,
        "calibration_precedes_measurement": jit.calibration_precedes_measurement(plan, spans),
    }
    print(f"  job {job_id}: {job_record['quantum_seconds']} QPU-s; önellenőrzés: {passed}")

    bridge_payload = None
    if run_bridge_measurement is not None and passed:
        bridge_payload = run_bridge_measurement()
    snapshot_after, quota_after = (None, None) if read_after is None else read_after()

    physical = [int(q) for q in state.get("logical_to_physical") or forecast["logical_to_physical"]]
    shots = shots_path(out)
    payload = {
        "schema_version": BLOCK_SCHEMA_VERSION,
        "block": args.block,
        "kind": kind,
        "vqebd_version": __version__,
        "protocol_fingerprint": protocol_fingerprint(PROTOCOL),
        "timestamp": state.get("submitted_utc") if recovered else utc_now(),
        "backend": args.backend,
        "seed": args.seed,
        "physical_qubits": sorted(physical),
        "logical_to_physical": physical,
        "clbit_of_logical_qubit": list(range(len(physical))),
        "sampler_options": SAMPLER_OPTIONS,
        "execution_settings": state.get("execution_settings"),
        "software": state.get("software"),
        "forecast": state["forecast"],
        "submitted_utc": state.get("submitted_utc"),
        "previous_attempts": previous_attempts(out),
        "quota_before": state.get("quota_before"),
        "quota_after": quota_after,
        "calibration_before": state.get("calibration_before"),
        "calibration_after": snapshot_after,
        "job": job_record,
        "shots_file": shots.name if shots.is_file() else None,
        "circuits": records,
        "evaluation": evaluation,
        "bridge": bridge_payload,
    }
    if recovered:
        payload["recovered"] = True
        payload["recovery_utc"] = utc_now()
        payload["recovery_software"] = software_versions(
            head_commit(args.repo_root, forecast_path(args.data_dir, args.block))
        )
    write_payload(out, payload)
    partial.unlink(missing_ok=True)
    print(f"Mentve: {out}" + (f" és {shots}" if shots.is_file() else " (lövésenkénti adat nélkül)"))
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
            final = "végleges" if run["usage_final"] else "NEM végleges"
            print(f"  job {run['job_id']}: {run['quantum_seconds']} QPU-s ({final})")
        print(f"Frissítve: {out}")

    if not passed:
        print(
            "HIBA: az önellenőrzés elbukott — egy kalibráló áramkör leggyakoribb bitstringje nem "
            "az előkészített állapot. Kódhiba vagy elcserélt hozzárendelés: a sorozat megáll, "
            f"ki kell vizsgálni ({evaluation['self_check']}). A következő blokk nem indítható, "
            f"amíg ez a fájl a helyén van; megőrzés: {out.stem}_onellenorzes_K.json és "
            f"{out.stem}_onellenorzes_K_shots.npz, utána a blokk megismételhető.",
            file=sys.stderr,
        )
        return EXIT_SELF_CHECK
    return 0


def load_bound_forecast(forecast_file: Path, state: dict[str, Any], block: str) -> dict[str, Any]:
    """Az az előrejelzés, amelyhez a részleges mentés a jobot köti — bájtra ellenőrizve.

    A kötés az előrejelzés-fájl SHA-256 kivonata, amelyet a futtató a beküldéskor (a commit és a
    feltöltés ellenőrzése után) rögzített. A helyreállításnál ezért sem a commit, sem a fájl kora
    nem számít: csak az, hogy bájtra ugyanaz a fájl legyen.
    """
    binding = state.get("forecast")
    if not (
        isinstance(binding, dict)
        and binding.get("sha256")
        and state.get("circuit_digests")
        and state.get("job_id")
    ):
        raise RuntimeError(
            "a részleges mentésben nincs meg a job és az előrejelzés kötése (job-azonosító, az "
            "előrejelzés-fájl SHA-256 kivonata, áramkör-kivonatok) — nem igazolható, melyik "
            "előrejelzéshez tartozik a job; helyreállítás megtagadva"
        )
    if not forecast_file.is_file():
        raise RuntimeError(
            f"nincs előrejelzés-fájl ({forecast_file}) — a helyreállításhoz az a fájl kell, "
            f"amelyhez a job kötve van (commit: {binding.get('commit')})"
        )
    raw = forecast_file.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != binding["sha256"]:
        raise RuntimeError(
            f"a(z) {forecast_file} előrejelzés-fájl nem az, amelyhez a job kötve van (SHA-256 "
            f"{digest[:12]}… ≠ {str(binding['sha256'])[:12]}…) — a {binding.get('commit')} commit "
            "szerinti fájl kell; helyreállítás megtagadva"
        )
    forecast: dict[str, Any] = json.loads(raw)
    if forecast.get("block") != block:
        raise RuntimeError(
            f"az előrejelzés-fájl másik blokkhoz készült ({forecast.get('block')} ≠ {block})"
        )
    if forecast.get("protocol_fingerprint") != protocol_fingerprint(PROTOCOL):
        raise RuntimeError(
            "az előrejelzés-fájl másik protokollhoz készült — a kiértékelés a mostani kóddal nem "
            "végezhető el; helyreállítás megtagadva"
        )
    if [c["sha256"] for c in forecast["circuits"]] != list(state["circuit_digests"]):
        raise RuntimeError(
            "az előrejelzés-fájl áramkörei nem azok, amelyeket a job futtatott (kivonat-eltérés) "
            "— helyreállítás megtagadva"
        )
    return forecast


def recover_block(
    args: argparse.Namespace, kind: str, plan: list[Any], out: Path, forecast_file: Path
) -> int:
    """Lefutott job véglegesítése **beküldés nélkül** (``--recover``).

    Ez a függvény nem épít sem Samplert, sem híd-kiértékelőt: szerkezetileg nem tud jobot
    beküldeni. Ha a részleges mentésben a gyakoriságok már megvannak, azokból dolgozik; különben
    a jobot azonosító alapján kéri le, és csak akkor veszi át az eredményét, ha a szolgáltató
    késznek (``DONE``) jelenti. Kvótakapu és korellenőrzés nincs: semmi nem fogy, és a kötés az
    előrejelzés-fájl kivonata.
    """
    partial = partial_path(out)
    if out.exists():
        raise RuntimeError(
            f"a(z) {out} már létezik — a blokk már véglegesítve van, nincs mit helyreállítani"
        )
    if not partial.is_file():
        raise RuntimeError(f"nincs részleges mentés ({partial}) — nincs mit helyreállítani")
    check_protocol_arguments(args)
    state: dict[str, Any] = json.loads(partial.read_text(encoding="utf-8"))
    if state.get("block") != args.block:
        raise RuntimeError(f"a részleges mentés másik blokké ({state.get('block')} ≠ {args.block})")
    forecast = load_bound_forecast(forecast_file, state, args.block)
    job_id = str(state["job_id"])
    print(f"Helyreállítás: a(z) {job_id} job véglegesítése — beküldés NEM történik.")
    service = connect_service()  # csak olvasás: a job állapota, eredménye és metrikái

    if state.get("circuits") is not None:
        if [c.get("sha256") for c in state["circuits"]] != list(state["circuit_digests"]):
            raise RuntimeError(
                "a részleges mentés áramkörei nem a kötésben rögzítettek — helyreállítás megtagadva"
            )
        print("A gyakoriságok a részleges mentésben megvannak — az eredményt nem kell lekérni.")
    else:
        try:
            job = service.job(job_id)
            status = job_status(job)
        except Exception as exc:
            print(
                f"MEGTAGADVA: a(z) {job_id} job állapota nem kérdezhető le: {exc!r} — a részleges "
                "mentés érintetlen, később újra próbálható.",
                file=sys.stderr,
            )
            return EXIT_NO_RESULT
        if status != JOB_DONE:
            print(
                f"MEGTAGADVA: a(z) {job_id} job állapota a szolgáltatónál {status}, nem "
                f"{JOB_DONE} — az eredményét nem vesszük át, a részleges mentés érintetlen. Ha a "
                "job még sorban áll vagy fut: később újra --recover. Ha hibára futott vagy "
                f"törölték: a fájl megőrzendő {out.stem}_megszakadt_K.partial.json néven, és a "
                "blokk friss előrejelzéssel újra indítható.",
                file=sys.stderr,
            )
            return EXIT_NO_RESULT
        try:
            result = job.result()
        except Exception as exc:
            print(
                f"MEGTAGADVA: a(z) {job_id} job eredménye nem kérhető le: {exc!r} — a részleges "
                "mentés érintetlen, később újra próbálható.",
                file=sys.stderr,
            )
            return EXIT_NO_RESULT
        if result is None:
            print(
                f"MEGTAGADVA: a(z) {job_id} job eredménye üres (None) — a részleges mentés "
                "érintetlen; ki kell vizsgálni.",
                file=sys.stderr,
            )
            return EXIT_NO_RESULT
        state = store_measurement(out, state, forecast, result, None)

    return finalize_block(
        args=args,
        kind=kind,
        plan=plan,
        out=out,
        forecast=forecast,
        state=state,
        service=service,
        recovered=True,
    )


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
    parser.add_argument(
        "--recover",
        action="store_true",
        help="lefutott job véglegesítése a részleges mentésből — soha nem küld be jobot",
    )
    args = parser.parse_args(argv)

    if not BLOCK_RE.match(args.block):
        parser.error("a blokk P0 vagy J1…J24 lehet")
    if args.recover and args.dry_run:
        parser.error("a --recover és a --dry-run együtt nem adható meg")
    number = block_number(args.block)
    kind = "pilot" if number == 0 else "confirmatory"
    plan = jit.block_plan(number)
    out = args.data_dir / f"{args.block.lower()}.json"
    forecast_file = forecast_path(args.data_dir, args.block)
    if args.recover:
        return recover_block(args, kind, plan, out, forecast_file)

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
        check_no_partial(out, args.block)
        check_no_stale_shots(out)
        forecast, forecast_info = load_committed_forecast(args.repo_root, forecast_file, args.block)
        if kind != "pilot":
            check_naive_forecast(forecast, args.data_dir, number)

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
    if kind != "pilot":  # eltérő áramkörrel előrejelzés sem készül, beküldés sem történik
        check_manifest(args.data_dir, plan, digests)

    if args.dry_run:
        snapshot = jit.readout_snapshot(backend, physical)
        print(f"Kalibráció: {snapshot['last_update_date']}")
        for qubit, data in snapshot["qubits"].items():
            print(
                f"  qubit {qubit}: közölt kiolvasási hiba {data['measure_error']:.4f} "
                f"(0→1: {data['prob_meas1_prep0']:.4f}, 1→0: {data['prob_meas0_prep1']:.4f})"
            )
        missing = missing_previous_blocks(args.data_dir, number)
        if missing:
            print(
                "FIGYELEM: a naiv jóslatokhoz hiányzik a korábbi blokkok kimenete: "
                f"{', '.join(missing)} — a naiv jóslat csak a meglévő blokkokból készül (ha egy "
                "sincs, nem készül). Ilyen előrejelzéssel a blokk nem küldhető be: a hiányzó "
                "blokkok lefutása után friss --dry-run kell."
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
        forecast["software"] = software_versions(head_commit(args.repo_root, forecast_file))
        _print_models(forecast["models_mha"])
        if out.exists():
            print(f"FIGYELEM: a(z) {out} már létezik — az előrejelzés-fájl nem íródik felül")
        elif partial_path(out).exists():
            print(
                f"FIGYELEM: a(z) {partial_path(out)} megvan — az előrejelzés-fájl nem íródik "
                f"felül. Lefutott job véglegesítése: {recover_command(args.block)}"
            )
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
    base: dict[str, Any] = {
        "block": args.block,
        "kind": kind,
        "partial": True,
        "job_id": None,
        "submitted_utc": None,
        "forecast": forecast_info,
        "circuit_digests": digests,
        "logical_to_physical": physical,
        "execution_settings": execution_settings(sampler, backend),
        "software": software_versions(forecast_info["commit"]),
        "quota_before": usage,
        "calibration_before": snapshot_before,
    }
    started = time.perf_counter()
    job = sampler.run([(c, None, s.shots) for c, s in zip(circuits, plan, strict=True)])
    job_id = str(job.job_id())
    print(f"Sampler-job beküldve: {job_id}")
    base.update(job_id=job_id, submitted_utc=utc_now())
    try:  # a job azonosítója és az előrejelzés kötése azonnal lemezre kerül
        write_payload(partial_path(out), base)
    except Exception as exc:  # a mentés hibája nem szakíthatja meg az eredményre várást
        print(f"  FIGYELEM: a részleges mentés nem sikerült: {exc!r}", file=sys.stderr)
    lost: BaseException | None = None
    result = None
    try:
        result = job.result()
    except (Exception, KeyboardInterrupt) as exc:
        lost = exc
    if result is None:
        reason = "az eredmény üres (None)" if lost is None else repr(lost)
        print(
            f"HIBA: a(z) {job_id} job eredménye nem érkezett meg: {reason}. A job a "
            "szolgáltatónál ettől még lefuthat — a blokkot NEM kell újramérni. A részleges mentés "
            f"({partial_path(out)}) őrzi a job azonosítóját és az előrejelzés kötését; a kész job "
            f"eredménye beküldés nélkül lekérhető: {recover_command(args.block)}",
            file=sys.stderr,
        )
        return EXIT_NO_RESULT
    try:
        state = store_measurement(out, base, forecast, result, time.perf_counter() - started)
    except Exception as exc:
        print(
            f"HIBA: a(z) {job_id} job eredménye nem dolgozható fel: {exc!r}. A blokkot NEM kell "
            f"újramérni; az ok elhárítása után: {recover_command(args.block)}",
            file=sys.stderr,
        )
        return EXIT_EVALUATION

    def read_after() -> tuple[Any, Any]:
        snapshot_after = _optional(
            "a blokk utáni kalibráció", jit.readout_snapshot, backend, physical
        )
        raw_usage_after = _optional("a blokk utáni kvóta", service.usage)
        return snapshot_after, None if raw_usage_after is None else quota_summary(raw_usage_after)

    return finalize_block(
        args=args,
        kind=kind,
        plan=plan,
        out=out,
        forecast=forecast,
        state=state,
        service=service,
        recovered=False,
        run_bridge_measurement=(
            None if bridge is None else lambda: run_bridge(bridge, prepared, service)
        ),
        read_after=read_after,
    )


if __name__ == "__main__":
    sys.exit(main())
