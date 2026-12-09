"""Fázis 12: a sorozat elemzése — a H12, a megállási szabály és az F1–F8 leíró eredmények.

A ``phase_12.md`` 6–8. fejezetének szabályai kódban, **a sorozat előtt megírva** és szintetikus
adaton tesztelve (K6, AC-12.3). A bemenet a blokkfájlok tartalma (``evaluation`` a
:func:`vqebd.heron_jit.evaluate_block`-ból), blokkonként a hozzá tartozó előrejelzés-fájllal
(``forecast_data``). A modul csak számol: fájlt nem olvas és nem ír
(``scripts/analyze_heron_jit.py``).

- :func:`h12` — a megerősítő kérdés a 8.1 szabálya szerint (a Fázis 11 H1-e: TOST, geometriánként
  90%-os t-intervallum a ±δ sávban; mind → egyenértékű, kétharmad → részben);
- :func:`interim_look` — az egyetlen közbenső pillantás a 10. blokk után, **csak a szórásra**;
- :func:`add_derived_models` — a több blokkból számolható modellek (naiv jóslatok, MS-k, MS-fix);
- :func:`readout_comparison` (F1), :func:`model_ladder` (F2), :func:`error_budget` (F3),
  :func:`calibration_validity` (F4), :func:`mirror_and_coherence` (F5),
  :func:`variance_decomposition` (F6), :func:`bridge_comparison` (F7),
  :func:`fresh_calibration_subset` (F8), :func:`execution_order` (a job belső sorrendje).

Szerző: Kormos Attila · Megvalósítás MI-eszközzel: Claude (Anthropic) — MIT licenc
"""

from __future__ import annotations

import copy
import datetime as dt
import math
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
from scipy import stats

from vqebd import heron_jit as jit
from vqebd.heron_analysis import AnalysisError, TostResult, decide_h1, tost_equivalence

__all__ = [
    "MODEL_MATRIX",
    "AnalysisError",
    "add_derived_models",
    "bridge_comparison",
    "calibration_validity",
    "error_budget",
    "execution_order",
    "fresh_calibration_subset",
    "h12",
    "interim_look",
    "lag_one_autocorrelation",
    "mirror_and_coherence",
    "model_ladder",
    "readout_comparison",
    "shot_noise_mha",
    "variance_decomposition",
]

MODEL_MATRIX: dict[str, str] = {"MS-előtte": "before", "MS-együtt": "pooled"}
"""A saját kalibrációs modellek mátrixa a blokk ``readout_matrices`` táblájában."""

Block = Mapping[str, Any]


def _delta(block: Block, model: str) -> Mapping[str, float]:
    table: Mapping[str, float] = block["evaluation"]["delta_mha"].get(model, {})
    return table


def _geometries(blocks: Sequence[Block], model: str) -> list[str]:
    seen: dict[str, None] = {}
    for block in blocks:
        for bond in _delta(block, model):
            seen.setdefault(bond, None)
    return list(seen)


def _describe(values: Sequence[float], *, delta: float, confidence: float) -> dict[str, Any]:
    """Egy eltérés-sorozat leírása: átlag, intervallum, szórás, RMSE, a sávon belüli arány."""
    data = np.asarray(values, dtype=float)
    n = int(data.size)
    out: dict[str, Any] = {
        "n": n,
        "mean": float(data.mean()) if n else None,
        "sd": None,
        "se": None,
        "ci_low": None,
        "ci_high": None,
        "equivalent": None,
        "rmse": float(math.sqrt(float(np.mean(data**2)))) if n else None,
        "share_within_delta": float(np.mean(np.abs(data) <= delta)) if n else None,
        "max_abs": float(np.max(np.abs(data))) if n else None,
    }
    if n >= 2:
        tost = tost_equivalence(list(data), delta=delta, confidence=confidence)
        out.update(
            sd=float(data.std(ddof=1)),
            se=tost.se,
            ci_low=tost.ci_low,
            ci_high=tost.ci_high,
            equivalent=tost.equivalent,
        )
    return out


