# Phase 12 data — field descriptions

**Author:** Attila Kormos · **Implemented with an AI tool:** Claude (Anthropic) · **Data licence:** CC BY 4.0

Machine-readable schemas: [schema/block.schema.json](schema/block.schema.json) and
[schema/forecast.schema.json](schema/forecast.schema.json) (JSON Schema 2020-12). Overview and conventions:
[README.md](README.md). Units: energies in hartree (`_ha`) or millihartree (`_mha`), times in seconds (`_s`),
timestamps in UTC, probabilities as fractions between 0 and 1, bond lengths in ångström.

## Model names

| Name in the files | Meaning |
|---|---|
| `MS-előtte` | model with **our own** 4×4 readout matrix from the 8192-shot calibration circuits (`cal_before`) of the same job |
| `MS-együtt` | model with our own matrix from the pooled counts of both calibration sets (`cal_before` + `cal_after`) |
| `MSf` | as `MS-előtte`, but the matrix is forced into a product of two single-qubit matrices (no correlated readout error) |
| `MK` | model with the **published** symmetric readout error of each qubit (as in Phase 11) |
| `MKa` | model with the published asymmetric readout errors (`prob_meas1_prep0`, `prob_meas0_prep1`) |
| `no_readout` | model with gate and coherence noise only, no readout error |
| `N-előző`, `N-átlag` | naive forecasts: the raw device error of the previous block, or the mean of all earlier blocks |
| `MS-1`, `MS-2`, … | the own matrix measured *k* blocks earlier applied to the current block (computed in the analysis) |
| `MS-fix` | own matrix of the block with the gate/coherence part fixed to the pilot's forecast (computed in the analysis) |

In every model the gate and coherence part is an exact density-matrix simulation with the noise model built from the
published calibration (`NoiseModel.from_backend(..., readout_error=False)`); the readout matrix is applied to the
resulting distribution.

## Block file (`p0.json`, `jN.json`)

| Field | Type | Description |
|---|---|---|
| `schema_version` | integer | version of this file format (currently 1) |
| `block` | string | block name: `P0` (pilot) or `J1` … `J24` (series) |
| `kind` | string | `pilot` or `confirmatory` (a series block; only these enter the confirmatory test) |
| `vqebd_version` | string | version of the project code that ran the block |
| `protocol_fingerprint` | string | SHA-256 of the protocol parameters (shots, delays, qubits, seed, decision rule …) |
| `timestamp` | string | UTC time when the block file was written, right after the job. In a recovered block (see `recovered`): the submission time, because the file was written later (`recovery_utc`) |
| `backend` | string | IBM Quantum backend name |
| `seed` | integer | seed of the classical preparation and of the transpiler |
| `physical_qubits` | [int, int] | the fixed physical qubit pair of the protocol |
| `logical_to_physical` | [int, int] | physical qubit of logical qubit 0 and 1 in the executed circuits |
| `clbit_of_logical_qubit` | [int, int] | classical bit holding logical qubit 0 and 1 (always `[0, 1]`) |
| `sampler_options` | object | the Sampler settings the runner **requests**: twirling and dynamical decoupling (all off) |
| `execution_settings` | object or null | what actually ran (from the series on; absent in the pilot): `sampler_options` = dump of the real options object of the Sampler at submission — a value shown as `"Unset"` was left to the provider's default; `backend` = `default_rep_delay` (s, the delay between shots that applies when `rep_delay` is unset), `rep_delay_range` (s) and `dt` (s) as reported by the backend. `null` where a value could not be read |
| `software` | object or null | software that built and submitted the job (from the series on): versions of `python`, `qiskit`, `qiskit_ibm_runtime`, `qiskit_aer`, `numpy`, `scipy`, `vqebd`, and `code_commit` = the Git `HEAD` commit at submission (`null` if unreadable). The runner verifies that the forecast file is committed unchanged; it does **not** verify that the code in the working tree equals `code_commit` |
| `submitted_utc` | string or null | UTC time right after the job was submitted (from the series on) |
| `previous_attempts` | array | earlier attempts of the same block that were preserved under another name (see "Other files"): `file` and the `job_id` of that attempt; empty if there were none (from the series on) |
| `recovered`, `recovery_utc`, `recovery_software` | true, string, object | present **only** if the block file was not written by the run that submitted the job, but later by `--recover` (the result did not arrive, or the evaluation failed): the job was **not** measured again; the result was fetched from the provider by `job.job_id` (only if the provider reported the job as done) or taken from the counts already saved, and went through the same evaluation. `recovery_utc` = when the file was written; `recovery_software` = software that evaluated it (same fields as `software`). In a recovered block `calibration_after`, `quota_after` and `bridge` are `null`, and `job.wall_time_s` is `null` when the result was fetched by job id |
| `forecast` | object | proof that the forecast preceded the job: `path`, `sha256` of the forecast file, `created_utc`, `age_hours_at_submission`, Git `commit`, `commit_time_utc`, `pushed` |
| `quota_before`, `quota_after` | object or null | QPU usage of the account before and after the block (seconds, rolling 28 days) |
| `calibration_before`, `calibration_after` | object or null | **published** calibration of the qubit pair just before submission and after the job (see "Calibration snapshot") |
| `job` | object | `job_id`; `wall_time_s` (submission to result, as seen by the runner; may be `null`); `quantum_seconds` (billed QPU time) and whether it is final (`usage_final`); `timestamps` (`created`, `running`, `finished`); `execution_spans`: list of `{start, stop, size, pub_indices}` — which circuits ran in which time span, `size` = shots; `start` and `stop` are **UTC written without a time-zone marker** (e.g. `2026-12-09T13:28:07.962134`; in the pilot they lie between the `running` and `finished` time of the job, which carry the `Z` marker); `calibration_precedes_measurement`: `true`/`false` if the spans prove the order, `null` if they do not |
| `shots_file` | string or null | name of the per-shot file (`.npz`); recorded only if the file was really written — `null` if the per-shot data could not be saved (the counts are complete either way) |
| `circuits` | array of 17 | per circuit: `index`; `role`; `bond` (Å, H₂ and mirror circuits); `basis` (`Z`/`X`); `prepared_state` (0–3, calibration circuits); `shots`; `sha256` of the OpenQASM 3 text; `counts` (bitstring → number of shots) |
| `evaluation` | object | the fixed evaluation of the block (see below) |
| `bridge` | object or null | pilot only: the same circuits measured with the Phase 11 Estimator path (`runs`, and `hardware_mha.raw` / `hardware_mha.trex` per bond) |

