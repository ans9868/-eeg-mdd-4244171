from __future__ import annotations

import csv
import hashlib
from collections import Counter, defaultdict
from pathlib import Path

import mne


SOURCE_DIR = Path("/Users/user/projects/EEG-playground/4244171_cleanup")
DEST_DIR = Path("/Users/user/projects/EEG-playground/4244171_analysis_19ch_rest")
MANIFEST_DIR = DEST_DIR / "manifests"

TARGET_CHANNELS = [
    "Fp1-LE",
    "Fp2-LE",
    "F3-LE",
    "F4-LE",
    "C3-LE",
    "C4-LE",
    "P3-LE",
    "P4-LE",
    "O1-LE",
    "O2-LE",
    "F7-LE",
    "F8-LE",
    "T3-LE",
    "T4-LE",
    "T5-LE",
    "T6-LE",
    "Fz-LE",
    "Cz-LE",
    "Pz-LE",
]
EXCLUDED_CONDITIONS = {"TASK"}
EXPECTED_REST_CONDITIONS = ("EC", "EO")


def md5(path: Path) -> str:
    hasher = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def write_tsv(path: Path, headers: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)


def parse_inventory_row(row: dict[str, str]) -> tuple[str, str, int, str]:
    return row["group"], row["subject_label"], int(row["subject_number"]), row["condition"]


def build_derivative() -> tuple[list[dict[str, str]], list[dict[str, str]], list[str]]:
    inventory_path = SOURCE_DIR / "manifests" / "inventory.tsv"
    with inventory_path.open("r", encoding="utf-8", newline="") as handle:
        source_rows = list(csv.DictReader(handle, delimiter="\t"))

    derivative_rows: list[dict[str, str]] = []
    skipped_rows: list[dict[str, str]] = []
    issues: list[str] = []

    seen_subject_conditions = defaultdict(set)

    for row in source_rows:
        group, subject_label, subject_number, condition = parse_inventory_row(row)
        if condition in EXCLUDED_CONDITIONS:
            skipped_rows.append(
                {
                    "source_name": row["source_name"],
                    "subject_label": subject_label,
                    "condition": condition,
                    "reason": "excluded_non_rest_condition",
                }
            )
            continue

        source_path = SOURCE_DIR / row["dest_relpath"]
        raw = mne.io.read_raw_edf(source_path, preload=True, infer_types=True, verbose="ERROR")

        missing = [channel for channel in TARGET_CHANNELS if channel not in raw.ch_names]
        if missing:
            issues.append(f"{row['dest_relpath']} missing target channels: {', '.join(missing)}")
            continue

        raw.pick(TARGET_CHANNELS)
        if raw.ch_names != TARGET_CHANNELS:
            issues.append(f"{row['dest_relpath']} channel order mismatch after pick: {raw.ch_names}")
            continue

        out_group_dir = "healthy_controls" if group == "Control" else "major_depressive_disorder"
        out_subject_dir = f"H_S{subject_number:02d}" if group == "Control" else f"MDD_S{subject_number:02d}"
        out_name = f"{condition}_raw.fif"
        out_relpath = Path(out_group_dir) / out_subject_dir / out_name
        out_path = DEST_DIR / out_relpath
        out_path.parent.mkdir(parents=True, exist_ok=True)
        raw.save(out_path, overwrite=True, verbose="ERROR")

        derivative_rows.append(
            {
                "source_name": row["source_name"],
                "source_relpath": row["dest_relpath"],
                "group": group,
                "subject_label": subject_label,
                "subject_number": str(subject_number),
                "condition": condition,
                "output_relpath": out_relpath.as_posix(),
                "n_channels": str(len(raw.ch_names)),
                "channel_order": "|".join(raw.ch_names),
                "sfreq": f"{float(raw.info['sfreq']):.1f}",
                "duration_sec": f"{float(raw.n_times / raw.info['sfreq']):.1f}",
            }
        )
        seen_subject_conditions[(group, subject_label)].add(condition)

    for (group, subject_label), conds in sorted(seen_subject_conditions.items()):
        missing_rest = sorted(set(EXPECTED_REST_CONDITIONS) - conds)
        for condition in missing_rest:
            issues.append(f"{group} {subject_label} missing expected rest condition {condition}")

    return derivative_rows, skipped_rows, issues


