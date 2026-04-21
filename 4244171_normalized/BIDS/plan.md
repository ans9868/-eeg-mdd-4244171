# 4244171 Normalized -> BIDS Conversion Plan

## Goal

Create a BIDS-style resting-state EEG dataset under:

- `/Volumes/CrucialX6/Home/bigData/4244171_normalized/BIDS`

This BIDS directory should feel structurally similar to the existing `ds004504-download`
dataset layout used elsewhere in the project, while remaining honest about provenance:

- source is **not** raw EDF directly
- source is the already curated derivative:
  - `/Volumes/CrucialX6/Home/bigData/4244171_normalized`

The BIDS conversion should preserve subject identity, preserve group as metadata, keep
eyes-open and eyes-closed recordings next to each other under the same subject, and make
the dataset easier to use with the existing pipeline and future BIDS-aware tooling.

## Key Design Decisions

### 1. One BIDS dataset, not two

We will **not** split eyes-open and eyes-closed into separate datasets.

Instead:

- each subject gets one BIDS subject folder
- `eyesclosed` and `eyesopen` recordings live side by side under that subject

This is more faithful to BIDS and better preserves within-subject structure.

### 2. Subject ID should be the subject only

We explicitly want:

- subject identity separate from diagnosis/group
- diagnosis/group stored in metadata

So:

- BIDS IDs will be canonical `sub-###`
- group will live in:
  - `participants.tsv`
  - `participants.json`
  - `sourcedata/subject_metadata.csv`

### 3. Deterministic subject ordering

Canonical participant IDs will be assigned with the rule:

1. controls first, ascending by numeric subject number
2. MDD second, ascending by numeric subject number

This gives a dense unified namespace:

- controls: `sub-001` through `sub-029`
- MDD: `sub-030` through `sub-061`

### 4. Preserve missing conditions

If a subject is missing one condition in the normalized source:

- do **not** fabricate a missing file
- do **not** drop the subject
- only write the existing recording
- record missingness in metadata

### 5. Keep the original normalized dataset untouched

The BIDS directory is a new structural derivative/view.

We do **not** mutate:

- `healthy_controls/`
- `major_depressive_disorder/`
- `manifests/`

## Current Source Layout

Current normalized derivative root:

- `README.md`
- `build_from_raw.py`
- `healthy_controls/`
- `major_depressive_disorder/`
- `manifests/`

Current subject file pattern:

- control subject example:
  - `healthy_controls/H_S08/EC_raw.fif`
  - `healthy_controls/H_S08/EO_raw.fif`
- MDD subject example:
  - `major_depressive_disorder/MDD_S31/EC_raw.fif`
  - `major_depressive_disorder/MDD_S31/EO_raw.fif`

## Dry-Run Subject Inventory

From the current normalized derivative:

- controls: `29`
- MDD: `32`
- total participants: `61`

Dry-run mapping rule examples:

- `H_S01 -> sub-001`
- `H_S02 -> sub-002`
- `H_S03 -> sub-003`
- `H_S04 -> sub-004`
- `H_S05 -> sub-005`
- `...`
- `H_S29 -> sub-029`
- `MDD_S01 -> sub-030`
- `...`
- `MDD_S31 -> sub-059`
- `MDD_S32 -> sub-060`
- `MDD_S33 -> sub-061`

### Known incomplete subjects

Subjects missing one condition in the source derivative:

- `H_S12` control: EC missing, EO present
- `H_S18` control: EC missing, EO present
- `H_S25` control: EC present, EO missing
- `MDD_S04` mdd: EC missing, EO present
- `MDD_S07` mdd: EC present, EO missing
- `MDD_S12` mdd: EC missing, EO present
- `MDD_S16` mdd: EC missing, EO present

These should remain represented in the BIDS conversion with only the available
recording(s).

## Target BIDS Root Layout

Planned structure:

