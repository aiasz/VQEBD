#!/usr/bin/env python3
"""Fázis 12 — a pilot és a sorozat elemzése a mentett blokkfájlokból (csak olvasás, 0 QPU-s).

A ``docs/figures/data/f12/`` blokkfájljait (``p0.json``, ``j1.json`` …) és a job **előtt**
commitolt előrejelzés-fájlokat (``forecast/*.json``) olvassa. Minden blokknál ellenőrzi, hogy az
előrejelzés-fájl bájtra az-e, amelynek a kivonatát a blokk a beküldéskor rögzítette, és hogy a
blokkba mentett **teljes** kiértékelés a nyers gyakoriságokból a rögzített függvénnyel
(``vqebd.heron_jit.evaluate_block``) újraszámolva ugyanazt adja-e; ha nem, az elemzés megáll.
A számítás a ``vqebd.heron_jit_analysis`` rögzített szabályai szerint történik:

- **H12** (terv 8.1) a protokoll ``h12_model`` modelljével, a sorozat blokkjain — a pilot (P0)
  **soha** nem része a próbának; ítélet csak a teljes sorozatból születik, vagy ha a sorozat
  végét külső okkal kimondták (``SERIES_ENDED.json``, terv 7/6) — addig ``in_progress``;
- a **közbenső pillantás** (terv 7.) a 10. blokktól, csak a szórásra; ha megállít, a H12 ítélete
  „nem igazolható” (``not_demonstrable``), a későbbi blokkoktól függetlenül;
- az **F1–F8** leíró eredmények (terv 6.) és az előre megnevezett **érzékenységi vizsgálatok**
  (``series.sensitivity``), mind, akármit mutatnak — az ítéletet egyik sem változtatja meg.

A sorozatba csak a szabályos nevű blokkfájlok (``j1.json`` … ``j24.json``) számítanak: minden
blokk más jobból származik, a jobok időrendben követik egymást, az előrejelzés-fájl az adott
blokkhoz készült, és a blokk önellenőrzése sikerült (terv 6.). A megőrzött, be nem számító
kísérletek (``jN_onellenorzes_K.json``, ``jN_megszakadt_K.partial.json``) a kimenetben
név szerint szerepelnek (``series.preserved_attempts``).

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
import math
import re
import sys
from pathlib import Path
from typing import Any

from analyze_heron import load_ages
from vqebd import heron_jit as jit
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


EVALUATION_TOLERANCE = 1e-9
"""Ennyi (abszolút és relatív) eltérést enged az újraszámolt és a mentett kiértékelés számai
között: a kerekítési zajnál jóval több, egyetlen lövés hatásánál (≥ 0,006 mHa, ≥ 1e-4 a
mátrixelemekben) nagyságrendekkel kevesebb."""

SERIES_END_FILE = "SERIES_ENDED.json"
"""A sorozat lezárásának nyilatkozata (terv 7/6); nélküle a rövidebb sorozat ``in_progress``."""

END_REASONS = ("device_retired", "device_unavailable", "access_terminated", "end_date_reached")
"""A sorozat idő előtti lezárásának megengedett — az eredménytől független, külső — okai."""
SERIES_END_DATE = "2027-04-30"
"""A határnap (terv 7/6 d): a rá hivatkozó lezárás (``end_date_reached``) korábban nem kelhet."""

_STRUCTURE_ERRORS = (KeyError, IndexError, TypeError, ValueError, AttributeError, ArithmeticError)
"""Hibás szerkezetű bemenet jelei: ezekből :class:`AnalysisError` lesz, nem programhiba-kiírás."""

_BLOCK_LIKE = re.compile(r"^j[0-9].*\.json$", re.IGNORECASE)
_CANONICAL = re.compile(r"^j([1-9][0-9]?)\.json$")
_UNFINISHED = re.compile(r"^j([1-9][0-9]?)\.partial\.json$")
_PRESERVED = re.compile(
    r"^j[1-9][0-9]?_(onellenorzes_[1-9][0-9]*\.json|megszakadt_[1-9][0-9]*\.partial\.json)$"
)


def _first_difference(stored: Any, fresh: Any, where: str) -> str | None:
    """Az első eltérés helye és leírása a mentett és az újraszámolt érték között (vagy ``None``)."""
    plain = (bool, str, type(None))
    if isinstance(stored, plain) or isinstance(fresh, plain):
        same = type(stored) is type(fresh) and stored == fresh
    elif isinstance(stored, int | float) and isinstance(fresh, int | float):
        same = (math.isnan(stored) and math.isnan(fresh)) or math.isclose(
            stored, fresh, rel_tol=EVALUATION_TOLERANCE, abs_tol=EVALUATION_TOLERANCE
        )
    elif isinstance(stored, dict) and isinstance(fresh, dict):
        for key in sorted(set(stored) | set(fresh)):
            if key not in stored:
                return f"{where}/{key}: a mentett kiértékelésből hiányzik"
            if key not in fresh:
                return f"{where}/{key}: a rögzített függvény ilyet nem számol"
            found = _first_difference(stored[key], fresh[key], f"{where}/{key}")
            if found is not None:
                return found
        return None
    elif isinstance(stored, list) and isinstance(fresh, list):
        if len(stored) != len(fresh):
            return f"{where}: mentett hossz {len(stored)}, újraszámolt {len(fresh)}"
        for index, (old, new) in enumerate(zip(stored, fresh, strict=True)):
            found = _first_difference(old, new, f"{where}/{index}")
            if found is not None:
                return found
        return None
    else:
        same = False
    return None if same else f"{where}: mentett {stored!r}, újraszámolt {fresh!r}"


def check_evaluation(block: dict[str, Any]) -> None:
    """A mentett kiértékelés a rögzített függvény eredménye-e a nyers gyakoriságokból (terv 8.2/3).

    A blokk minden származtatott száma — a modellek, az eltérések, a kiolvasási mátrixok, a
    hardver-, a tükör- és a koherenciaértékek, az önellenőrzés — a job előtt commitolt
    előrejelzés és a jobban mért gyakoriságok szabad paraméter nélküli függvénye. Az elemzés
    ezért nem a blokkfájlba írt számnak hisz: a gyakoriságokból újraszámolja, a **teljes**
    mentett kiértékelést összeveti vele (:data:`EVALUATION_TOLERANCE`; a nem szám értékek
    pontosan), és bármely eltérésnél megáll.

    Raises:
        AnalysisError: Ha a mentett kiértékelés bármely eleme nem reprodukálható.
    """
    label = str(block.get("block"))
    circuits = sorted(block["circuits"], key=lambda c: int(c["index"]))
    computed = jit.evaluate_block(block["forecast_data"], [c["counts"] for c in circuits])
    fresh = json.loads(json.dumps(computed))  # a mentett alakban (kulcsok szövegként) hasonlítunk
    found = _first_difference(block["evaluation"], fresh, "evaluation")
    if found is not None:
        raise AnalysisError(
            f"a(z) {label} blokk mentett kiértékelése nem reprodukálható a nyers "
            f"gyakoriságokból ({found})"
        )


def _read_json_object(path: Path) -> dict[str, Any]:
    try:
        content = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise AnalysisError(f"a(z) {path.name} nem olvasható JSON-fájlként ({exc})") from exc
    if not isinstance(content, dict):
        raise AnalysisError(f"a(z) {path.name} tartalma nem JSON-objektum")
    return content


def load_block(data_dir: Path, name: str) -> dict[str, Any]:
    """Egy blokk a hozzá tartozó előrejelzéssel (``forecast_data``).

    Raises:
        AnalysisError: Ha a blokkfájl vagy az előrejelzés-fájl hiányzik, hibás szerkezetű, nem az
            a fájl, amelynek a kivonatát a blokk a beküldéskor rögzítette, vagy más blokkhoz
            készült; vagy ha a mentett kiértékelés a nyers gyakoriságokból nem reprodukálható
            (:func:`check_evaluation`).
    """
    block = _read_json_object(data_dir / f"{name}.json")
    label = str(block.get("block"))
    path = data_dir / "forecast" / f"{name}.json"
    if not path.is_file():
        raise AnalysisError(f"a(z) {label} blokk előrejelzés-fájlja hiányzik ({path})")
    try:
        raw = path.read_bytes()
        recorded = (block.get("forecast") or {}).get("sha256")
        if hashlib.sha256(raw).hexdigest() != recorded:
            raise AnalysisError(
                f"a(z) {label} blokk előrejelzés-fájlja megváltozott a beküldés óta "
                "(a SHA-256 kivonat nem egyezik a blokkfájlban rögzítettel)"
            )
        forecast = json.loads(raw)
        if not isinstance(forecast, dict):
            raise AnalysisError(f"a(z) {label} blokk előrejelzés-fájlja nem JSON-objektum")
        if forecast.get("block") != block.get("block"):
            raise AnalysisError(
                f"a(z) {label} blokk előrejelzés-fájlja nem ehhez a blokkhoz készült, hanem "
                f"a(z) {forecast.get('block')!r} blokkhoz"
            )
        block["forecast_data"] = forecast
        check_evaluation(block)
    except AnalysisError:
        raise
    except (OSError, *_STRUCTURE_ERRORS) as exc:
        raise AnalysisError(
            f"a(z) {label} blokk ({name}.json) hibás szerkezetű: {type(exc).__name__}: {exc}"
        ) from exc
    return block


def series_files(data_dir: Path, planned: int) -> tuple[list[int], list[str]]:
    """A könyvtár sorozatfájljai: a beszámító blokkok sorszáma és a megőrzött kísérletek neve.

    A sorozatba csak a ``j1.json`` … ``j<planned>.json`` nevű fájl számít. A megőrzött, be nem
    számító kísérletek neve ``jN_onellenorzes_K.json`` (bukott önellenőrzés) vagy
    ``jN_megszakadt_K.partial.json`` (megszakadt futás). Minden más, blokkfájlnak látszó név
    hiba: egy ``j01.json`` ugyanazt a blokkot kétszer számoltatná. Egy ``jN.partial.json``
    befejezetlen blokkot jelez: amíg megvan, az elemzés nem fut (előbb ``--recover``).

    Raises:
        AnalysisError: Ha a könyvtárban szabálytalan nevű, blokkfájlnak látszó fájl vagy egy
            befejezetlen blokk részleges mentése van.
    """
    numbers: list[int] = []
    preserved: list[str] = []
    for name in sorted(f.name for f in data_dir.iterdir() if f.is_file()):
        if not _BLOCK_LIKE.match(name):
            continue
        canonical = _CANONICAL.match(name)
        if canonical is not None and int(canonical.group(1)) <= planned:
            numbers.append(int(canonical.group(1)))
        elif _PRESERVED.match(name):
            preserved.append(name)
        elif (unfinished := _UNFINISHED.match(name)) is not None:
            block = f"J{unfinished.group(1)}"
            raise AnalysisError(
                f"a(z) {name} egy befejezetlen blokk ({block}) részleges mentése: a jobja "
                f"lefuthatott, de a blokkfájl még nem készült el — előbb `--block {block} "
                f"--recover`; ha a szolgáltató szerint a job nem adott eredményt, a fájl "
                f"j{unfinished.group(1)}_megszakadt_K.partial.json néven megőrzendő"
            )
        else:
            raise AnalysisError(
                f"a(z) {name} nem szabályos nevű sorozatfájl: a sorozatba csak a j1.json … "
                f"j{planned}.json számít; megőrzött kísérlet neve jN_onellenorzes_K.json vagy "
                "jN_megszakadt_K.partial.json lehet"
            )
    return sorted(numbers), preserved


def load_series(data_dir: Path) -> list[dict[str, Any]]:
    """A sorozat blokkjai (``j1.json`` …) időrendben — csak érvényes, egyszer számolt blokkok.

    Raises:
        AnalysisError: Ha a sorozat hézagos; ha egy fájl neve szabálytalan (:func:`series_files`);
            ha egy blokk nem az a sorozatblokk, más protokollal készült, az önellenőrzése nem
            sikerült (terv 6.: nincs érvényes adata), a jobja egy másik blokké is, vagy a jobok
            nem időrendben követik egymást.
    """
    numbers, _ = series_files(data_dir, int(PROTOCOL["series_blocks"]))
    missing = [f"J{i}" for i in range(1, max(numbers, default=0) + 1) if i not in numbers]
    if missing:
        raise AnalysisError(f"a sorozat hézagos: hiányzik {', '.join(missing)}")
    blocks = [load_block(data_dir, f"j{i}") for i in numbers]
    fingerprint = protocol_fingerprint(PROTOCOL)
    jobs: dict[str, str] = {}
    previous: tuple[str, dt.datetime] | None = None
    for number, block in zip(numbers, blocks, strict=True):
        label = f"J{number}"
        if block.get("block") != label or block.get("kind") != "confirmatory":
            raise AnalysisError(f"a(z) j{number}.json nem a {label} sorozatblokk")
        if block.get("protocol_fingerprint") != fingerprint:
            raise AnalysisError(
                f"a(z) {label} blokk más protokollal készült — nem elemezhető a sorozattal"
            )
        if (block["evaluation"].get("self_check") or {}).get("passed") is not True:
            raise AnalysisError(
                f"a(z) {label} blokk önellenőrzése nem sikerült: a terv 6. pontja szerint nincs "
                f"érvényes adata — a fájlt más néven kell megőrizni "
                f"(j{number}_onellenorzes_K.json), és a blokkot meg kell ismételni"
            )
        job = block.get("job")
        job_id = job.get("job_id") if isinstance(job, dict) else None
        if not isinstance(job_id, str) or not job_id:
            raise AnalysisError(f"a(z) {label} blokk jobjának azonosítója (job.job_id) hiányzik")
        if job_id in jobs:
            raise AnalysisError(
                f"a(z) {jobs[job_id]} és a(z) {label} blokk ugyanabból a jobból származik "
                f"({job_id}) — egy job csak egy blokk lehet"
            )
        jobs[job_id] = label
        created = (job.get("timestamps") or {}).get("created") if isinstance(job, dict) else None
        try:
            moment = _utc(created)
        except (TypeError, ValueError) as exc:
            raise AnalysisError(
                f"a(z) {label} blokk jobjának létrehozási ideje (job.timestamps.created) "
                f"hiányzik vagy hibás ({created!r})"
            ) from exc
        if previous is not None and moment <= previous[1]:
            raise AnalysisError(
                f"a sorozat időrendje sérül: a(z) {label} jobja ({created}) nem későbbi a(z) "
                f"{previous[0]} jobjánál"
            )
        previous = (label, moment)
    return blocks


def load_series_end(data_dir: Path, series: list[dict[str, Any]]) -> dict[str, Any] | None:
    """A sorozat lezárásának nyilatkozata (``SERIES_ENDED.json``), ha van (terv 7/6).

    A tervezettnél rövidebb sorozat csak akkor kap ítéletet, ha a végét kimondták, mégpedig a
    felsorolt, az eredménytől független külső okok egyikével (:data:`END_REASONS`), és a
    nyilatkozat pontosan az utolsó mentett blokkra szól — utána a sorozat nem folytatható. A
    nyilatkozat nem kelhet az utolsó blokk jobja előtt, és a határnapra hivatkozó lezárás
    (``end_date_reached``) nem kelhet a határnap (:data:`SERIES_END_DATE`) előtt.

    Raises:
        AnalysisError: Ha a nyilatkozat hiányos, az oka nincs a felsoroltak között, az ideje
            hibás, korábbi az utolsó blokk jobjánál vagy (határnapos lezárásnál) a határnapnál,
            vagy nem az utolsó mentett blokkot nevezi meg.
    """
    path = data_dir / SERIES_END_FILE
    if not path.is_file():
        return None
    declaration = _read_json_object(path)
    for field in ("declared_utc", "last_block", "reason", "description"):
        value = declaration.get(field)
        if not isinstance(value, str) or not value.strip():
            raise AnalysisError(
                f"a {SERIES_END_FILE} hiányos: a(z) {field} mező szöveg kell legyen"
            )
    if declaration["reason"] not in END_REASONS:
        raise AnalysisError(
            f"a {SERIES_END_FILE} oka ({declaration['reason']!r}) nincs a megengedett külső okok "
            f"között ({', '.join(END_REASONS)})"
        )
    try:
        declared = _utc(declaration["declared_utc"])
    except ValueError as exc:
        raise AnalysisError(
            f"a {SERIES_END_FILE} declared_utc mezője nem időpont ({declaration['declared_utc']!r})"
        ) from exc
    last = str(series[-1]["block"]) if series else None
    if declaration["last_block"] != last:
        raise AnalysisError(
            f"a {SERIES_END_FILE} a(z) {declaration['last_block']!r} blokkra szól, de az utolsó "
            f"mentett blokk {last!r} — lezárt sorozat nem folytatható"
        )
    if series and declared <= _utc(series[-1]["job"]["timestamps"]["created"]):
        raise AnalysisError(
            f"a {SERIES_END_FILE} kelte ({declaration['declared_utc']}) nem későbbi a(z) {last} "
            "blokk jobjánál — a lezárás a sorozat végét mondja ki, utána blokk nem futhat"
        )
    end_date = _utc(f"{SERIES_END_DATE}T00:00:00Z")
    if declaration["reason"] == "end_date_reached" and declared < end_date:
        raise AnalysisError(
            f"a {SERIES_END_FILE} a határnapra hivatkozik (end_date_reached), de a kelte "
            f"({declaration['declared_utc']}) korábbi a határnapnál ({SERIES_END_DATE}, terv 7/6)"
        )
    return declaration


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
        "evaluation_reproduced": True,  # szintén a betöltés (check_evaluation)
        "job_id": job.get("job_id"),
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


COMPARATORS = ("MK", "MKa", ana.IDEAL_MODEL)
"""A H12 modelljével párosan összevetett modellek (F2): a közölt adatos kettő és az ideális."""


def describe_pilot(pilot: dict[str, Any]) -> dict[str, Any]:
    """A pilot leíró eredményei (a próbában nem szerepel; terv 5.5)."""
    model = str(PROTOCOL["h12_model"])
    delta, confidence = float(PROTOCOL["delta_mha"]), float(PROTOCOL["equivalence_confidence"])
    derived = ana.add_derived_models([pilot], reference=None)  # hozzáadja az MS-ideálist
    return {
        "block": str(pilot["block"]),
        "protocol_fingerprint": pilot.get("protocol_fingerprint"),
        "integrity": integrity(pilot),
        "execution_order": ana.execution_order([pilot])[0],
        "delta_mha": derived[0]["evaluation"]["delta_mha"],
        "F1_readout": ana.readout_comparison([pilot]),
        "F2_paired_contrast": ana.paired_contrast(
            derived, model=model, others=COMPARATORS, confidence=confidence
        ),
        "F3_error_budget": ana.error_budget([pilot]),
        "F4_calibration_homogeneity": ana.calibration_homogeneity([pilot]),
        "F5_mirror_and_coherence": ana.mirror_and_coherence([pilot]),
        "F6_variance": ana.variance_decomposition([pilot], model=model, delta=delta),
        "F7_bridge": ana.bridge_comparison(pilot),
    }


def analyze_directory(
    data_dir: Path, *, allow_other_protocol_pilot: bool = False
) -> dict[str, Any]:
    """A könyvtár teljes elemzése: a pilot leírása és a sorozat (H12, megállás, F1–F8).

    Args:
        data_dir: A blokkfájlok könyvtára.
        allow_other_protocol_pilot: A pilot a befagyasztás **előtt** készült, a protokollja
            eltérhet a véglegestől (terv 8.4) — ekkor is leírható, és az előrejelzése marad az
            MS-fix rögzített viszonyítási alapja (geometriánként; a pilot és a sorozat
            mérőáramkörei azonosak, mert a 8.4 a mérő kódot nem változtatta meg).

    Raises:
        AnalysisError: Bármely sértett feltételnél — és akkor is, ha egy fájl hibás szerkezetű
            (a hívó ilyenkor sem kap nyers programhibát).
    """
    try:
        return _analyze(data_dir, allow_other_protocol_pilot=allow_other_protocol_pilot)
    except AnalysisError:
        raise
    except (OSError, *_STRUCTURE_ERRORS) as exc:
        raise AnalysisError(
            f"a(z) {data_dir} adatai hibás szerkezetűek: {type(exc).__name__}: {exc}"
        ) from exc


def _analyze(data_dir: Path, *, allow_other_protocol_pilot: bool) -> dict[str, Any]:
    delta, confidence = float(PROTOCOL["delta_mha"]), float(PROTOCOL["equivalence_confidence"])
    planned, model = int(PROTOCOL["series_blocks"]), str(PROTOCOL["h12_model"])
    after, minimum = int(PROTOCOL["interim_after_block"]), int(PROTOCOL["h12_min_blocks"])
    bonds = [float(b) for b in PROTOCOL["bonds"]]
    alternative = next(name for name in ana.MODEL_MATRIX if name != model)
    fingerprint = protocol_fingerprint(PROTOCOL)

    pilot = load_block(data_dir, "p0") if (data_dir / "p0.json").is_file() else None
    same_protocol = pilot is not None and pilot.get("protocol_fingerprint") == fingerprint
    if pilot is not None and not same_protocol and not allow_other_protocol_pilot:
        raise AnalysisError("a pilot más protokollal készült (allow_other_protocol_pilot nélkül)")

    series = load_series(data_dir)
    _, preserved = series_files(data_dir, planned)
    pilot_job = (pilot.get("job") or {}).get("job_id") if pilot is not None else None
    for block in series:
        if pilot_job is not None and block["job"]["job_id"] == pilot_job:
            raise AnalysisError(
                f"a(z) {block['block']} blokk a pilot jobjából származik ({pilot_job}) — a pilot "
                "soha nem része a sorozatnak"
            )
    declaration = load_series_end(data_dir, series)
    ended = declaration is not None
    reference = pilot["forecast_data"] if pilot is not None else None
    blocks = ana.add_derived_models(series, reference=reference)
    for original, derived in zip(series, blocks, strict=True):
        derived["job"] = original.get("job")
    look = (
        ana.interim_look(
            blocks,
            model=model,
            after=after,
            planned=planned,
            delta=delta,
            confidence=confidence,
            ucl_level=float(PROTOCOL["interim_ucl_level"]),
            bonds=bonds,
        )
        if len(blocks) >= after
        else None
    )
    stopped = bool(look is not None and look["stop"])
    ages = load_ages(data_dir, series)
    descriptive = {
        "F1_readout": ana.readout_comparison(blocks),
        "F2_model_ladder": ana.model_ladder(blocks, delta=delta, confidence=confidence),
        "F2_paired_contrast": ana.paired_contrast(
            blocks, model=model, others=COMPARATORS, confidence=confidence
        ),
        "F3_error_budget": ana.error_budget(blocks),
        "F4_calibration_validity": ana.calibration_validity(blocks),
        "F4_calibration_homogeneity": ana.calibration_homogeneity(blocks),
        "F4_span_stratification": ana.span_stratification(
            blocks, model=model, delta=delta, confidence=confidence
        ),
        "F5_mirror_and_coherence": ana.mirror_and_coherence(blocks) if blocks else None,
        "F6_variance": ana.variance_decomposition(blocks, model=model, delta=delta),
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
            "h12_min_blocks": minimum,
            "interim_ucl_level": float(PROTOCOL["interim_ucl_level"]),
            "bonds": bonds,
            "series_end_reasons": list(END_REASONS),
            "series_end_date": SERIES_END_DATE,
        },
        "pilot": describe_pilot(pilot) if pilot is not None else None,
        "series": {
            "blocks": [str(b["block"]) for b in blocks],
            "preserved_attempts": preserved,
            "ended": declaration,
            "integrity": [integrity(b) for b in series],
            "h12": ana.h12(
                blocks,
                model=model,
                delta=delta,
                confidence=confidence,
                planned=planned,
                minimum=minimum,
                stopped=stopped,
                ended=ended,
                bonds=bonds,
            ),
            "interim_look": look,
            "sensitivity": ana.sensitivity(
                blocks,
                model=model,
                alternative=alternative,
                delta=delta,
                planned=planned,
                confidence=confidence,
                minimum=minimum,
                stopped=stopped,
                ended=ended,
                bonds=bonds,
            ),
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
    if series["h12"]["stopped_by_interim_look"]:
        print(
            "FIGYELEM: a közbenső pillantás megállította a sorozatot — a H12 ítélete "
            "„nem igazolható” (terv 7/3); a további blokkok csak kiegészítők",
            file=sys.stderr,
        )
    count, planned = len(series["blocks"]), result["protocol"]["series_blocks"]
    if series["h12"]["decision"] == "in_progress":
        print(
            f"FIGYELEM: a sorozat folyamatban van ({count} blokk a tervezett {planned}-ből, "
            "lezárási nyilatkozat nélkül) — a H12-nek még nincs ítélete, ez nem a végleges "
            "elemzés",
            file=sys.stderr,
        )
    elif not series["h12"]["complete"]:
        print(
            f"FIGYELEM: a sorozatot {count} blokk után lezárták a tervezett {planned} helyett "
            f"({series['ended']['reason']}) — terv 7/6",
            file=sys.stderr,
        )
    other = series["sensitivity"]["alternative_model"]
    if not other["concordant"]:
        print(
            "FIGYELEM: az eredmény függ a kalibráló készlet megválasztásától — "
            f"{other['primary_model']}: {other['primary_decision']}, {other['model']}: "
            f"{other['h12']['decision']}; a H12 ítélete az előbbi (terv 8.1), az utóbbi leíró",
            file=sys.stderr,
        )
    text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.out is not None:
        args.out.write_text(text, encoding="utf-8", newline="\n")
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