def validate_derivative(derivative_rows: list[dict[str, str]]) -> tuple[list[dict[str, str]], list[str]]:
    validation_rows: list[dict[str, str]] = []
    issues: list[str] = []

    for row in derivative_rows:
        path = DEST_DIR / row["output_relpath"]
        raw = mne.io.read_raw_fif(path, preload=False, verbose="ERROR")
        actual_channels = raw.ch_names
        ok = (
            len(actual_channels) == len(TARGET_CHANNELS)
            and actual_channels == TARGET_CHANNELS
            and path.suffix == ".fif"
            and row["condition"] in EXPECTED_REST_CONDITIONS
        )
        if not ok:
            issues.append(f"Validation failed for {row['output_relpath']}")
        validation_rows.append(
            {
                "output_relpath": row["output_relpath"],
                "group": row["group"],
                "subject_label": row["subject_label"],
                "condition": row["condition"],
                "n_channels": str(len(actual_channels)),
                "channel_order_matches_target": str(actual_channels == TARGET_CHANNELS).lower(),
                "sfreq": f"{float(raw.info['sfreq']):.1f}",
                "duration_sec": f"{float(raw.n_times / raw.info['sfreq']):.1f}",
                "file_md5": md5(path),
            }
        )

    return validation_rows, issues


def make_readme(
    derivative_rows: list[dict[str, str]],
    skipped_rows: list[dict[str, str]],
    build_issues: list[str],
    validation_rows: list[dict[str, str]],
    validation_issues: list[str],
) -> str:
    by_group = Counter(row["group"] for row in derivative_rows)
    by_condition = Counter((row["group"], row["condition"]) for row in derivative_rows)
    subjects = defaultdict(set)
    for row in derivative_rows:
        subjects[(row["group"], row["subject_label"])].add(row["condition"])
    missing_rest = [
        (group, subject)
        for (group, subject), conds in sorted(subjects.items())
        if set(EXPECTED_REST_CONDITIONS) - conds
    ]

    skipped_task_count = sum(1 for row in skipped_rows if row["condition"] == "TASK")
    duration_min = min(float(row["duration_sec"]) for row in derivative_rows)
    duration_max = max(float(row["duration_sec"]) for row in derivative_rows)
    sfreqs = sorted({row["sfreq"] for row in derivative_rows})

    issue_lines = []
    for issue in build_issues + validation_issues:
        issue_lines.append(f"- {issue}")
    if not issue_lines:
        issue_lines.append("- No build or validation issues beyond the known missing EC/EO pairs inherited from the source cleanup.")

    missing_subject_lines = []
    if not missing_rest:
        missing_subject_lines.append("- None.")
    else:
        for group, subject in missing_rest:
            conds = sorted(set(EXPECTED_REST_CONDITIONS) - subjects[(group, subject)])
            missing_subject_lines.append(f"- `{group} {subject}` missing `{', '.join(conds)}`")

    return f"""# 4244171 Analysis 19ch Rest

This directory is a derived analysis-ready subset built from `/Users/user/projects/EEG-playground/4244171_cleanup`.

## Goal

Create a rest-only dataset with a uniform 19-channel scalp montage for downstream analyses tied to the study framing.

## Source

- source dataset: `/Users/user/projects/EEG-playground/4244171_cleanup`
- source format: EDF
- derivative format: FIF (`.fif`)

## Why FIF Instead Of EDF

EDF export from MNE requires the `edfio` backend, and that backend is not installed in the local `py-neuro-env`. To avoid installing packages or mutating the cleaned source EDFs, this derivative is stored as MNE FIF files.

## Preprocessing Applied

All preprocessing steps applied here:

1. Started from the cleaned dataset inventory in `/Users/user/projects/EEG-playground/4244171_cleanup/manifests/inventory.tsv`.
2. Excluded all `TASK` recordings.
3. Kept only rest conditions: `EC` and `EO`.
4. Loaded each source EDF with `mne.io.read_raw_edf(..., preload=True, infer_types=True)`.
5. Selected and reordered channels to the exact target 19-channel scalp set:
   `Fp1-LE, Fp2-LE, F3-LE, F4-LE, C3-LE, C4-LE, P3-LE, P4-LE, O1-LE, O2-LE, F7-LE, F8-LE, T3-LE, T4-LE, T5-LE, T6-LE, Fz-LE, Cz-LE, Pz-LE`
6. Dropped all non-target channels, including:
   `A2-A1`, `23A-23R`, `24A-24R`
7. Did **not** apply filtering, rereferencing, resampling, epoching, artifact rejection, or interpolation.
8. Saved the result as `.fif` files named `EC_raw.fif` or `EO_raw.fif` under subject folders.

## Output Layout

- `healthy_controls/H_S01/EC_raw.fif`
- `healthy_controls/H_S01/EO_raw.fif`
- `major_depressive_disorder/MDD_S01/EC_raw.fif`
- `major_depressive_disorder/MDD_S01/EO_raw.fif`

## Counts

- derivative files written: `{len(derivative_rows)}`
- excluded `TASK` files: `{skipped_task_count}`
- control rest files: `{by_group['Control']}`
- MDD rest files: `{by_group['MDD']}`
- control `EC`/`EO`: `{by_condition[('Control', 'EC')]}` / `{by_condition[('Control', 'EO')]}`
- MDD `EC`/`EO`: `{by_condition[('MDD', 'EC')]}` / `{by_condition[('MDD', 'EO')]}`
- sampling frequencies observed: `{', '.join(sfreqs)}`
- duration range: `{duration_min:.0f}-{duration_max:.0f} sec`

## Validation

Every written file was re-opened with MNE and checked for:

- format readable as FIF
- exactly 19 channels
- exact channel order match to the target list
- condition restricted to `EC` or `EO`

Validated files: `{len(validation_rows)}`

## Known Inherited Gaps

The source cleanup already had missing rest recordings for some subjects, and this derivative preserves those gaps:

{chr(10).join(missing_subject_lines)}

## Issues

{chr(10).join(issue_lines)}

## Related Files

- `README.md`: this document
- `manifests/derivative_inventory.tsv`: one row per derivative recording
- `manifests/skipped_source_rows.tsv`: source rows not included, such as `TASK`
- `manifests/validation.tsv`: validation checks for each derivative file
"""


