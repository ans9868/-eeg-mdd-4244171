# eeg-mdd-4244171

This repository contains the raw EEG dataset, analysis-ready derivatives, manifests, and supporting scripts used to inspect and normalize the Figshare dataset:

- [EEG-based Diagnosis and Treatment Outcome Prediction for Major Depressive Disorder](https://figshare.com/articles/dataset/EEG-based_Diagnosis_and_Treatment_Outcome_Prediction_for_Major_Depressive_Disorder/3385168)
- companion raw file bundle associated with Figshare file `4244171`

## Contents

- `4244171/`: raw EDF flat dump as downloaded
- `4244171_analysis_19ch_rest/`: earlier 19-channel rest-only derivative
- `4244171_normalized/`: current normalized derivative with duplicate-subject exclusions, manifests, and rebuild script
- `outputs/`: channel audits and tabular summaries generated during inspection
- `scripts/`: helper scripts used during exploration

## Current Recommended Derivative

Use `4244171_normalized/` as the main cleaned dataset.

This derivative:

- keeps only rest recordings (`EC`, `EO`)
- standardizes retained data to the same 19-channel 10-20-style scalp montage
- excludes one exact same-slot duplicate raw file
- excludes suspected duplicate-subject pairs where different subject IDs point to byte-identical raw EEG across `EC`, `EO`, and `TASK`
- includes manifest tables and README documentation for auditability

Current retained rest counts in `4244171_normalized/`:

- Control `EC`: `27`
- Control `EO`: `28`
- MDD `EC`: `29`
- MDD `EO`: `31`

## Rebuilding

The normalized derivative can be rebuilt from the raw EDF dump with:

```bash
python /Users/user/projects/EEG-playground/4244171_normalized/build_from_raw.py \
  /Users/user/projects/EEG-playground/4244171 \
  /Users/user/projects/EEG-playground/4244171_normalized
```

See `4244171_normalized/README.md` for detailed preprocessing, exclusion rationale, and manifest descriptions.
