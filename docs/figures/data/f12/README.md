# VQEBD Phase 12 — measurement data (`ibm_kingston`, H₂, own readout calibration)

**Author:** Attila Kormos · **Implemented with an AI tool:** Claude (Anthropic)
**Data licence:** CC BY 4.0 · **Software licence:** MIT · **Status:** pilot measured (2026-12-09); the series is planned from January 2027

This folder holds the raw and derived data of Phase 12 of the VQEBD project. It is written so that the data can be
understood and re-analysed **without the project code and without the Hungarian protocols**. Field-by-field
descriptions with units are in [SCHEMA.md](SCHEMA.md); the plan of the experiment (in Hungarian) is
[phase_12.md](../../../plan/phase_12.md). The Phase 11 data, described the same way, is in [../f11/](../f11/SCHEMA.md).

## What was measured

A two-qubit H₂ ground-state circuit (UCCSD ansatz at the classically optimised parameters) is run on the IBM Quantum
processor `ibm_kingston` (Heron r2), always on the same physical qubit pair `[1, 2]`, at three bond lengths
(0.735, 1.5 and 2.0 Å). The energy error of the device (relative to Full CI) is compared with the error predicted by a
noise model. Phase 11 used the readout error **published** by the provider; Phase 12 asks whether a readout
assignment matrix **measured by us in the same job** makes the model agree with the device within ±3.0 mHa.

Each block is **one Sampler job with 17 circuits** (98 304 shots, about 30 s of QPU time), with gate twirling,
measurement twirling and dynamical decoupling switched off:

| Circuits | Role (`role`) | Shots each | Purpose |
|---|---|---|---|
| 0–3 | `cal_before` | 8192 | the four computational basis states \|00⟩ … \|11⟩ → 4×4 readout assignment matrix |
| 4–9 | `h2` | 8192 | the H₂ circuit in the Z and in the X basis at each of the three bond lengths |
| 10 | `mirror` | 4096 | the 0.735 Å circuit followed by its inverse (gate-noise check) |
| 11–12 | `echo`, `t1` | 2048 | a spin-echo and a relaxation probe (coherence check) |
| 13–16 | `cal_after` | 2048 | the four basis states again |

**Order of execution.** The provider does not run the circuits of a job in the submitted order, and it interleaves the
shots of different circuits. In the pilot the `cal_before` circuits ran in the same execution span as the H₂ circuits
(interleaved shot by shot), and the `cal_after` circuits ran in an earlier span. The names "before" and "after"
therefore describe the position in the submitted job, not the time order; the measured execution spans are stored in
every block file (`job.execution_spans`).

## Files

| File | Content |
|---|---|
| `p0.json`, `j1.json` … | one block each: counts of all 17 circuits, both own readout matrices, the published calibration, job metadata, the fixed evaluation ([schema](schema/block.schema.json)) |
| `forecast/p0.json`, `forecast/j1.json` … | the model inputs of the block, **committed and pushed before the job was submitted**: the exact (noise-model) output distribution of every circuit before readout, the published calibration snapshot, the Hamiltonian ([schema](schema/forecast.schema.json)) |
| `p0_shots.npz`, `j1_shots.npz` … | per-shot outcomes (NumPy `.npz`): arrays `c00` … `c16`, shape `(shots, 1)`, `uint8`, value = `2·bit(q1) + bit(q0)` |
| `circuits/<sha256>.qasm3` | the executed circuits (transpiled to the device), OpenQASM 3, named by the SHA-256 of their text; blocks refer to them by that digest. From the series on, a QPY copy (`.qpy`) is stored as well |
| `circuits/MANIFEST.json` | the frozen circuits of the series: which digest belongs to which circuit slot, taken from the pilot. A series block is only run if every circuit it builds is byte-identical to the pilot's |
| `jN_megszakadt_K.partial.json`, `jN_onellenorzes_K.json` (+ `_shots.npz`) | only if it happened: a preserved earlier attempt of block *N* — a job that gave no result, or a block whose self-check failed — see [SCHEMA.md](SCHEMA.md), "Other files" |
| `p0.log`, `j1.log` … | console log of the run |
| `f12_counts.csv`, `f12_energies.csv`, `f12_calibration.csv`, `f12_hamiltonian.csv` | flat (tidy) tables of the same data, written by `scripts/export_f12_tidy.py` |
| `schema/*.schema.json`, `SCHEMA.md` | machine-readable schema and field descriptions |
| `FROZEN` (from the freeze on) | fingerprint of the frozen protocol; series blocks are only run with it |
| `analysis.json` (after the series) | output of `scripts/analyze_heron_jit.py` |
| `SERIES_ENDED.json` | only if the series ended before 24 blocks: the written declaration of the external reason — see [SCHEMA.md](SCHEMA.md), "Other files" |

