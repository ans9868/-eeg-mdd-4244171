# 4244171 Normalized

This directory is a normalized, analysis-ready subset built directly from the raw flat EDF dump in `/Users/user/projects/EEG-playground/4244171`.

After cleaning and excluding suspected duplicate-subject recordings, we have all retained rest recordings organized to the same 10-20-style 19-channel scalp system for `EO` and `EC`.

Overall:

- Control `EO`: `28`
- MDD `EO`: `31`
- Control `EC`: `27`
- MDD `EC`: `29`

More details appear below.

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

What the script does:

- reads the raw flat EDF dump in `4244171`
- normalizes inconsistent filenames
- removes exact duplicate raw files for the same normalized slot
- excludes suspected duplicate subjects when two different subject IDs point to byte-identical raw EEG across `EC`, `EO`, and `TASK`
- excludes `TASK`
- keeps only `EC` and `EO`
- standardizes every kept recording to the same 19 scalp channels
- writes the output as subject-organized `.fif` files
- writes manifests and validation tables describing the build

Example usage:

```bash
python /Users/user/projects/EEG-playground/4244171_normalized/build_from_raw.py \
  /Users/user/projects/EEG-playground/4244171 \
  /Users/user/projects/EEG-playground/4244171_normalized
```

If you want to recreate this dataset in a different location, keep the same first argument and change only the output directory:

```bash
python /Users/user/projects/EEG-playground/4244171_normalized/build_from_raw.py \
  /Users/user/projects/EEG-playground/4244171 \
  /path/to/output/4244171_normalized
```

## Preprocessing Applied

All preprocessing steps applied here:

1. Started from the raw EDF files found directly under `/Users/user/projects/EEG-playground/4244171`.
2. Normalized filenames by stripping numeric download prefixes and collapsing repeated spaces.
3. Parsed normalized names into `(group, subject, condition)` slots.
4. Detected and omitted exact duplicate raw files for the same normalized slot.
5. Detected suspected duplicate subjects when two different subject IDs had byte-identical raw EDFs across `EC`, `EO`, and `TASK`.
6. Kept the lower-numbered subject ID within each such pair and excluded the higher-numbered subject ID from the derivative.
7. Excluded all remaining `TASK` recordings.
8. Kept only rest conditions: `EC` and `EO`.
9. Loaded each selected source EDF with `mne.io.read_raw_edf(..., preload=True, infer_types=True)`.
10. Selected and reordered channels to the exact target 19-channel scalp set:
   `Fp1-LE, Fp2-LE, F3-LE, F4-LE, C3-LE, C4-LE, P3-LE, P4-LE, O1-LE, O2-LE, F7-LE, F8-LE, T3-LE, T4-LE, T5-LE, T6-LE, Fz-LE, Cz-LE, Pz-LE`
11. Dropped all non-target channels, including:
   `A2-A1`, `23A-23R`, `24A-24R`
12. Did **not** apply filtering, rereferencing, resampling, epoching, artifact rejection, or interpolation.
13. Saved the result as `.fif` files named `EC_raw.fif` or `EO_raw.fif` under subject folders.

## Counts

- raw EDF files discovered: `181`
- canonical raw subject-condition slots after deduplication: `180`
- exact duplicate raw files omitted: `1`
- suspected duplicate-subject raw EDFs excluded before derivative write: `6`
- suspected duplicate-subject rest recordings excluded from modeling set: `4`
- remaining `TASK` files excluded for rest-only derivative: `59`
- derivative files written: `115`
- control rest files: `55`
- MDD rest files: `60`
- control `EC`/`EO`: `27` / `28`
- MDD `EC`/`EO`: `29` / `31`
- sampling frequencies observed: `256.0`
- duration range: `180-376 sec`

## Validation

Every written file was re-opened with MNE and checked for:

- format readable as FIF
- exactly 19 channels
- exact channel order match to the target list
- condition restricted to `EC` or `EO`

Validated files: `115`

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