def _decision(per_geometry: Mapping[str, Mapping[str, Any]], delta: float) -> str:
    results = {
        bond: TostResult(
            n=int(g["n"]),
            mean=float(g["mean"]),
            se=float(g["se"]),
            ci_low=float(g["ci_low"]),
            ci_high=float(g["ci_high"]),
            delta=delta,
            equivalent=bool(g["equivalent"]),
        )
        for bond, g in per_geometry.items()
    }
    return decide_h1(results)


# --- H12 és a megállási szabály -----------------------------------------------------------------


def h12(
    blocks: Sequence[Block],
    *,
    model: str,
    delta: float,
    planned: int,
    confidence: float = 0.90,
    minimum: int = 16,
) -> dict[str, Any]:
    """A megerősítő kérdés a terv 8.1 szabálya szerint, betű szerint.

    Geometriánként ``Δ = ⟨gép_nyers − modell⟩`` a sorozat blokkjain, 90%-os t-intervallummal.
    ``equivalent``: mindhárom intervallum a nyílt ``(−δ, +δ)`` sávban; ``partial``: a geometriák
    kétharmadán; ``rejected``: egyébként. A tervezettnél több blokk nem számít bele; a
    tervezettnél rövidebb sorozat csak ``minimum`` blokktól értékelhető (terv 7/6), különben
    ``not_evaluable`` — a leíró számok ekkor is szerepelnek.
    """
    used = list(blocks)[:planned]
    geometries = {
        bond: _describe(
            [float(_delta(b, model)[bond]) for b in used if bond in _delta(b, model)],
            delta=delta,
            confidence=confidence,
        )
        for bond in _geometries(used, model)
    }
    complete = len(used) >= planned
    evaluable = bool(geometries) and (complete or len(used) >= minimum)
    return {
        "model": model,
        "delta_mha": delta,
        "confidence": confidence,
        "planned_blocks": planned,
        "blocks": [str(b["block"]) for b in used],
        "complete": complete,
        "evaluable": evaluable,
        "decision": _decision(geometries, delta) if evaluable else "not_evaluable",
        "geometries": geometries,
    }


def interim_look(
    blocks: Sequence[Block],
    *,
    model: str,
    after: int = 10,
    planned: int = 24,
    delta: float = 3.0,
    confidence: float = 0.90,
    ucl_level: float = 0.80,
) -> dict[str, Any]:
    """Az egyetlen közbenső pillantás (terv 7.): megállás **csak a szórás** alapján.

    Geometriánként ``s`` az első ``after`` blokk eltéréseinek korrigált szórása, ``s_U`` a
    ``ucl_level`` szintű egyoldali felső határa. Megállás, ha bármelyik geometrián a végső
    intervallum fél szélessége ``s_U``-val számolva nagyobb ``delta``-nál. Az átlag és az előjel
    nem számít; a szabály „egyenértékű” ítéletet nem mondhat ki.

    Raises:
        AnalysisError: Ha még nincs meg az első ``after`` blokk.
    """
    if len(blocks) < after:
        raise AnalysisError(f"a közbenső pillantáshoz {after} blokk kell, eddig {len(blocks)} van")
    first = list(blocks)[:after]
    dof = after - 1
    factor = math.sqrt(dof / float(stats.chi2.ppf(1.0 - ucl_level, dof)))
    quantile = float(stats.t.ppf(0.5 + confidence / 2.0, planned - 1))
    critical_sd = delta * math.sqrt(planned) / (quantile * factor)
    geometries: dict[str, dict[str, Any]] = {}
    for bond in _geometries(first, model):
        values = np.array([float(_delta(b, model)[bond]) for b in first])
        sd = float(values.std(ddof=1))
        half = quantile * factor * sd / math.sqrt(planned)
        geometries[bond] = {
            "sd": sd,
            "sd_upper": factor * sd,
            "projected_half_width": half,
            "stop": bool(half > delta),
        }
    return {
        "model": model,
        "blocks": [str(b["block"]) for b in first],
        "planned_blocks": planned,
        "ucl_level": ucl_level,
        "ucl_factor": factor,
        "critical_sd": critical_sd,
        "stop": any(g["stop"] for g in geometries.values()),
        "geometries": geometries,
    }


