# 4244171 Channel Audit

## Bottom Line

- Total EDF files checked: `180`
- Unique channel layouts found: `2`
- All files preserve the same 10-20 scalp montage core plus `A2-A1`.
- The only channel-count difference is whether `23A-23R` and `24A-24R` are present.
- No file is missing any of the 19 scalp 10-20 channels.
- This looks more like a systematic export/acquisition difference than random post-recording dropout.

## Channel Layouts

### Layout 1

- Files: `111`
- Channel count: `22`
- Channels: `Fp1-LE, F3-LE, C3-LE, P3-LE, O1-LE, F7-LE, T3-LE, T5-LE, Fz-LE, Fp2-LE, F4-LE, C4-LE, P4-LE, O2-LE, F8-LE, T4-LE, T6-LE, Cz-LE, Pz-LE, A2-A1, 23A-23R, 24A-24R`
- Example files: `healthy_controls/H_S01/EC.edf`, `healthy_controls/H_S01/EO.edf`

### Layout 2

- Files: `69`
- Channel count: `20`
- Channels: `Fp1-LE, F3-LE, C3-LE, P3-LE, O1-LE, F7-LE, T3-LE, T5-LE, Fz-LE, Fp2-LE, F4-LE, C4-LE, P4-LE, O2-LE, F8-LE, T4-LE, T6-LE, Cz-LE, Pz-LE, A2-A1`
- Example files: `healthy_controls/H_S02/EC.edf`, `healthy_controls/H_S02/EO.edf`

## Counts By Group And Condition

| Group | Condition | 20 ch | 22 ch |
| --- | --- | ---: | ---: |
| healthy_controls | EC | 6 | 22 |
| healthy_controls | EO | 5 | 24 |
| healthy_controls | TASK | 0 | 28 |
| major_depressive_disorder | EC | 29 | 1 |
| major_depressive_disorder | EO | 29 | 3 |
| major_depressive_disorder | TASK | 0 | 33 |

## Interpretation

- The 20-channel files contain the full classic 19-electrode 10-20 scalp set plus `A2-A1`.
- The 22-channel files add two extra channels: `23A-23R` and `24A-24R`.
- Because the missing channels are always the same two non-core channels, the data do not look like arbitrary corrupted electrodes being dropped one by one.
- `TASK` recordings are always 22-channel in this cleaned release.
- Most MDD `EC` and `EO` recordings are 20-channel, while control recordings are more mixed.

## Subjects With Mixed Layouts

- `H_S02`: EC=20, EO=20, TASK=22
- `H_S16`: EC=20, EO=20, TASK=22
- `H_S24`: EC=20, EO=20, TASK=22
- `H_S25`: EC=20, TASK=22
- `H_S27`: EC=20, EO=20, TASK=22
- `H_S30`: EC=20, EO=20, TASK=22
- `MDD_S01`: EC=20, EO=20, TASK=22
- `MDD_S02`: EC=20, EO=20, TASK=22
- `MDD_S03`: EC=20, EO=20, TASK=22
- `MDD_S04`: EO=20, TASK=22
- `MDD_S06`: EC=20, EO=20, TASK=22
- `MDD_S07`: EC=20, TASK=22
- `MDD_S10`: EC=20, EO=20, TASK=22
- `MDD_S11`: EC=20, EO=20, TASK=22
- `MDD_S12`: EO=20, TASK=22
- `MDD_S13`: EC=20, EO=20, TASK=22
- `MDD_S14`: EC=20, EO=20, TASK=22
- `MDD_S15`: EC=20, EO=20, TASK=22
- `MDD_S16`: EO=20, TASK=22
- `MDD_S17`: EC=20, EO=20, TASK=22
- `MDD_S18`: EC=20, EO=20, TASK=22
- `MDD_S19`: EC=20, EO=20, TASK=22
- `MDD_S20`: EC=20, EO=20, TASK=22
- `MDD_S21`: EC=20, EO=20, TASK=22
- `MDD_S22`: EC=20, EO=20, TASK=22
- `MDD_S23`: EC=20, EO=20, TASK=22
- `MDD_S24`: EC=20, EO=20, TASK=22
- `MDD_S25`: EC=20, EO=22, TASK=22
- `MDD_S26`: EC=20, EO=20, TASK=22
- `MDD_S27`: EC=20, EO=22, TASK=22
- `MDD_S28`: EC=20, EO=20, TASK=22
- `MDD_S29`: EC=20, EO=20, TASK=22
- `MDD_S30`: EC=20, EO=20, TASK=22
- `MDD_S31`: EC=20, EO=20, TASK=22
- `MDD_S32`: EC=20, EO=20, TASK=22
- `MDD_S33`: EC=20, EO=20, TASK=22
- `MDD_S34`: EC=20, EO=20, TASK=22

## Anomalies

- No files were missing any core 10-20 channel labels and no unexpected extra labels were found.

## Related Files

- 20-channel file list: `/Users/user/projects/EEG-playground/outputs/channels/4244171_20_channel_files.tsv`