```text
4244171_normalized/
  BIDS/
    .bidsignore
    CHANGES
    README
    dataset_description.json
    participants.tsv
    participants.json
    sourcedata/
      subject_metadata.csv
    sub-001/
      eeg/
        sub-001_task-eyesclosed_eeg.edf
        sub-001_task-eyesclosed_eeg.json
        sub-001_task-eyesclosed_channels.tsv
        sub-001_task-eyesopen_eeg.edf
        sub-001_task-eyesopen_eeg.json
        sub-001_task-eyesopen_channels.tsv
    sub-002/
      eeg/
        ...
```

Notes:

- `CHANGES` and `README` are included to mirror the `ds004504-download` style and to
  document provenance and conversion assumptions clearly.
- We are not planning a `derivatives/` folder in the first pass.
- We may add it later if transformed outputs are produced from the BIDS dataset.

## Naming Rules

### Subject IDs

Canonical BIDS IDs:

- `sub-001`
- `sub-002`
- ...
- `sub-061`

No diagnosis or cohort information should be encoded into the BIDS subject ID.

### Task names

Condition-to-task mapping:

- `EC_raw.fif -> task-eyesclosed`
- `EO_raw.fif -> task-eyesopen`

Output file names:

- `sub-001_task-eyesclosed_eeg.edf`
- `sub-001_task-eyesopen_eeg.edf`

### File extension

We will export the normalized derivative recordings to `.edf`.

Reason:

- raw EEG-BIDS does not accept FIF as a recording format
- EDF is an accepted raw EEG-BIDS format
- the source derivative can still remain in FIF while the BIDS dataset uses EDF at the recording layer

## Metadata Files To Generate

### 1. `participants.tsv`

Keep this relatively clean and BIDS-friendly.

Planned columns:

- `participant_id`
- `group`
- `original_subject_id`
- `has_eyesclosed`
- `has_eyesopen`

Example row shape:

```text
sub-001	control	H_S01	yes	yes
```

### 2. `participants.json`

Describe the columns in `participants.tsv`.

At minimum:

- what `participant_id` means
- meaning of `group`
- meaning of `original_subject_id`
- meaning of `has_eyesclosed`
- meaning of `has_eyesopen`

### 3. `sourcedata/subject_metadata.csv`

This is our richer provenance table beyond standard BIDS.

Planned columns:

- `participant_id`
- `group`
- `original_subject_id`
- `source_group_folder`
- `eyesclosed_source_filename`
- `eyesclosed_source_path`
- `eyesopen_source_filename`
- `eyesopen_source_path`
- `has_eyesclosed`
- `has_eyesopen`
- `eyesclosed_bids_relpath`
- `eyesopen_bids_relpath`

This CSV is intended to be the most explicit "truth table" for:

- source-to-BIDS mapping
- original file provenance
- missing-condition tracking

### 4. `dataset_description.json`

Should clearly state:

- this is a BIDS-organized derivative of `4244171_normalized`
- it is not a direct raw EDF BIDS conversion
- original subject IDs and diagnosis/group are preserved in metadata

### 5. `README`

Should explain:

- source dataset and source derivative
- why the BIDS conversion was created
- how participant IDs were reassigned
- how EO and EC were mapped into BIDS task names
- what metadata files preserve provenance

### 6. `CHANGES`

Should document:

- initial BIDS conversion creation
- any deviations or simplifications from fuller EEG-BIDS richness
- future additions such as validator cleanup or derivative outputs

## Per-Recording Sidecars

For each recording we plan to generate:

- `*_eeg.json`
- `*_channels.tsv`

### `*_eeg.json`

Should include metadata we know confidently, such as:

- sampling frequency
- recording task (`eyesclosed` / `eyesopen`)
- EEG channel count
- format-related fields if appropriate

We should avoid inventing fields we do not know reliably.

### `*_channels.tsv`

Because the normalized derivative already standardizes the exact 19-channel set,
this file should be straightforward to generate.

Expected channel names from the normalized derivative documentation:

- `Fp1-LE`
- `Fp2-LE`
- `F3-LE`
- `F4-LE`
- `C3-LE`
- `C4-LE`
- `P3-LE`
- `P4-LE`
- `O1-LE`
- `O2-LE`
- `F7-LE`
- `F8-LE`
- `T3-LE`
- `T4-LE`
- `T5-LE`
- `T6-LE`
- `Fz-LE`
- `Cz-LE`
- `Pz-LE`

