# 4244171 Analysis 19ch Rest

This directory is a derived analysis-ready subset built directly from the raw flat EDF dump in `/Users/user/projects/EEG-playground/4244171`.

## Goal

Create a rest-only dataset with a uniform 19-channel scalp montage for downstream analyses tied to the study framing, without requiring an intermediate cleanup dataset.

## Source

- source dataset: `/Users/user/projects/EEG-playground/4244171`
- source format: EDF flat dump
- derivative format: FIF (`.fif`)

## Why FIF Instead Of EDF

EDF export from MNE requires the `edfio` backend, and that backend is not installed in the local environment. To avoid installing packages or mutating the raw EDFs, this derivative is stored as MNE FIF files.

## Build Script

This derivative includes a one-step portable builder:

- `build_from_raw.py`

Example usage:

```bash
python build_from_raw.py /path/to/raw/4244171 /path/to/output/4244171_analysis_19ch_rest
```

## Preprocessing Applied

All preprocessing steps applied here:

1. Started from the raw EDF files found directly under `/Users/user/projects/EEG-playground/4244171`.
2. Normalized filenames by stripping numeric download prefixes and collapsing repeated spaces.
3. Parsed normalized names into `(group, subject, condition)` slots.
4. Detected and omitted exact duplicate raw files for the same normalized slot.
5. Excluded all `TASK` recordings.
6. Kept only rest conditions: `EC` and `EO`.
7. Loaded each selected source EDF with `mne.io.read_raw_edf(..., preload=True, infer_types=True)`.
8. Selected and reordered channels to the exact target 19-channel scalp set:
   `Fp1-LE, Fp2-LE, F3-LE, F4-LE, C3-LE, C4-LE, P3-LE, P4-LE, O1-LE, O2-LE, F7-LE, F8-LE, T3-LE, T4-LE, T5-LE, T6-LE, Fz-LE, Cz-LE, Pz-LE`
9. Dropped all non-target channels, including:
   `A2-A1`, `23A-23R`, `24A-24R`
10. Did **not** apply filtering, rereferencing, resampling, epoching, artifact rejection, or interpolation.
11. Saved the result as `.fif` files named `EC_raw.fif` or `EO_raw.fif` under subject folders.

## Counts

- raw EDF files discovered: `181`
- canonical raw subject-condition slots after deduplication: `180`
- exact duplicate raw files omitted: `1`
- excluded `TASK` files: `61`
- derivative files written: `119`
- control rest files: `57`
- MDD rest files: `62`
- control `EC`/`EO`: `28` / `29`
- MDD `EC`/`EO`: `30` / `32`
- sampling frequencies observed: `256.0`
- duration range: `180-376 sec`

## Validation

Every written file was re-opened with MNE and checked for:

- format readable as FIF
- exactly 19 channels
- exact channel order match to the target list
- condition restricted to `EC` or `EO`

Validated files: `119`

## Known Inherited Gaps

The raw source itself is incomplete for some rest recordings, and this derivative preserves those gaps:

- `Control H S12` missing `EC`
- `Control H S18` missing `EC`
- `Control H S25` missing `EO`
- `MDD MDD S12` missing `EC`
- `MDD MDD S16` missing `EC`
- `MDD MDD S4` missing `EC`
- `MDD MDD S7` missing `EO`

## Duplicate Handling

- kept `6921143_H S15 EO.edf` and omitted exact duplicate `6921959_H S15 EO.edf` for `H S15 EO.edf`

## Filename Normalization

- `6921143_H S15 EO.edf` -> `H S15 EO.edf` (stripped numeric prefix)
- `6921959_H S15 EO.edf` -> `H S15 EO.edf` (stripped numeric prefix)
- `MDD S1  EO.edf` -> `MDD S1 EO.edf` (collapsed repeated spaces)
- `MDD S11  EC.edf` -> `MDD S11 EC.edf` (collapsed repeated spaces)
- `MDD S2  EC.edf` -> `MDD S2 EC.edf` (collapsed repeated spaces)
- `MDD S24  EC.edf` -> `MDD S24 EC.edf` (collapsed repeated spaces)
- `MDD S7  EC.edf` -> `MDD S7 EC.edf` (collapsed repeated spaces)

## Unexpected Raw Names

- None.

## Issues

- Control H S12 missing expected rest condition EC
- Control H S18 missing expected rest condition EC
- Control H S25 missing expected rest condition EO
- MDD MDD S12 missing expected rest condition EC
- MDD MDD S16 missing expected rest condition EC
- MDD MDD S4 missing expected rest condition EC
- MDD MDD S7 missing expected rest condition EO

## Related Files

- `README.md`: this document
- `manifests/raw_canonical_selection.tsv`: canonical raw file chosen for each normalized slot
- `manifests/raw_duplicates_omitted.tsv`: duplicate raw files skipped during build
- `manifests/raw_name_normalization.tsv`: filename normalization actions
- `manifests/skipped_source_rows.tsv`: canonical raw rows excluded from analysis, such as `TASK`
- `manifests/derivative_inventory.tsv`: one row per derivative recording
- `manifests/validation.tsv`: validation checks for each derivative file