# --- származtatott modellek (terv 5.3) ----------------------------------------------------------


def _distributions(forecast: Mapping[str, Any], bond: float) -> tuple[Any, Any]:
    circuits = forecast["circuits"]
    z_index, x_index = jit.h2_indices(circuits, bond)
    return (
        np.asarray(circuits[z_index]["pre_readout_distribution"], dtype=np.float64),
        np.asarray(circuits[x_index]["pre_readout_distribution"], dtype=np.float64),
    )


def _matrix(block: Block, key: str) -> Any:
    return np.asarray(block["evaluation"]["readout_matrices"][key], dtype=np.float64)


def _raw(block: Block) -> dict[str, float]:
    return {g: float(v["raw_mha"]) for g, v in block["evaluation"]["hardware"].items()}


def add_derived_models(
    blocks: Sequence[Block],
    *,
    reference: Mapping[str, Any] | None,
    matrix_key: str = "pooled",
) -> list[dict[str, Any]]:
    """A több blokkból számolható modellek hozzáadása (a bemenet nem módosul).

    - **N-előző, N-átlag** — naiv jóslat: a gép előző, illetve eddigi átlagos nyers hibája;
    - **MS-k** — a ``k`` blokkal korábbi saját mátrix a mostani blokk kiolvasás előtti
      eloszlásán (meddig érvényes egy saját kalibráció, F4);
    - **MS-fix** — a blokk saját mátrixa a ``reference`` előrejelzés rögzített kapu- és
      koherenciarészével (érzékenység a közölt kapuadatokra).

    Args:
        blocks: A sorozat blokkjai időrendben, ``forecast_data``-val.
        reference: A rögzített előrejelzés (a sorozat előtti pilot); ``None`` → nincs MS-fix.
        matrix_key: A saját mátrix a ``readout_matrices``-ből (``pooled`` vagy ``before``).
    """
    out = [copy.deepcopy(dict(b)) for b in blocks]
    for i, block in enumerate(out):
        evaluation = block["evaluation"]
        raw = _raw(block)
        extra: dict[str, dict[str, float]] = {}
        if i >= 1:
            history = [_raw(b) for b in out[:i]]
            naive = jit.naive_forecasts(history) or {}
            extra.update({name: dict(values) for name, values in naive.items()})
        forecast = block.get("forecast_data")
        if forecast is not None:
            for point in forecast["points"]:
                key = str(float(point["bond_length"]))
                dist_z, dist_x = _distributions(forecast, point["bond_length"])
                for k in range(1, i + 1):
                    older = _matrix(out[i - k], matrix_key)
                    extra.setdefault(f"MS-{k}", {})[key] = jit.model_error_mha(
                        point, older, dist_z, dist_x
                    )
                if reference is not None:
                    ref_z, ref_x = _distributions(reference, point["bond_length"])
                    extra.setdefault("MS-fix", {})[key] = jit.model_error_mha(
                        point, _matrix(block, matrix_key), ref_z, ref_x
                    )
        for name, values in extra.items():
            evaluation["models_mha"][name] = values
            evaluation["delta_mha"][name] = {g: raw[g] - v for g, v in values.items() if g in raw}
    return out


def model_ladder(
    blocks: Sequence[Block], *, delta: float, confidence: float = 0.90
) -> dict[str, dict[str, dict[str, Any]]]:
    """A modell-létra (F2): minden modellre és geometriára a gép − modell eltérés leírása."""
    models: dict[str, None] = {}
    for block in blocks:
        for name in block["evaluation"]["delta_mha"]:
            models.setdefault(name, None)
    return {
        name: {
            bond: _describe(
                [float(_delta(b, name)[bond]) for b in blocks if bond in _delta(b, name)],
                delta=delta,
                confidence=confidence,
            )
            for bond in _geometries(blocks, name)
        }
        for name in models
    }


