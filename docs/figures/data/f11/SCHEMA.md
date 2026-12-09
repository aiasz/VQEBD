# Phase 11 data — field descriptions (written after the fact)

**Author:** Attila Kormos · **Implemented with an AI tool:** Claude (Anthropic) · **Data licence:** CC BY 4.0

Phase 11 was measured between 2026-11-02 and 2026-11-26 and released with `v1.1.0`. Its data files were **not
changed** for this description: [SHA256SUMS](SHA256SUMS) lists the digests of the released files, and the project's
tests check them. Machine-readable schema: [schema/block.schema.json](schema/block.schema.json). The test report (in
Hungarian) is [TR-F11_heron_modell.md](../../../testing/TR-F11_heron_modell.md); the Phase 12 data, with circuit-level
counts, is described in [../f12/README.md](../f12/README.md).

## What was measured

The two-qubit H₂ circuit on `ibm_kingston`, physical qubits `[1, 2]`, bond lengths 0.735, 1.5 and 2.0 Å. Each block
consists of **two Estimator jobs** of the same circuits: one without error mitigation (`raw`, resilience level 0) and
one with readout-twirling mitigation (`trex`, resilience level 1), 8192 shots per point. The Estimator returns
expectation values, so no bitstring counts exist for Phase 11. The model is a sampled simulation with the noise model
built from the **published** calibration.

Units: energies in hartree (`_ha`) or millihartree (`_mha`), times in seconds (`_s`), timestamps in UTC.

## Block file (`b0.json`, `c1.json` … `c9.json`)

| Field | Type | Description |
|---|---|---|
| `block` | string | `B0` (pilot), `C1` … `C8` (confirmatory), `C9` (supplementary, proposed by the author) |
| `kind` | string | `pilot`, `confirmatory` or `supplementary` |
| `vqebd_version` | string | version of the project code that ran the block |
| `protocol_fingerprint` | string | SHA-256 of the frozen protocol parameters (the same in every block; also in `FROZEN`) |
| `timestamp` | string | UTC time when the block file was written |
| `backend` | string | IBM Quantum backend name |
| `shots` | integer | shots per point and job |
| `physical_qubits` | [int, int] | the fixed physical qubit pair |
| `quota_before`, `quota_after` | object | QPU usage of the account before and after the block (seconds, rolling 28 days) |
| `calibration_before`, `calibration_after` | object | published calibration of the pair before and after the block: `last_update_date`, `captured_utc`, per qubit `t1_s`, `t2_s`, `readout_error`, `sx_error`, `x_error`, and `cz_errors` per direction |
| `hardware_mha` | object | energy error of the device vs. Full CI in mHa, per bond length: `raw` and `trex` |
| `model_mha` | object | energy error predicted by the model in mHa, per bond length: `readout` (with the published readout error) and `no_readout` |
| `runs` | array of 2 | the two jobs: `resilience_level` (0 = raw, 1 = TREX), `job_id`, `wall_time_s`, `quantum_seconds` (billed QPU time), `timestamps` (`created`, `running`, `finished`), `points`: per bond length `energy_ha` (total energy), `stds_ha` and `ensemble_standard_error_ha` (standard error reported by the Estimator) |

The pre-registered comparison of Phase 11 (H1) is `hardware_mha.raw − model_mha.readout`; the difference
`hardware_mha.trex − model_mha.no_readout` is reported as well. The evaluation is in `analysis.json`.

## Other files

| File | Content |
|---|---|
| `FROZEN` | fingerprint of the protocol frozen before the confirmatory blocks (Git tag `protocol-f11-frozen`) |
| `analysis.json` | output of `scripts/analyze_heron.py` (primary analysis and the pre-announced sensitivity analysis) |
| `calibration_age.json` | age of the published calibration at the start of each block (definition inside the file) |
| `explore_review.json` | exploratory numbers used when planning Phase 12 (not confirmatory) |
| `*.log` | console logs of the runs (`c6_megszakadt_1.log`: an interrupted first attempt of C6, kept on purpose) |

## Flat tables (CSV, UTF-8, LF line ends, written by `scripts/export_f12_tidy.py`)

| File | Columns |
|---|---|
| `f11_energies.csv` | `block`, `kind`, `bond_length_angstrom`, `category` (`hardware` / `model`), `name` (`raw`, `trex`, `readout`, `no_readout`), `value_mha` |
| `f11_runs.csv` | `block`, `resilience_level`, `job_id`, `quantum_seconds`, `running_utc`, `bond_length_angstrom`, `energy_ha`, `stds_ha`, `ensemble_standard_error_ha` |
| `f11_calibration.csv` | `block`, `source` (`published_before` / `published_after`), `physical_qubit`, `quantity`, `value`, `unit`, `snapshot_last_update_utc`, `readout_calibrated_utc` (empty in Phase 11) |