### `evaluation`

| Field | Description |
|---|---|
| `self_check` | per calibration circuit: is the prepared state the most frequent outcome; `passed` = all true |
| `readout_matrices` | 4×4 matrices `A[measured][prepared]`: `before`, `after`, `pooled` (own, measured), `factorized` (product form of `before`), `MK`, `MKa` (from the published values) |
| `hardware` | per bond: `pauli` (measured expectation value of each Pauli term), `energy_ha` (total energy), `raw_mha` (error vs. Full CI), `mitigated_mha` (error after inverting the own `before` matrix) |
| `models_mha` | per model and bond: the energy error predicted by the model (mHa) |
| `delta_mha` | per model and bond: `raw_mha` − model error (mHa) |
| `mirror` | probability of returning to \|00⟩ in the mirror circuit: `measured_return`, `mitigated_return` (own matrix inverted), `model_return` (model incl. readout), `model_return_pre_readout` |
| `coherence` | `echo`: probability of 0 per logical qubit (`measured_p0`, `mitigated_p0`, `model_p0`); `t1`: probability of 1 per logical qubit (`measured_p1`, `mitigated_p1`, `model_p1`) |

### Calibration snapshot

| Field | Description |
|---|---|
| `backend`, `physical_qubits` | which device and qubits |
| `last_update_date` | time of the provider's last calibration update |
| `captured_utc` | when the snapshot was read |
| `qubits.<n>` | `t1_s`, `t2_s`; `readout_error` = `measure_error` (symmetric); `prob_meas1_prep0`, `prob_meas0_prep1`; `sx_error`, `x_error`; `readout_length_s`; `readout_calibrated` (time the readout values were measured) |
| `cz_errors` | error of the two-qubit gate per direction (`"1-2"`, `"2-1"`) |
| `dt_s` | time resolution of the device (s) |
| `instructions` | from the series on (absent in the pilot): every instruction of the device that acts only on the qubit pair — `name` (`cz`, `sx`, `x`, `rz`, `id`, `measure`, `reset`, `delay` …), `qubits` (physical, in the direction of the instruction), `error` (probability) and `duration_s`; `null` where the provider gives no value |

With `instructions`, the `t1_s`/`t2_s` of the two qubits and `dt_s`, the gate and coherence noise model of the pair can be rebuilt **without asking the provider**: build a Qiskit `Target` with these instruction properties and qubit properties and pass it to `NoiseModel.from_backend(..., readout_error=False)`. The project test `test_the_noise_model_can_be_rebuilt_from_the_stored_snapshot_alone` does exactly this and gets the same output distributions as from the backend object. For the pilot, whose snapshot has no `instructions`, the gate durations must be taken from the provider's calibration history.

## Forecast file (`forecast/p0.json`, `forecast/jN.json`)

Written by the dry run, committed and pushed **before** the job. The evaluation of a block is a fixed function of this
file and the measured counts.