# --- kiolvasás: saját ↔ közölt (F1) és a kalibráció érvényessége (F4) ---------------------------


def readout_comparison(blocks: Sequence[Block]) -> list[dict[str, Any]]:
    """F1: blokkonként és qubitenként a saját és a közölt kiolvasási hiba, irányonként.

    ``p10`` = 0 előkészítve, 1 mérve; ``p01`` = 1 előkészítve, 0 mérve. A saját érték a blokk
    mindkét kalibrációjából (``before``, ``after``) szerepel.
    """
    rows: list[dict[str, Any]] = []
    for block in blocks:
        forecast = block["forecast_data"]
        before = jit.single_qubit_errors(_matrix(block, "before"))
        after = jit.single_qubit_errors(_matrix(block, "after"))
        for logical, physical in enumerate(forecast["logical_to_physical"]):
            published = forecast["calibration"]["qubits"][str(int(physical))]
            rows.append(
                {
                    "block": str(block["block"]),
                    "physical_qubit": int(physical),
                    "own_p10": before[logical][0],
                    "own_p01": before[logical][1],
                    "own_after_p10": after[logical][0],
                    "own_after_p01": after[logical][1],
                    "published_p10": float(published["prob_meas1_prep0"]),
                    "published_p01": float(published["prob_meas0_prep1"]),
                    "published_symmetric": float(published["measure_error"]),
                    "published_calibrated": published.get("readout_calibrated"),
                }
            )
    return rows


def _readout_change_pp(first: Any, second: Any) -> float:
    """Két mátrix négy irányonkénti hibájának átlagos abszolút eltérése, százalékpontban."""
    a = np.array(jit.single_qubit_errors(first)).ravel()
    b = np.array(jit.single_qubit_errors(second)).ravel()
    return float(np.mean(np.abs(a - b)) * 100.0)


def calibration_validity(blocks: Sequence[Block], *, matrix_key: str = "pooled") -> dict[str, Any]:
    """F4: a saját kiolvasási mátrix változása a jobon belül és a blokkok távolsága szerint.

    ``by_lag[k]``: az összes ``k`` blokk távolságú pár száma, a mátrix átlagos változása
    (százalékpont), és — ha az MS-k modellek ki vannak számolva — az eltérésük a géptől.
    """
    within = [
        {
            "block": str(b["block"]),
            "readout_change_pp": _readout_change_pp(_matrix(b, "before"), _matrix(b, "after")),
        }
        for b in blocks
    ]
    by_lag: dict[str, dict[str, Any]] = {}
    for k in range(1, len(blocks)):
        pairs = [(blocks[i - k], blocks[i]) for i in range(k, len(blocks))]
        changes = [
            _readout_change_pp(_matrix(a, matrix_key), _matrix(b, matrix_key)) for a, b in pairs
        ]
        entry: dict[str, Any] = {"pairs": len(pairs), "readout_change_pp": float(np.mean(changes))}
        name = f"MS-{k}"
        deltas: dict[str, list[float]] = {}
        for _, later in pairs:
            for bond, value in _delta(later, name).items():
                deltas.setdefault(bond, []).append(float(value))
        if deltas:
            entry["delta_mha"] = {
                bond: {
                    "n": len(v),
                    "mean": float(np.mean(v)),
                    "rmse": float(math.sqrt(float(np.mean(np.square(v))))),
                }
                for bond, v in deltas.items()
            }
        by_lag[str(k)] = entry
    return {"within_job": within, "by_lag": by_lag}


# --- szórás-felbontás (F6) ----------------------------------------------------------------------


