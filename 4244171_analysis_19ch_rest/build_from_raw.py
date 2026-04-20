from __future__ import annotations

import argparse
import csv
import hashlib
import re
import shutil
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import mne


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


@dataclass(frozen=True)
class RawSlotRecord:
    source_path: Path
    source_name: str
    normalized_name: str
    group: str
    subject_label: str
    subject_number: int
    condition: str
    md5: str
    size_bytes: int


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build 4244171_analysis_19ch_rest directly from the raw flat 4244171 EDF dump."
    )
    parser.add_argument(
        "source_dir",
        type=Path,
        help="Path to the raw 4244171 directory containing EDF files.",
    )
    parser.add_argument(
        "output_dir",
        type=Path,
        help="Path where the derivative dataset should be written.",
    )
    return parser.parse_args()


def md5(path: Path) -> str:
    hasher = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def normalize_filename(name: str) -> str:
    name = re.sub(r"^\d+_", "", name)
    name = re.sub(r"\s+", " ", name).strip()
    return name


def parse_normalized_name(name: str) -> tuple[str, str, int, str]:
    match = re.fullmatch(r"(H|MDD) S(\d+) (EC|EO|TASK)\.edf", name)
    if not match:
        raise ValueError(f"Unexpected filename format after normalization: {name}")
    prefix, subject_number_str, condition = match.groups()
    subject_number = int(subject_number_str)
    if prefix == "H":
        return "Control", f"H S{subject_number}", subject_number, condition
    return "MDD", f"MDD S{subject_number}", subject_number, condition


def write_tsv(path: Path, headers: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)


def discover_raw_slots(source_dir: Path) -> tuple[list[RawSlotRecord], list[str]]:
    records: list[RawSlotRecord] = []
    unexpected_names: list[str] = []

    for source_path in sorted(source_dir.glob("*.edf")):
        normalized_name = normalize_filename(source_path.name)
        try:
            group, subject_label, subject_number, condition = parse_normalized_name(normalized_name)
        except ValueError:
            unexpected_names.append(source_path.name)
            continue

        records.append(
            RawSlotRecord(
                source_path=source_path,
                source_name=source_path.name,
                normalized_name=normalized_name,
                group=group,
                subject_label=subject_label,
                subject_number=subject_number,
                condition=condition,
                md5=md5(source_path),
                size_bytes=source_path.stat().st_size,
            )
        )

    return records, unexpected_names


def canonicalize_raw_slots(
    raw_records: list[RawSlotRecord],
) -> tuple[list[RawSlotRecord], list[dict[str, str]], list[dict[str, str]]]:
    slot_to_records: dict[tuple[str, int, str], list[RawSlotRecord]] = defaultdict(list)
    for record in raw_records:
        slot_to_records[(record.group, record.subject_number, record.condition)].append(record)

    canonical_records: list[RawSlotRecord] = []
    duplicate_rows: list[dict[str, str]] = []
    name_fix_rows: list[dict[str, str]] = []

    for records in slot_to_records.values():
        records_sorted = sorted(records, key=lambda item: (item.source_name, item.md5))
        distinct_hashes = {record.md5 for record in records_sorted}
        if len(distinct_hashes) > 1:
            raise RuntimeError(
                f"Normalized slot {records_sorted[0].normalized_name} has conflicting non-identical files: "
                + ", ".join(record.source_name for record in records_sorted)
            )

        kept = records_sorted[0]
        canonical_records.append(kept)

        for record in records_sorted:
            if record.source_name != record.normalized_name:
                reasons = []
                if re.match(r"^\d+_", record.source_name):
                    reasons.append("stripped numeric prefix")
                if "  " in record.source_name:
                    reasons.append("collapsed repeated spaces")
                if not reasons:
                    reasons.append("normalized spacing")
                name_fix_rows.append(
                    {
                        "source_name": record.source_name,
                        "normalized_name": record.normalized_name,
                        "reason": ", ".join(reasons),
                    }
                )

        for omitted in records_sorted[1:]:
            duplicate_rows.append(
                {
                    "normalized_slot": kept.normalized_name,
                    "kept_source": kept.source_name,
                    "omitted_source": omitted.source_name,
                    "size_bytes": str(omitted.size_bytes),
                    "md5": omitted.md5,
                }
            )

    canonical_records.sort(key=lambda item: (item.group, item.subject_number, item.condition))
    duplicate_rows.sort(key=lambda row: (row["normalized_slot"], row["omitted_source"]))
    name_fix_rows.sort(key=lambda row: row["source_name"])
    return canonical_records, duplicate_rows, name_fix_rows