We should not invent `electrodes.tsv` or `coordsystem.json` unless we truly have
reliable electrode coordinate information.

## Conversion Script Plan

The conversion script should be boring, explicit, and easy to inspect.

Suggested major steps:

1. Discover source records
2. Build participant mapping
3. Build subject-level metadata table
4. Write top-level metadata files
5. Copy or link recordings into BIDS subject folders
6. Write per-recording sidecars
7. Validate counts and missingness

### Step 1. Discover source records

Walk:

- `healthy_controls/*`
- `major_depressive_disorder/*`

Build an in-memory representation per source subject with:

- original subject ID
- group
- source group folder
- EC path if present
- EO path if present

### Step 2. Build participant mapping

Sort:

- controls ascending by numeric suffix
- MDD ascending by numeric suffix

Then assign:

- first control -> `sub-001`
- ...
- last control -> `sub-029`
- first MDD -> `sub-030`
- ...
- last MDD -> `sub-061`

### Step 3. Build subject-level metadata records

For each subject record, compute:

- canonical participant ID
- group
- original subject ID
- condition availability
- input filenames and paths
- planned BIDS output relative paths

This table should drive:

- `participants.tsv`
- `sourcedata/subject_metadata.csv`

### Step 4. Write top-level metadata files

Generate:

- `dataset_description.json`
- `participants.tsv`
- `participants.json`
- `sourcedata/subject_metadata.csv`
- `README`
- `CHANGES`
- `.bidsignore`

### Step 5. Export EEG recordings into BIDS subject folders

For each subject:

- if EC exists:
  - export `EC_raw.fif` to `sub-###/eeg/sub-###_task-eyesclosed_eeg.edf`
- if EO exists:
  - export `EO_raw.fif` to `sub-###/eeg/sub-###_task-eyesopen_eeg.edf`

### Step 6. Write sidecars

Per recording:

- write `*_eeg.json`
- write `*_channels.tsv`

### Step 7. Validate

Confirm at minimum:

- participant count equals `61`
- control count equals `29`
- MDD count equals `32`
- missing-condition subjects equal `7`
- EO/EC recording counts match source derivative reality
- every output recording has matching sidecars

## Export Format Choice

The implementation should export recordings to EDF instead of copying or linking the
source FIF files directly into the BIDS tree.

Reason:

- raw EEG-BIDS accepts EDF but not FIF
- the source normalized derivative can still remain in FIF for provenance
- the BIDS tree becomes closer to validator-clean raw EEG-BIDS expectations

## Compatibility Goal With Existing Pipeline

The broader reason for this conversion is to make the dataset feel more like the
existing BIDS-oriented dataset structures already used in the project.

This should help future ingestion because:

- subject folders become `sub-###`
- EO and EC are encoded as BIDS-like `task-` names
- group information is cleanly separated into metadata
- file discovery becomes much more regular

We are intentionally avoiding encoding:

- diagnosis into subject ID
- condition into a custom non-BIDS private naming scheme

## First Implementation Scope

The first implementation does **not** need to solve everything.

It should aim to produce a clean inspectable first-pass BIDS conversion with:

- canonical `sub-###` mapping
- top-level metadata
- EO/EC files side by side under each subject
- provenance CSV
- minimal but honest per-recording sidecars

It does **not** need in the first pass to include:

- full electrode coordinate information
- downstream derivatives folder
- sophisticated public-release packaging polish
- pipeline code changes

## Summary

This plan creates a BIDS-style rest EEG dataset that:

- keeps EO and EC adjacent per subject
- keeps subject identity independent from diagnosis
- stores diagnosis/group in metadata
- preserves original subject IDs and source filenames
- mirrors the familiar `ds004504-download` root style
- stays honest that it is a BIDS conversion of `4244171_normalized`, not a direct raw
  export

If implemented as planned, the BIDS directory should become the clean canonical
pipeline-facing layout for this dataset while leaving the original normalized derivative
untouched for provenance and comparison.