def shot_noise_mha(
    labels: Sequence[str],
    coeffs: Sequence[float],
    dist_z: Any,
    dist_x: Any,
    *,
    shots_z: int,
    shots_x: int,
) -> float:
    """A bitstringekből számolt energia lövészajának szórása (mHa), a multinomiális képletből.

    Bázisonként az energia a kimenetek ``f(b) = Σ c_t · (±1)`` függvényének átlaga, ezért
    ``Var = (E[f²] − E[f]²) / lövés``; a két bázis mérése független.
    """
    variance = 0.0
    for basis, dist, shots in (("Z", dist_z, shots_z), ("X", dist_x, shots_x)):
        weights = np.zeros(4, dtype=np.float64)
        for label, coeff in zip(labels, coeffs, strict=True):
            letters = set(label) - {"I"}
            if letters != {basis}:
                continue
            support = [i for i, letter in enumerate(reversed(label)) if letter != "I"]
            for index in range(4):
                parity = sum((index >> i) & 1 for i in support) % 2
                weights[index] += float(coeff) * (-1.0 if parity else 1.0)
        probabilities = np.asarray(dist, dtype=np.float64)
        mean = float(probabilities @ weights)
        variance += (float(probabilities @ weights**2) - mean**2) / shots
    return float(math.sqrt(max(variance, 0.0)) * 1e3)


def lag_one_autocorrelation(values: Sequence[float]) -> float | None:
    """Az elsőrendű autokorreláció; ``None``, ha nem számolható (kevés pont vagy nulla szórás)."""
    data = np.asarray(values, dtype=float)
    if data.size < 3:
        return None
    centered = data - data.mean()
    denominator = float(centered @ centered)
    if denominator <= 0.0:
        return None
    return float(centered[:-1] @ centered[1:] / denominator)


def _calibration_noise_mha(
    block: Block, point: Mapping[str, Any], matrix_key: str, *, draws: int, seed: int
) -> float:
    """A modell kalibrációs zaja (mHa): a kalibráló gyakoriságok paraméteres újramintavételével."""
    forecast = block["forecast_data"]
    roles = ["cal_before"] if matrix_key == "before" else ["cal_before", "cal_after"]
    tables: dict[str, list[tuple[Any, int]]] = {}
    for entry, measured in zip(forecast["circuits"], block["circuits"], strict=True):
        if entry["role"] in roles:
            probabilities = jit.counts_to_distribution(measured["counts"])
            tables.setdefault(str(entry["role"]), []).append(
                (probabilities, int(measured["shots"]))
            )
    dist_z, dist_x = _distributions(forecast, point["bond_length"])
    rng = np.random.default_rng(seed)
    values: list[float] = []
    for _ in range(draws):
        totals = np.zeros((4, 4), dtype=np.float64)
        for sets in tables.values():
            for state, (probabilities, shots) in enumerate(sets):
                totals[:, state] += rng.multinomial(shots, probabilities)
        matrix = totals / totals.sum(axis=0)
        values.append(jit.model_error_mha(point, matrix, dist_z, dist_x))
    return float(np.std(values, ddof=1))


def variance_decomposition(
    blocks: Sequence[Block], *, model: str, draws: int = 200, seed: int = 20261209
) -> dict[str, dict[str, Any]]:
    """F6: a gép − modell eltérés szórásának felbontása geometriánként.

    ``sd_observed``: a blokkok közti szórás; ``shot_noise_sd``: a H₂-mérés lövészaja;
    ``calibration_noise_sd``: a saját mátrix mintavételi zaja a modellben; ``excess_sd``: ami
    ezeken felül marad (a blokkok közti valódi eltérés); ``autocorrelation``: elsőrendű.
    """
    matrix_key = MODEL_MATRIX.get(model, "before")
    out: dict[str, dict[str, Any]] = {}
    for bond in _geometries(blocks, model):
        deltas, shot_variances, calibration_variances = [], [], []
        for block in blocks:
            if bond not in _delta(block, model):
                continue
            deltas.append(float(_delta(block, model)[bond]))
            forecast = block["forecast_data"]
            point = next(p for p in forecast["points"] if str(float(p["bond_length"])) == bond)
            z_index, x_index = jit.h2_indices(forecast["circuits"], point["bond_length"])
            measured = block["circuits"]
            shot = shot_noise_mha(
                point["pauli_labels"],
                point["pauli_coeffs"],
                jit.counts_to_distribution(measured[z_index]["counts"]),
                jit.counts_to_distribution(measured[x_index]["counts"]),
                shots_z=int(measured[z_index]["shots"]),
                shots_x=int(measured[x_index]["shots"]),
            )
            shot_variances.append(shot**2)
            calibration = _calibration_noise_mha(block, point, matrix_key, draws=draws, seed=seed)
            calibration_variances.append(calibration**2)
        n = len(deltas)
        observed = float(np.std(deltas, ddof=1)) if n >= 2 else None
        shot_sd = float(math.sqrt(float(np.mean(shot_variances)))) if n else None
        calibration_sd = float(math.sqrt(float(np.mean(calibration_variances)))) if n else None
        excess = None
        if observed is not None and shot_sd is not None and calibration_sd is not None:
            excess = math.sqrt(max(0.0, observed**2 - shot_sd**2 - calibration_sd**2))
        out[bond] = {
            "n": n,
            "sd_observed": observed,
            "shot_noise_sd": shot_sd,
            "calibration_noise_sd": calibration_sd,
            "excess_sd": excess,
            "autocorrelation": lag_one_autocorrelation(deltas),
        }
    return out