def main() -> None:
    if not SOURCE_DIR.exists():
        raise FileNotFoundError(f"Source directory not found: {SOURCE_DIR}")
    if DEST_DIR.exists():
        raise FileExistsError(f"Destination already exists: {DEST_DIR}")

    DEST_DIR.mkdir(parents=True)
    MANIFEST_DIR.mkdir(parents=True)

    derivative_rows, skipped_rows, build_issues = build_derivative()
    validation_rows, validation_issues = validate_derivative(derivative_rows)

    write_tsv(
        MANIFEST_DIR / "derivative_inventory.tsv",
        [
            "source_name",
            "source_relpath",
            "group",
            "subject_label",
            "subject_number",
            "condition",
            "output_relpath",
            "n_channels",
            "channel_order",
            "sfreq",
            "duration_sec",
        ],
        derivative_rows,
    )
    write_tsv(
        MANIFEST_DIR / "skipped_source_rows.tsv",
        ["source_name", "subject_label", "condition", "reason"],
        skipped_rows,
    )
    write_tsv(
        MANIFEST_DIR / "validation.tsv",
        [
            "output_relpath",
            "group",
            "subject_label",
            "condition",
            "n_channels",
            "channel_order_matches_target",
            "sfreq",
            "duration_sec",
            "file_md5",
        ],
        validation_rows,
    )

    readme = make_readme(derivative_rows, skipped_rows, build_issues, validation_rows, validation_issues)
    (DEST_DIR / "README.md").write_text(readme, encoding="utf-8")

    print(f"dest={DEST_DIR}")
    print(f"files_written={len(derivative_rows)}")
    print(f"task_skipped={len(skipped_rows)}")
    print(f"validation_rows={len(validation_rows)}")


if __name__ == "__main__":
    main()
