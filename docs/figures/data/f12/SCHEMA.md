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
| `timestamp` | string | UTC time when the block file was written |
| `backend` | string | IBM Quantum backend name |
| `seed` | integer | seed of the classical preparation and of the transpiler |
| `physical_qubits` | [int, int] | the fixed physical qubit pair of the protocol |
| `logical_to_physical` | [int, int] | physical qubit of logical qubit 0 and 1 in the executed circuits |
| `clbit_of_logical_qubit` | [int, int] | classical bit holding logical qubit 0 and 1 (always `[0, 1]`) |
| `sampler_options` | object | Sampler settings: twirling and dynamical decoupling (all off) |
| `forecast` | object | proof that the forecast preceded the job: `path`, `sha256` of the forecast file, `created_utc`, `age_hours_at_submission`, Git `commit`, `commit_time_utc`, `pushed` |
| `quota_before`, `quota_after` | object | QPU usage of the account before and after the block (seconds, rolling 28 days) |
| `calibration_before`, `calibration_after` | object | **published** calibration of the qubit pair just before submission and after the job (see "Calibration snapshot") |
| `job` | object | `job_id`; `wall_time_s`; `quantum_seconds` (billed QPU time) and whether it is final (`usage_final`); `timestamps` (`created`, `running`, `finished`); `execution_spans`: list of `{start, stop, size, pub_indices}` — which circuits ran in which time span, `size` = shots; `calibration_precedes_measurement`: `true`/`false` if the spans prove the order, `null` if they do not |
| `shots_file` | string | name of the per-shot file (`.npz`) |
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
| `naive_mha` | object or null | naive forecasts from the earlier series blocks (`null` for the pilot and for `J1`) |

## Flat tables (CSV, UTF-8, LF line ends, written by `scripts/export_f12_tidy.py`)

| File | Columns |
|---|---|
| `f12_counts.csv` | `block`, `circuit_index`, `role`, `bond_length_angstrom`, `basis`, `prepared_state`, `shots`, `bitstring`, `count` — one row per circuit and outcome (all four outcomes, also when the count is 0) |
| `f12_energies.csv` | `block`, `kind`, `bond_length_angstrom`, `category`, `name`, `value_mha` — `category` is `hardware` (`raw`, `mitigated_own_matrix`), `model` (model name), `difference` (raw − model) or `bridge_estimator` (`raw`, `trex`; pilot only) |
| `f12_calibration.csv` | `block`, `source`, `physical_qubit`, `quantity`, `value`, `unit`, `snapshot_last_update_utc`, `readout_calibrated_utc` — `source` is `own_before`, `own_after`, `own_pooled` (the measured 4×4 matrices, entry by entry, `physical_qubit` = the pair) or `published_at_forecast`, `published_at_submission`, `published_after_job` |
| `f12_hamiltonian.csv` | `bond_length_angstrom`, `pauli_label`, `coefficient_ha`, `energy_offset_ha`, `full_ci_ha` |