- kept `6921143_H S15 EO.edf` and omitted exact duplicate `6921959_H S15 EO.edf` for `H S15 EO.edf` because both have raw MD5 `0740579755f752a9e1abf4ca286ec35d`

## Suspected Duplicate Subject Exclusions

- decision rule: when two different subject IDs pointed to byte-identical raw EEG across `EC`, `EO`, and `TASK`, the lower-numbered subject ID was kept and the higher-numbered subject ID was excluded to avoid double-counting the same underlying signal
- excluded `H S30` in favor of `H S27` because the raw hashes match across all three conditions (EC `723217c6472d66e05cfef4fb122ccafe`, EO `cad75b79a4677d695f47ebc069c61756`, TASK `8617b4b2170c44b6865bbfb04eb676d8`)
- excluded `MDD S34` in favor of `MDD S33` because the raw hashes match across all three conditions (EC `4c16e8636fca72ae59711c0ba803349f`, EO `15e6ca01f53c23bcb41cf642100d416d`, TASK `3050ddea94cc60111cff3023b569e4f4`)

## Hash Validation

Two manifest tables make the hash evidence explicit:

- `manifests/raw_file_hashes.tsv`: one row per discovered raw EDF, including omitted duplicates, with raw MD5 hashes, canonical-selection status, derivative status, and same-hash group membership
- `manifests/processed_file_hashes.tsv`: one row per written derivative FIF file with processed MD5 hashes and same-hash group membership
- `manifests/duplicate_subject_exclusions.tsv`: the explicit exclusion decisions for byte-identical cross-subject duplicate pairs

Important note:

- raw EDF MD5 hashes are stable for the source files
- processed FIF MD5 hashes validate the exact files written in this build
- a fresh rebuild can still produce semantically equivalent FIF outputs with different file-level MD5 values, so processed hashes are best used as within-build evidence rather than cross-build byte-for-byte proof

Removed according to exact raw-file hash:

- kept `6921143_H S15 EO.edf` and omitted exact duplicate `6921959_H S15 EO.edf` for `H S15 EO.edf` because both have raw MD5 `0740579755f752a9e1abf4ca286ec35d`

Excluded according to repeated cross-subject raw-file hash evidence:

- decision rule: when two different subject IDs pointed to byte-identical raw EEG across `EC`, `EO`, and `TASK`, the lower-numbered subject ID was kept and the higher-numbered subject ID was excluded to avoid double-counting the same underlying signal
- excluded `H S30` in favor of `H S27` because the raw hashes match across all three conditions (EC `723217c6472d66e05cfef4fb122ccafe`, EO `cad75b79a4677d695f47ebc069c61756`, TASK `8617b4b2170c44b6865bbfb04eb676d8`)
- excluded `MDD S34` in favor of `MDD S33` because the raw hashes match across all three conditions (EC `4c16e8636fca72ae59711c0ba803349f`, EO `15e6ca01f53c23bcb41cf642100d416d`, TASK `3050ddea94cc60111cff3023b569e4f4`)

Repeated raw-file hash groups:

- raw MD5 `26b262c8798ba49e862ad876c440b3a8`: `H S1 TASK.edf`, `H S10 TASK.edf`, `H S11 TASK.edf`, `H S12 TASK.edf`, `H S17 TASK.edf`, `H S2 TASK.edf`, `H S29 TASK.edf`, `H S3 TASK.edf`, `H S4 TASK.edf`, `H S7 TASK.edf`
- raw MD5 `0740579755f752a9e1abf4ca286ec35d`: `6921143_H S15 EO.edf`, `6921959_H S15 EO.edf`
- raw MD5 `15e6ca01f53c23bcb41cf642100d416d`: `MDD S33 EO.edf`, `MDD S34 EO.edf`
- raw MD5 `3050ddea94cc60111cff3023b569e4f4`: `MDD S33 TASK.edf`, `MDD S34 TASK.edf`
- raw MD5 `4c16e8636fca72ae59711c0ba803349f`: `MDD S33 EC.edf`, `MDD S34 EC.edf`
- raw MD5 `723217c6472d66e05cfef4fb122ccafe`: `H S27 EC.edf`, `H S30 EC.edf`
- raw MD5 `8617b4b2170c44b6865bbfb04eb676d8`: `H S27 TASK.edf`, `H S30 TASK.edf`
- raw MD5 `cad75b79a4677d695f47ebc069c61756`: `H S27 EO.edf`, `H S30 EO.edf`