# --- híd-mérés (F7) és a friss kalibrációjú blokkok (F8) ----------------------------------------


def bridge_comparison(pilot: Block) -> dict[str, dict[str, float]] | None:
    """F7: a Sampler-út és a Fázis 11 Estimator-útja geometriánként (csak a pilotban)."""
    bridge = pilot.get("bridge")
    if not bridge or not bridge.get("hardware_mha"):
        return None
    hardware = pilot["evaluation"]["hardware"]
    estimator = bridge["hardware_mha"]
    out: dict[str, dict[str, float]] = {}
    for bond, values in hardware.items():
        if bond not in estimator.get("raw", {}) or bond not in estimator.get("trex", {}):
            continue
        raw, trex = float(estimator["raw"][bond]), float(estimator["trex"][bond])
        out[bond] = {
            "sampler_raw": float(values["raw_mha"]),
            "estimator_raw": raw,
            "sampler_minus_estimator_raw": float(values["raw_mha"]) - raw,
            "own_mitigation": float(values["mitigated_mha"]),
            "trex": trex,
            "own_mitigation_minus_trex": float(values["mitigated_mha"]) - trex,
        }
    return out


def fresh_calibration_subset(
    blocks: Sequence[Block],
    ages: Mapping[str, float],
    *,
    model: str,
    delta: float,
    max_age_hours: float = 48.0,
    confidence: float = 0.90,
) -> dict[str, Any]:
    """F8: az eredmény a legfeljebb ``max_age_hours`` órás közölt kalibrációjú blokkokra (leíró)."""
    known = [b for b in blocks if str(b["block"]) in ages]
    fresh = [b for b in known if float(ages[str(b["block"])]) <= max_age_hours]
    return {
        "model": model,
        "max_age_hours": max_age_hours,
        "blocks": [str(b["block"]) for b in fresh],
        "unknown_age": [str(b["block"]) for b in blocks if str(b["block"]) not in ages],
        "geometries": {
            bond: _describe(
                [float(_delta(b, model)[bond]) for b in fresh if bond in _delta(b, model)],
                delta=delta,
                confidence=confidence,
            )
            for bond in _geometries(fresh, model)
        },
    }


# --- hibaköltségvetés (F3) ----------------------------------------------------------------------


def _mean(values: Sequence[float]) -> float:
    return float(np.mean(np.asarray(values, dtype=float)))