def build_derivative(
    canonical_records: list[RawSlotRecord],
    dest_dir: Path,
) -> tuple[list[dict[str, str]], list[dict[str, str]], list[str]]:
    derivative_rows: list[dict[str, str]] = []
    skipped_rows: list[dict[str, str]] = []
    issues: list[str] = []
    seen_subject_conditions = defaultdict(set)

    for record in canonical_records:
        if record.condition in EXCLUDED_CONDITIONS:
            skipped_rows.append(
                {
                    "source_name": record.source_name,
                    "normalized_name": record.normalized_name,
                    "subject_label": record.subject_label,
                    "condition": record.condition,
                    "reason": "excluded_non_rest_condition",
                }
            )
            continue

        raw = mne.io.read_raw_edf(record.source_path, preload=True, infer_types=True, verbose="ERROR")
        missing = [channel for channel in TARGET_CHANNELS if channel not in raw.ch_names]
        if missing:
            issues.append(f"{record.source_name} missing target channels: {', '.join(missing)}")
            continue

        raw.pick(TARGET_CHANNELS)
        if raw.ch_names != TARGET_CHANNELS:
            issues.append(f"{record.source_name} channel order mismatch after pick: {raw.ch_names}")
            continue

        out_group_dir = "healthy_controls" if record.group == "Control" else "major_depressive_disorder"
        out_subject_dir = f"H_S{record.subject_number:02d}" if record.group == "Control" else f"MDD_S{record.subject_number:02d}"
        out_name = f"{record.condition}_raw.fif"
        out_relpath = Path(out_group_dir) / out_subject_dir / out_name
        out_path = dest_dir / out_relpath
        out_path.parent.mkdir(parents=True, exist_ok=True)
        raw.save(out_path, overwrite=True, verbose="ERROR")

        derivative_rows.append(
            {
                "source_name": record.source_name,
                "normalized_name": record.normalized_name,
                "group": record.group,
                "subject_label": record.subject_label,
                "subject_number": str(record.subject_number),
                "condition": record.condition,
                "output_relpath": out_relpath.as_posix(),
                "n_channels": str(len(raw.ch_names)),
                "channel_order": "|".join(raw.ch_names),
                "sfreq": f"{float(raw.info['sfreq']):.1f}",
                "duration_sec": f"{float(raw.n_times / raw.info['sfreq']):.1f}",
            }
        )
        seen_subject_conditions[(record.group, record.subject_label)].add(record.condition)

    for (group, subject_label), conds in sorted(seen_subject_conditions.items()):
        missing_rest = sorted(set(EXPECTED_REST_CONDITIONS) - conds)
        for condition in missing_rest:
            issues.append(f"{group} {subject_label} missing expected rest condition {condition}")

    return derivative_rows, skipped_rows, issues


def validate_derivative(
    dest_dir: Path,
    derivative_rows: list[dict[str, str]],
) -> tuple[list[dict[str, str]], list[str]]:
    validation_rows: list[dict[str, str]] = []
    issues: list[str] = []

    for row in derivative_rows:
        path = dest_dir / row["output_relpath"]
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
    source_dir: Path,
    canonical_records: list[RawSlotRecord],
    duplicate_rows: list[dict[str, str]],
    name_fix_rows: list[dict[str, str]],
    unexpected_names: list[str],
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
    missing_rest_subjects = [
        (group, subject)
        for (group, subject), conds in sorted(subjects.items())
        if set(EXPECTED_REST_CONDITIONS) - conds
    ]

    skipped_task_count = sum(1 for row in skipped_rows if row["condition"] == "TASK")
    duration_min = min(float(row["duration_sec"]) for row in derivative_rows)
    duration_max = max(float(row["duration_sec"]) for row in derivative_rows)
    sfreqs = sorted({row["sfreq"] for row in derivative_rows})

    issue_lines = [f"- {issue}" for issue in build_issues + validation_issues]
    if not issue_lines:
        issue_lines.append("- No build or validation issues beyond the known missing EC/EO pairs inherited from the raw source.")

    missing_subject_lines = []
    if not missing_rest_subjects:
        missing_subject_lines.append("- None.")
    else:
        for group, subject in missing_rest_subjects:
            conds = sorted(set(EXPECTED_REST_CONDITIONS) - subjects[(group, subject)])
            missing_subject_lines.append(f"- `{group} {subject}` missing `{', '.join(conds)}`")

    duplicate_lines = []
    if not duplicate_rows:
        duplicate_lines.append("- None.")
    else:
        for row in duplicate_rows:
            duplicate_lines.append(
                f"- kept `{row['kept_source']}` and omitted exact duplicate `{row['omitted_source']}` for `{row['normalized_slot']}`"
            )

    normalization_lines = []
    if not name_fix_rows:
        normalization_lines.append("- None.")
    else:
        for row in name_fix_rows:
            normalization_lines.append(
                f"- `{row['source_name']}` -> `{row['normalized_name']}` ({row['reason']})"
            )

    unexpected_lines = []
    if not unexpected_names:
        unexpected_lines.append("- None.")
    else:
        for name in unexpected_names:
            unexpected_lines.append(f"- `{name}`")

    return f"""# 4244171 Analysis 19ch Rest

This directory is a derived analysis-ready subset built directly from the raw flat EDF dump in `{source_dir}`.

## Goal

Create a rest-only dataset with a uniform 19-channel scalp montage for downstream analyses tied to the study framing, without requiring an intermediate cleanup dataset.

## Source

- source dataset: `{source_dir}`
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

1. Started from the raw EDF files found directly under `{source_dir}`.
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

- raw EDF files discovered: `{len(list(source_dir.glob('*.edf')))}`
- canonical raw subject-condition slots after deduplication: `{len(canonical_records)}`
- exact duplicate raw files omitted: `{len(duplicate_rows)}`
- excluded `TASK` files: `{skipped_task_count}`
- derivative files written: `{len(derivative_rows)}`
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

The raw source itself is incomplete for some rest recordings, and this derivative preserves those gaps:

{chr(10).join(missing_subject_lines)}

## Duplicate Handling

{chr(10).join(duplicate_lines)}

## Filename Normalization

{chr(10).join(normalization_lines)}

## Unexpected Raw Names

{chr(10).join(unexpected_lines)}

## Issues

{chr(10).join(issue_lines)}

## Related Files

- `README.md`: this document
- `manifests/raw_canonical_selection.tsv`: canonical raw file chosen for each normalized slot
- `manifests/raw_duplicates_omitted.tsv`: duplicate raw files skipped during build
- `manifests/raw_name_normalization.tsv`: filename normalization actions
- `manifests/skipped_source_rows.tsv`: canonical raw rows excluded from analysis, such as `TASK`
- `manifests/derivative_inventory.tsv`: one row per derivative recording
- `manifests/validation.tsv`: validation checks for each derivative file
"""