## Conventions (needed to recompute anything)

- **Bit order.** Classical bit *i* holds logical qubit *i*. In a bitstring the **left** character is logical qubit 1,
  the right character is logical qubit 0; the outcome index is `2·bit(q1) + bit(q0)`. Pauli labels use the same order
  (`"ZI"` acts on qubit 1). `logical_to_physical` gives the physical qubit of each logical qubit.
- **Readout matrix.** `A[measured][prepared]`, column-stochastic; a measured distribution is `A · ideal`.
- **Energy.** Electronic energy = Σ coefficient × ⟨Pauli term⟩; the Z-type terms come from the Z-basis circuit, `XX`
  from the X-basis circuit, `II` is 1. Total energy = electronic energy + `energy_offset_ha`. The reported error is
  `(total − full_ci_ha) × 1000`, in millihartree (mHa).
- **Difference.** `delta_mha` = raw device error − model error. Equivalence margin: ±3.0 mHa.
- **Times** are UTC (ISO 8601). The `start`/`stop` of `job.execution_spans` are UTC as well, but written without a time-zone marker.

## Recomputing the raw energy from the CSV files

```python
import csv
from collections import defaultdict

ham = defaultdict(list)
for r in csv.DictReader(open("f12_hamiltonian.csv", encoding="utf-8")):
    ham[r["bond_length_angstrom"]].append(r)
counts = defaultdict(dict)
for r in csv.DictReader(open("f12_counts.csv", encoding="utf-8")):
    if r["role"] == "h2":
        counts[r["block"], r["bond_length_angstrom"], r["basis"]][r["bitstring"]] = int(r["count"])


def raw_error_mha(block, bond):
    energy = 0.0
    for term in ham[bond]:
        label, coeff = term["pauli_label"], float(term["coefficient_ha"])
        letters = set(label) - {"I"}
        if not letters:
            energy += coeff
            continue
        table = counts[block, bond, "Z" if letters == {"Z"} else "X"]
        shots = sum(table.values())
        value = sum(
            (-1) ** sum(int(b) for b, p in zip(bits, label) if p != "I") * n / shots
            for bits, n in table.items()
        )
        energy += coeff * value
    first = ham[bond][0]
    return (energy + float(first["energy_offset_ha"]) - float(first["full_ci_ha"])) * 1000


print(raw_error_mha("P0", "0.735"))  # 27.7297… mHa
```

## Integrity

- Every block records the SHA-256 of its forecast file and the Git commit that contained it; the commit time precedes
  the `created` time of the job. The analysis refuses a forecast file whose digest no longer matches.
- The pilot (`P0`) is **not** part of the confirmatory test; it was run before the protocol was frozen.
- The number of blocks is fixed (24). An unfinished series has no verdict (`in_progress`); if the rule applied after
  block 10 stops the series, the verdict is `not_demonstrable` whatever later blocks show.
- No block is excluded: every block whose job ran and whose data was saved is part of the results. A job whose result did not reach the runner is **not** measured again: the block is completed from the finished job (`recovered` in the block file). The only repeated blocks are those whose job gave no result at the provider or whose self-check failed (a coding or assignment error, not a property of the device); their files are preserved and named in `previous_attempts`.
- From the series on every block records what actually ran: the real Sampler options, the backend's default repetition delay, the software versions and the code commit (`execution_settings`, `software`), and enough of the published calibration to rebuild the noise model of the pair (`instructions` in the calibration snapshot).

## How to cite

Until the dataset has its own DOI (planned with release `v1.2.0`), cite the software record: Kormos, A.: *VQEBD*,
Zenodo, concept DOI [10.5281/zenodo.23886002](https://doi.org/10.5281/zenodo.23886002).