def error_budget(blocks: Sequence[Block], *, matrix_key: str = "pooled") -> dict[str, Any]:
    """F3: a nyers hiba felbontása kiolvasási és kapu-/koherenciarészre, blokkátlagban.

    A hardveren: kiolvasási rész = nyers − a saját mátrixszal enyhített; kapu- és koherenciarész
    = az enyhített hiba. A modellben: kiolvasási rész = a saját mátrixos modell − a kiolvasás
    nélküli; kapu- és koherenciarész = a kiolvasás nélküli modell. A ``*_gap`` a gép mínusz a
    modell megfelelő része (mHa); a két rés összege a gép − modell eltérés. A ``terms`` ugyanez
    Pauli-tagonként: a várható értékek és a rések az együtthatóval súlyozva (mHa).
    """
    out: dict[str, Any] = {}
    collected: dict[str, dict[str, list[float]]] = {}
    terms: dict[str, dict[str, dict[str, list[float]]]] = {}
    coefficients: dict[str, dict[str, float]] = {}
    for block in blocks:
        forecast = block["forecast_data"]
        matrix = _matrix(block, matrix_key)
        measured = block["circuits"]
        for point in forecast["points"]:
            key = str(float(point["bond_length"]))
            labels, coeffs = point["pauli_labels"], point["pauli_coeffs"]
            z_index, x_index = jit.h2_indices(forecast["circuits"], point["bond_length"])
            raw_z = jit.counts_to_distribution(measured[z_index]["counts"])
            raw_x = jit.counts_to_distribution(measured[x_index]["counts"])
            pre_z, pre_x = _distributions(forecast, point["bond_length"])
            pairs = {
                "hardware_raw": (raw_z, raw_x),
                "hardware_mitigated": (jit.mitigate(matrix, raw_z), jit.mitigate(matrix, raw_x)),
                "model_raw": (jit.apply_readout(matrix, pre_z), jit.apply_readout(matrix, pre_x)),
                "model_pre": (pre_z, pre_x),
            }
            energies = {
                name: jit.energy_error_mha(
                    jit.energy_from_distributions(labels, coeffs, dist_z, dist_x), point
                )
                for name, (dist_z, dist_x) in pairs.items()
            }
            bucket = collected.setdefault(key, {})
            for name, value in energies.items():
                bucket.setdefault(name, []).append(value)
            expectations = {
                name: jit.pauli_expectations(labels, dist_z, dist_x)
                for name, (dist_z, dist_x) in pairs.items()
            }
            for label, coeff in zip(labels, coeffs, strict=True):
                if set(label) == {"I"}:
                    continue
                coefficients.setdefault(key, {})[label] = float(coeff)
                slot = terms.setdefault(key, {}).setdefault(label, {})
                for name, values in expectations.items():
                    slot.setdefault(name, []).append(float(values[label]))
    for key, bucket in collected.items():
        raw, mitigated = _mean(bucket["hardware_raw"]), _mean(bucket["hardware_mitigated"])
        model_raw, model_pre = _mean(bucket["model_raw"]), _mean(bucket["model_pre"])
        per_term: dict[str, dict[str, float]] = {}
        for label, slot in terms.get(key, {}).items():
            coeff = coefficients[key][label]
            mean = {name: _mean(values) for name, values in slot.items()}
            hardware_readout = mean["hardware_raw"] - mean["hardware_mitigated"]
            model_readout = mean["model_raw"] - mean["model_pre"]
            per_term[label] = {
                "coefficient_ha": coeff,
                **mean,
                "readout_gap_mha": coeff * (hardware_readout - model_readout) * 1e3,
                "gate_gap_mha": coeff * (mean["hardware_mitigated"] - mean["model_pre"]) * 1e3,
            }
        out[key] = {
            "n": len(bucket["hardware_raw"]),
            "matrix": matrix_key,
            "energy_mha": {
                "hardware_raw": raw,
                "hardware_readout_part": raw - mitigated,
                "hardware_gate_part": mitigated,
                "model_raw": model_raw,
                "model_readout_part": model_raw - model_pre,
                "model_gate_part": model_pre,
                "readout_gap": (raw - mitigated) - (model_raw - model_pre),
                "gate_gap": mitigated - model_pre,
            },
            "terms": per_term,
        }
    return out


# --- tükör-áramkör és koherencia-próba (F5) -----------------------------------------------------