| Field | Type | Description |
|---|---|---|
| `schema_version` | integer | version of this file format (currently 1) |
| `kind` | string | always `forecast` |
| `block` | string | the block this forecast belongs to |
| `created_utc` | string | when the forecast was computed |
| `vqebd_version` | string | version of the project code |
| `protocol_fingerprint` | string | SHA-256 of the protocol parameters |
| `backend` | string | backend name |
| `logical_to_physical`, `clbit_of_logical_qubit` | [int, int] | as in the block file |
| `calibration` | object | the published calibration the forecast was computed from (calibration snapshot) |
| `points` | array | per bond length: `bond_length` (Å); `theta_star` (circuit parameters); `pauli_labels` and `pauli_coeffs` (qubit Hamiltonian, hartree); `energy_offset_ha` (added to the electronic energy to get the total energy); `full_ci_ha` (exact reference energy) |
| `circuits` | array of 17 | as in the block file, without counts; `pre_readout_distribution`: exact output distribution of the circuit under the gate/coherence noise model, **before** readout error, indexed by `2·bit(q1) + bit(q0)` |
| `models_mha` | object | predictions that need no own measurement: `MK`, `MKa`, `no_readout` |
| `naive_mha` | object or null | naive forecasts from the earlier series blocks (`null` for the pilot and for `J1`). The runner refuses to submit a block whose forecast was not computed from **all** earlier blocks |
| `software` | object | software that computed the forecast (from the series on; absent in the pilot): same fields as `software` in the block file; `code_commit` = the Git `HEAD` commit when the dry run ran, i.e. the commit **before** the one that contains the forecast file |

## Other files

| File | Content |
|---|---|
| `circuits/MANIFEST.json` | the **frozen circuits** of the series: `slots` maps `role\|bond\|basis\|prepared_state` (`-` where a field does not apply; e.g. `h2\|1.5\|X\|-`, `cal_before\|-\|-\|3`) to the SHA-256 of the OpenQASM 3 text of the circuit the pilot ran in that slot (`source_block`). The runner refuses a series block — the dry run as well as the submission — if any circuit it builds differs from the manifest. The slot key does not contain the position in the job, because even-numbered blocks run the bond lengths in reverse order. The text of the circuits is byte-reproducible only in the pinned environment of the project image (`PYTHONHASHSEED=0`); with a random hash seed the same parameters and the same transpiled ansatz give a different text for the H₂ and mirror circuits, and the runner refuses the block |
| `jN.partial.json` | written by the runner right after submission and deleted when the block file is complete; it exists only while a block is unfinished. It binds the job to its forecast: `job_id`, `submitted_utc`, `forecast` (as in the block file), `circuit_digests`, and — once the result arrived — the `circuits` with their counts. `--recover` completes the block from it without submitting a job |
| `jN_megszakadt_K.partial.json` | ("megszakadt" = interrupted) the partial file of an attempt whose job did **not** produce a result (failed or cancelled at the provider), preserved before the block was run again; *K* = 1, 2, … |
| `jN_onellenorzes_K.json`, `jN_onellenorzes_K_shots.npz` | ("önellenőrzés" = self-check) the complete block file and per-shot data of an attempt whose self-check failed (`evaluation.self_check.passed` = false), preserved before the block was run again. The runner does not start block *N*+1 while `jN.json` has a failed self-check |
| `SERIES_ENDED.json` | present **only** if the series ended before its 24 planned blocks: the author's written declaration, `{"declared_utc", "last_block", "reason", "description"}`. `reason` is one of the four external reasons fixed in the plan before the series (`device_retired`, `device_unavailable`, `access_terminated`, `end_date_reached`); results are never a reason. The analysis gives a verdict for fewer than 24 blocks only with this file (and at least 16 blocks); it refuses a declaration that does not name the last stored block, that is dated before the job of that block, or that invokes the end date (2027-04-30) before that date |

Preserved attempts are listed in `previous_attempts` of the final block file. They are not block files: the analysis, the flat tables and the schema test read only `p0.json` and `jN.json`.

## Flat tables (CSV, UTF-8, LF line ends, written by `scripts/export_f12_tidy.py`)

| File | Columns |
|---|---|
| `f12_counts.csv` | `block`, `circuit_index`, `role`, `bond_length_angstrom`, `basis`, `prepared_state`, `shots`, `bitstring`, `count` — one row per circuit and outcome (all four outcomes, also when the count is 0) |
| `f12_energies.csv` | `block`, `kind`, `bond_length_angstrom`, `category`, `name`, `value_mha` — `category` is `hardware` (`raw`, `mitigated_own_matrix`), `model` (model name), `difference` (raw − model) or `bridge_estimator` (`raw`, `trex`; pilot only) |
| `f12_calibration.csv` | `block`, `source`, `physical_qubit`, `quantity`, `value`, `unit`, `snapshot_last_update_utc`, `readout_calibrated_utc` — `source` is `own_before`, `own_after`, `own_pooled` (the measured 4×4 matrices, entry by entry, `physical_qubit` = the pair) or `published_at_forecast`, `published_at_submission`, `published_after_job` |
| `f12_hamiltonian.csv` | `bond_length_angstrom`, `pauli_label`, `coefficient_ha`, `energy_offset_ha`, `full_ci_ha` |