Repeated processed-file hash groups:

- None.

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
- `manifests/raw_file_hashes.tsv`: one row per discovered raw EDF with raw MD5 evidence
- `manifests/raw_canonical_selection.tsv`: canonical raw file chosen for each normalized slot
- `manifests/raw_duplicates_omitted.tsv`: duplicate raw files skipped during build
- `manifests/duplicate_subject_exclusions.tsv`: explicit subject-level exclusions for byte-identical cross-subject duplicate pairs
- `manifests/raw_name_normalization.tsv`: filename normalization actions
- `manifests/skipped_source_rows.tsv`: canonical raw rows excluded from analysis, such as `TASK`
- `manifests/derivative_inventory.tsv`: one row per derivative recording
- `manifests/processed_file_hashes.tsv`: one row per derivative file with processed MD5 evidence
- `manifests/validation.tsv`: validation checks for each derivative file

## Manifest QC Summary

The manifest `.tsv` files are internally consistent and document the build decisions explicitly.

Good signs:

- counts reconcile exactly: `180` canonical raw rows = `115` derivative rows + `59` non-rest skips + `6` suspected duplicate-subject skips
- every derivative row has exactly `19` channels
- every validated derivative row matches the target channel order
- skipped rows are only skipped for expected reasons: `excluded_non_rest_condition` or `excluded_suspected_duplicate_subject`
- raw manifests include file sizes, canonical-selection status, derivative status, and MD5 hashes for reproducibility and duplicate detection
- filename normalization is small and explicit rather than broad or destructive
- after excluding the cross-subject duplicate pairs, repeated processed-file hash groups are: `0`

What each manifest captures:

- `raw_file_hashes.tsv`: every discovered raw EDF, including omitted duplicates, with hash-group evidence and derivative inclusion status
- `raw_canonical_selection.tsv`: the canonical raw EDF chosen for each normalized subject-condition slot
- `raw_duplicates_omitted.tsv`: exact duplicate raw files dropped during canonicalization
- `duplicate_subject_exclusions.tsv`: explicit cross-subject duplicate exclusions and the matching-condition MD5 evidence behind them
- `raw_name_normalization.tsv`: filename cleanup actions applied before slot parsing
- `skipped_source_rows.tsv`: canonical raw rows intentionally excluded from the derivative
- `derivative_inventory.tsv`: the final normalized rest-only derivative inventory
- `processed_file_hashes.tsv`: every current derivative FIF file with hash-group evidence
- `validation.tsv`: post-write QC for every output file

## Suspicious Source-Level Findings

These do not look like manifest-generation errors. They look like inherited issues in the raw source dataset:

- one exact duplicate raw file was present for `H S15 EO` and was handled by keeping one copy and omitting the other
- `H S27` and `H S30` had byte-identical raw `EC`, `EO`, and `TASK` EDFs; `H S30` was excluded from the derivative
- `MDD S33` and `MDD S34` had byte-identical raw `EC`, `EO`, and `TASK` EDFs; `MDD S34` was excluded from the derivative
- `10` separate `TASK` EDF files share the same MD5 hash; all `TASK` rows are excluded from this rest-only derivative, so they do not enter the final modeling set

## Bottom Line

The normalized derivative now excludes the strongest cross-subject duplicate cases so the final rest-only modeling set does not double-count those signals.

The main remaining data-quality concerns are:

- inherited missing `EC` or `EO` recordings for `7` included subjects
- one exact duplicate raw file within a subject-condition slot in the source dump
- unusual repeated hashes among excluded raw `TASK` files in the source data