def mirror_and_coherence(blocks: Sequence[Block]) -> dict[str, Any]:
    """F5: a tükör-áramkör visszatérési hiánya és a koherencia-próba a modell mellett.

    A gép értékei a blokk saját mátrixával korrigáltak, a modellé a kiolvasás előttiek; a ``gap``
    a gép mínusz a modell. A koherencia-próba értékei logikai qubitenként szerepelnek.
    """
    mirrors = [b["evaluation"]["mirror"] for b in blocks]
    device = [1.0 - float(m["mitigated_return"]) for m in mirrors]
    model = [1.0 - float(m["model_return_pre_readout"]) for m in mirrors]
    out: dict[str, Any] = {
        "blocks": [str(b["block"]) for b in blocks],
        "mirror": {
            "device_deficit": _mean(device),
            "model_deficit": _mean(model),
            "gap": _mean(device) - _mean(model),
            "gap_sd": float(np.std(np.subtract(device, model), ddof=1))
            if len(blocks) > 1
            else None,
        },
    }
    for probe, quantity in (("echo", "p0"), ("t1", "p1")):
        rows = [b["evaluation"]["coherence"][probe] for b in blocks]
        measured = np.array([r[f"mitigated_{quantity}"] for r in rows], dtype=float)
        expected = np.array([r[f"model_{quantity}"] for r in rows], dtype=float)
        out[probe] = {
            "quantity": quantity,
            "device": [float(v) for v in measured.mean(axis=0)],
            "model": [float(v) for v in expected.mean(axis=0)],
            "gap": [float(v) for v in (measured - expected).mean(axis=0)],
        }
    return out


# --- a job belső sorrendje (terv 5.5, R1) -------------------------------------------------------

_DEFAULT_ROLES = [spec.role for spec in jit.block_plan(1)]


def _seconds(text: str) -> float:
    moment = dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=dt.UTC)
    return moment.timestamp()


def execution_order(blocks: Sequence[Block]) -> list[dict[str, Any]]:
    """Blokkonként: melyik végrehajtási szakaszban futott a kalibráció és a H₂-mérés.

    Az IBM dokumentációja szerint a jobon belüli sorrend nem garantált, és a lövések az
    áramkörök között összefésülve futnak. ``cal_before_shares_span_with_h2``: a 8192 lövéses
    kalibráció ugyanabban a szakaszban (a H₂-méréssel összefésülve) futott-e; ``None``, ha a
    szolgáltató nem adott szakaszadatot. A ``max_gap_…_s`` a két szerep szakaszai közti
    leghosszabb szünet másodpercben (közös szakasznál 0).
    """
    rows: list[dict[str, Any]] = []
    for block in blocks:
        spans = (block.get("job") or {}).get("execution_spans")
        row: dict[str, Any] = {
            "block": str(block["block"]),
            "spans": None if not spans else len(spans),
            "span_of_role": None,
            "cal_before_shares_span_with_h2": None,
            "cal_after_shares_span_with_h2": None,
            "max_gap_cal_before_to_h2_s": None,
            "max_gap_cal_after_to_h2_s": None,
        }
        if spans:
            circuits = block.get("circuits") or []
            roles = [str(c["role"]) for c in circuits if "role" in c] or _DEFAULT_ROLES
            of_role: dict[str, set[int]] = {}
            for number, span in enumerate(spans):
                for index in span["pub_indices"]:
                    of_role.setdefault(roles[int(index)], set()).add(number)
            row["span_of_role"] = {role: sorted(v) for role, v in of_role.items()}
            for role in ("cal_before", "cal_after"):
                mine, h2 = of_role.get(role, set()), of_role.get("h2", set())
                if not mine or not h2:
                    continue
                row[f"{role}_shares_span_with_h2"] = mine == h2
                gaps = [0.0]
                for a in mine:
                    for b in h2:
                        if a == b:
                            continue
                        first, second = sorted((spans[a], spans[b]), key=lambda s: s["start"])
                        gaps.append(_seconds(second["start"]) - _seconds(first["stop"]))
                row[f"max_gap_{role}_to_h2_s"] = max(gaps)
        rows.append(row)
    return rows
