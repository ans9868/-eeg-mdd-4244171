# BIDS Conversion Verification

## Scope

This document summarizes the checks performed after generating the BIDS-organized
dataset from:

- `/Volumes/CrucialX6/Home/bigData/4244171_normalized`

using:

- [build_bids_from_normalized.py](/Volumes/CrucialX6/Home/bigData/4244171_normalized/build_bids_from_normalized.py:1)

The generated BIDS output lives under:

- `/Volumes/CrucialX6/Home/bigData/4244171_normalized/BIDS`

## High-Level Result

The conversion appears to have completed successfully.

The dataset passed:

- structural checks
- metadata consistency checks
- hash-based uniqueness checks
- file presence/completeness checks
- source FIF vs exported EDF signal-fidelity checks across all recordings

No substantive mismatch was found in the generated dataset.

## Structural Checks

Verified:

- BIDS root exists
- `participants.tsv` exists
- `participants.json` exists
- `dataset_description.json` exists
- `README` exists
- `CHANGES` exists
- `sourcedata/subject_metadata.csv` exists
- subject folders `sub-001` through `sub-061` exist

Observed counts:

- participant rows in `participants.tsv`: `61`
- metadata rows in `sourcedata/subject_metadata.csv`: `61`
- subject directories: `61`
- EDF recordings: `115`
- EEG JSON sidecars: `115`
- channels TSV files: `115`

## Subject Mapping Checks

Verified that the intended deterministic mapping rule was respected:

1. controls first, ascending by subject number
2. MDD second, ascending by subject number

Spot checks:

- `sub-001 -> H_S01`
- `sub-002 -> H_S02`
- `sub-028 -> H_S28`
- `sub-029 -> H_S29`
- `sub-030 -> MDD_S01`
- `sub-031 -> MDD_S02`
- `sub-059 -> MDD_S31`
- `sub-060 -> MDD_S32`
- `sub-061 -> MDD_S33`

## Missing-Condition Checks

The incomplete-subject pattern was preserved correctly.

Subjects with one missing condition:

- `sub-012 / H_S12`: eyesclosed = no, eyesopen = yes
- `sub-018 / H_S18`: eyesclosed = no, eyesopen = yes
- `sub-025 / H_S25`: eyesclosed = yes, eyesopen = no
- `sub-033 / MDD_S04`: eyesclosed = no, eyesopen = yes
- `sub-036 / MDD_S07`: eyesclosed = yes, eyesopen = no
- `sub-040 / MDD_S12`: eyesclosed = no, eyesopen = yes
- `sub-044 / MDD_S16`: eyesclosed = no, eyesopen = yes

Check outcome:

- incomplete subjects only contain the files for the condition that exists
- no unexpected files were generated for missing conditions

## Metadata Consistency Checks

Verified:

- every participant in `participants.tsv` is present in `sourcedata/subject_metadata.csv`
- every participant in `sourcedata/subject_metadata.csv` is present in `participants.tsv`
- every BIDS relative path listed in the metadata CSV resolves to a real file
- per-recording sidecars are present wherever a recording exists

Result:

- participants missing from metadata: `0`
- metadata entries missing from participants: `0`
- missing BIDS paths referenced by metadata: `0`

## Group / Condition Count Checks

Counts computed from the generated dataset match the normalized source README and
inventory:

- control EC: `27`
- control EO: `28`
- mdd EC: `29`
- mdd EO: `31`

Total recordings:

- `27 + 28 + 29 + 31 = 115`

## Per-Recording Sidecar Checks

For every generated recording, verified:

- EDF exists
- matching `_eeg.json` exists
- matching `_channels.tsv` exists

EEG JSON checks:

- `TaskName` present
- `SamplingFrequency` present
- `PowerLineFrequency` present
- `SoftwareFilters` present
- `EEGReference` present
- `EEGChannelCount` present
- `TaskName` matches the filename condition:
  - `eyesclosed`
  - `eyesopen`

Channels TSV checks:

- `19` rows per file
- first required columns are in the correct order:
  - `name`
  - `type`
  - `units`
- channel type is consistently `EEG`
- units are consistently `V`

Result:

- sidecar/schema issues found: `0`

## Hash-Based Checks

### Why not compare source and target file hashes directly?

The source recordings are `.fif` files and the BIDS outputs are `.edf` files.

Because the conversion changes the file format, a source-vs-target byte hash equality
check is not meaningful. The exported EDF files are expected to have different hashes
from the source FIF files even when the signal is preserved correctly.

### Hash check that *is* meaningful

SHA-256 was computed across all generated EDF files to check for accidental duplication
or file-collision problems inside the BIDS output.

Result:

- EDF files hashed: `115`
- duplicate SHA-256 hashes among exported EDFs: `0`

Interpretation:

- no evidence of accidental duplicated export files
- each recording produced a distinct exported EDF file

## Source FIF vs Exported EDF Fidelity Checks

This was the most important verification pass.

For all `115` source/export pairs:

- the source FIF was read with MNE
- the exported EDF was read back with MNE
- the following were compared:
  - channel names/order
  - sampling frequency
  - number of samples
  - actual signal arrays

### Exact property checks

Across all `115` pairs:

- channel order mismatches: `0`
- sampling frequency mismatches: `0`
- sample-count mismatches: `0`

### Signal-difference checks

Computed on the numeric sample arrays after reading both source and export:

- worst mean absolute difference: `3.272392775768125e-08`
- worst max absolute difference: `4.9898858051154044e-08`
- worst RMS difference: `3.51467509803976e-08`

Worst-case pair:

- `sub-053 / MDD_S25 / EO`
- `sub-053/eeg/sub-053_task-eyesopen_eeg.edf`

Interpretation:

- the EDF export is extremely close to the source FIF data
- no meaningful export corruption was detected

## Validator Attempt

An external `bids-validator` run was attempted through `npx`, but it did not return
useful output in a reasonable time during this session.

Because of that, the final judgment here is based on the successful internal
verification suite rather than a formal validator report.

This means:

- internal consistency looks strong
- practical signal integrity looks strong
- a future dedicated validator run is still a useful optional follow-up

## Conclusion

Based on the checks above, the BIDS conversion appears to be in good shape.

Summary:

- structure is complete
- metadata aligns with files
- counts match the source inventory
- incomplete subjects were handled correctly
- exported files are unique
- exported EDF recordings remain faithful to the source FIF recordings

Overall status:

- **conversion verified successfully**