def main() -> None:
    args = parse_args()
    source_dir = args.source_dir.resolve()
    dest_dir = args.output_dir.resolve()
    manifest_dir = dest_dir / "manifests"

    if not source_dir.exists():
        raise FileNotFoundError(f"Source directory not found: {source_dir}")
    if dest_dir.exists():
        raise FileExistsError(f"Destination already exists: {dest_dir}")

    raw_records, unexpected_names = discover_raw_slots(source_dir)
    canonical_records, duplicate_rows, name_fix_rows = canonicalize_raw_slots(raw_records)

    dest_dir.mkdir(parents=True)
    manifest_dir.mkdir(parents=True)

    derivative_rows, skipped_rows, build_issues = build_derivative(canonical_records, dest_dir)
    validation_rows, validation_issues = validate_derivative(dest_dir, derivative_rows)

    write_tsv(
        manifest_dir / "raw_canonical_selection.tsv",
        [
            "source_name",
            "normalized_name",
            "group",
            "subject_label",
            "subject_number",
            "condition",
            "size_bytes",
            "md5",
        ],
        [
            {
                "source_name": record.source_name,
                "normalized_name": record.normalized_name,
                "group": record.group,
                "subject_label": record.subject_label,
                "subject_number": str(record.subject_number),
                "condition": record.condition,
                "size_bytes": str(record.size_bytes),
                "md5": record.md5,
            }
            for record in canonical_records
        ],
    )
    write_tsv(
        manifest_dir / "raw_duplicates_omitted.tsv",
        ["normalized_slot", "kept_source", "omitted_source", "size_bytes", "md5"],
        duplicate_rows,
    )
    write_tsv(
        manifest_dir / "raw_name_normalization.tsv",
        ["source_name", "normalized_name", "reason"],
        name_fix_rows,
    )
    write_tsv(
        manifest_dir / "skipped_source_rows.tsv",
        ["source_name", "normalized_name", "subject_label", "condition", "reason"],
        skipped_rows,
    )
    write_tsv(
        manifest_dir / "derivative_inventory.tsv",
        [
            "source_name",
            "normalized_name",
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
        manifest_dir / "validation.tsv",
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

    readme = make_readme(
        source_dir,
        canonical_records,
        duplicate_rows,
        name_fix_rows,
        unexpected_names,
        derivative_rows,
        skipped_rows,
        build_issues,
        validation_rows,
        validation_issues,
    )
    (dest_dir / "README.md").write_text(readme, encoding="utf-8")
    shutil.copy2(Path(__file__), dest_dir / "build_from_raw.py")

    print(f"dest={dest_dir}")
    print(f"raw_discovered={len(raw_records)}")
    print(f"canonical_slots={len(canonical_records)}")
    print(f"duplicates_omitted={len(duplicate_rows)}")
    print(f"files_written={len(derivative_rows)}")
    print(f"validation_rows={len(validation_rows)}")


if __name__ == "__main__":
    main()
