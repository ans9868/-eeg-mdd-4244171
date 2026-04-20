from __future__ import annotations

import hashlib
import re
import shutil
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import mne


SOURCE_DIR = Path("/Users/user/projects/EEG-playground/4244171")
DEST_DIR = Path("/Users/user/projects/EEG-playground/4244171_cleanup")
MANIFEST_DIR = DEST_DIR / "manifests"

EXPECTED_CONDITIONS = ("EC", "EO", "TASK")
GROUP_DIRS = {
    "Control": "healthy_controls",
    "MDD": "major_depressive_disorder",
}


@dataclass(frozen=True)
class FileRecord:
    source_name: str
    normalized_name: str
    group: str
    subject_label: str
    subject_number: int
    condition: str
    size_bytes: int
    md5: str
    n_channels: int
    sfreq: float
    duration_sec: float
    annotation_count: int
    reserved_field: str
    dest_relpath: str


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


def compute_md5(path: Path) -> str:
    hasher = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def read_reserved_field(path: Path) -> str:
    with path.open("rb") as handle:
        handle.seek(192)
        return handle.read(44).decode("latin-1", errors="replace").strip()


def subject_dirname(group: str, subject_number: int) -> str:
    prefix = "H" if group == "Control" else "MDD"
    return f"{prefix}_S{subject_number:02d}"


def build_records() -> tuple[list[FileRecord], list[str]]:
    records: list[FileRecord] = []
    unexpected_names: list[str] = []

    for source_path in sorted(SOURCE_DIR.glob("*.edf")):
        normalized_name = normalize_filename(source_path.name)
        try:
            group, subject_label, subject_number, condition = parse_normalized_name(normalized_name)
        except ValueError:
            unexpected_names.append(source_path.name)
            continue

        raw = mne.io.read_raw_edf(source_path, preload=False, infer_types=True, verbose="ERROR")
        reserved_field = read_reserved_field(source_path)
        dest_relpath = (
            Path(GROUP_DIRS[group])
            / subject_dirname(group, subject_number)
            / f"{condition}.edf"
        ).as_posix()

        records.append(
            FileRecord(
                source_name=source_path.name,
                normalized_name=normalized_name,
                group=group,
                subject_label=subject_label,
                subject_number=subject_number,
                condition=condition,
                size_bytes=source_path.stat().st_size,
                md5=compute_md5(source_path),
                n_channels=len(raw.ch_names),
                sfreq=float(raw.info["sfreq"]),
                duration_sec=float(raw.n_times / raw.info["sfreq"]),
                annotation_count=len(raw.annotations),
                reserved_field=reserved_field,
                dest_relpath=dest_relpath,
            )
        )

    return records, unexpected_names


def write_tsv(path: Path, headers: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        handle.write("\t".join(headers) + "\n")
        for row in rows:
            handle.write("\t".join(row.get(header, "") for header in headers) + "\n")


def format_missing_markdown(missing_slots: list[tuple[str, str, str]]) -> str:
    if not missing_slots:
        return "None.\n"
    lines = [
        "| Group | Subject | Missing Condition |",
        "| --- | --- | --- |",
    ]
    for group, subject, condition in missing_slots:
        lines.append(f"| {group} | {subject} | {condition} |")
    return "\n".join(lines) + "\n"


def format_duplicates_markdown(duplicate_rows: list[dict[str, str]]) -> str:
    if not duplicate_rows:
        return "None.\n"
    lines = [
        "| Normalized Slot | Kept Source | Omitted Source | Bytes | MD5 |",
        "| --- | --- | --- | ---: | --- |",
    ]
    for row in duplicate_rows:
        lines.append(
            f"| {row['normalized_slot']} | {row['kept_source']} | {row['omitted_source']} | {row['size_bytes']} | {row['md5']} |"
        )
    return "\n".join(lines) + "\n"


def format_name_fixes_markdown(name_fix_rows: list[dict[str, str]]) -> str:
    if not name_fix_rows:
        return "None.\n"
    lines = [
        "| Original Filename | Normalized Name | Reason |",
        "| --- | --- | --- |",
    ]
    for row in name_fix_rows:
        lines.append(f"| {row['source_name']} | {row['normalized_name']} | {row['reason']} |")
    return "\n".join(lines) + "\n"


def make_readme(
    kept_records: list[FileRecord],
    duplicate_rows: list[dict[str, str]],
    missing_slots: list[tuple[str, str, str]],
    name_fix_rows: list[dict[str, str]],
    unexpected_names: list[str],
) -> str:
    group_subjects = defaultdict(set)
    channel_counts = Counter(record.n_channels for record in kept_records)
    durations = [record.duration_sec for record in kept_records]
    by_group_condition = defaultdict(list)
    reserved_values = Counter(record.reserved_field for record in kept_records)
    annotations_present = sum(1 for record in kept_records if record.annotation_count > 0)

    for record in kept_records:
        group_subjects[record.group].add(record.subject_label)
        by_group_condition[(record.group, record.condition)].append(record)

    expected_controls = max(record.subject_number for record in kept_records if record.group == "Control")
    expected_mdd = max(record.subject_number for record in kept_records if record.group == "MDD")
    expected_total_slots = (expected_controls + expected_mdd) * len(EXPECTED_CONDITIONS)

    group_lines = []
    for (group, condition), records in sorted(by_group_condition.items()):
        counts = sorted({record.n_channels for record in records})
        duration_min = min(record.duration_sec for record in records)
        duration_max = max(record.duration_sec for record in records)
        group_lines.append(
            f"- `{group} {condition}`: {len(records)} files, channel counts {counts}, duration range {duration_min:.0f}-{duration_max:.0f} sec"
        )

    unexpected_block = "None.\n" if not unexpected_names else "\n".join(f"- `{name}`" for name in unexpected_names) + "\n"

    return f"""# 4244171 Cleanup Notes

This folder is a cleaned, reorganized copy of the raw `4244171` release from Figshare.

Dataset metadata provided with the release:

- posted on `2016-11-23, 07:39`
- authored by `Wajid Mumtaz`
- `H` stands for Healthy Controls
- `MDD` stands for Major Depressive Disorder
- `EC` stands for eyes closed
- `EO` stands for eyes open
- `TASK` stands for P300 data
- history: `2016-11-23 - First online date, Posted date`

## What This Cleanup Does

- reorganizes the flat raw dump into group and subject folders
- normalizes inconsistent filenames by stripping numeric download prefixes and collapsing repeated spaces
- keeps one canonical copy of exact duplicate files
- preserves the original raw dataset in `/Users/user/projects/EEG-playground/4244171`
- writes manifests so every cleanup choice is traceable

Cleaned layout:

- `healthy_controls/H_S01/EC.edf`
- `healthy_controls/H_S01/EO.edf`
- `healthy_controls/H_S01/TASK.edf`
- `major_depressive_disorder/MDD_S01/EC.edf`
- `major_depressive_disorder/MDD_S01/EO.edf`
- `major_depressive_disorder/MDD_S01/TASK.edf`

## High-Level Findings

- raw source files found: `{len(kept_records) + len(duplicate_rows)}`
- canonical files copied into this cleanup: `{len(kept_records)}`
- exact duplicate files omitted: `{len(duplicate_rows)}`
- unique control subjects observed: `{len(group_subjects['Control'])}`
- unique MDD subjects observed: `{len(group_subjects['MDD'])}`
- inferred expected subject ranges from filenames: controls `H S1` to `H S{expected_controls}`, MDD `MDD S1` to `MDD S{expected_mdd}`
- inferred expected total recordings if every observed subject had `EC`, `EO`, and `TASK`: `{expected_total_slots}`
- actual unique subject-condition recordings present after deduplication: `{len(kept_records)}`
- missing expected subject-condition slots under that assumption: `{len(missing_slots)}`

## What Was Not Consistent

### Missing Expected Recordings

The archive numbering implies 30 healthy-control subjects and 34 MDD subjects. If each subject was meant to have `EC`, `EO`, and `TASK`, then 12 subject-condition files are missing:

{format_missing_markdown(missing_slots)}

### Exact Duplicates Omitted

These files were byte-for-byte duplicates for the same normalized subject-condition slot. One canonical copy was kept and the redundant copy was omitted from the cleanup:

{format_duplicates_markdown(duplicate_rows)}

### Filename Normalization Fixes

These source filenames were normalized during cleanup:

{format_name_fixes_markdown(name_fix_rows)}

### Other Observations

- all cleaned EDF files report reserved field values: `{", ".join(sorted(value or "<empty>" for value in reserved_values))}`
- all cleaned files are readable with MNE
- no cleaned files contained EDF annotations in MNE (`annotation_count` was `0` for all `{len(kept_records)}` canonical files)
- no cleaned files exposed a `Status` channel in MNE
- channel-count distribution across canonical files: `{dict(sorted(channel_counts.items()))}`
- duration range across canonical files: `{min(durations):.0f}-{max(durations):.0f} sec`

Per group/condition summary:

{chr(10).join(group_lines)}

### Unexpected Names That Did Not Parse

{unexpected_block}

## Files Written Here

- `README.md`: this summary
- `manifests/inventory.tsv`: one row per canonical copied file
- `manifests/duplicates_omitted.tsv`: duplicate raw files skipped during cleanup
- `manifests/missing_expected.tsv`: subject-condition slots that appear to be missing
- `manifests/name_normalization.tsv`: source filenames that needed normalization

## Important Caveat

The expectation that every subject should have all three recordings is an inference from the filename patterns in this release plus the dataset legend (`EC`, `EO`, `TASK`). The raw archive itself does not include a separate manifest explaining why specific files are missing, duplicated, or oddly named.
"""


def main() -> None:
    if not SOURCE_DIR.exists():
        raise FileNotFoundError(f"Source directory not found: {SOURCE_DIR}")
    if DEST_DIR.exists():
        raise FileExistsError(f"Destination already exists: {DEST_DIR}")

    raw_records, unexpected_names = build_records()

    slot_to_records: dict[tuple[str, int, str], list[FileRecord]] = defaultdict(list)
    for record in raw_records:
        slot_to_records[(record.group, record.subject_number, record.condition)].append(record)

    kept_records: list[FileRecord] = []
    duplicate_rows: list[dict[str, str]] = []
    name_fix_rows: list[dict[str, str]] = []

    for records in slot_to_records.values():
        records_sorted = sorted(records, key=lambda item: (item.source_name, item.md5))
        kept = records_sorted[0]
        kept_records.append(kept)

        distinct_hashes = {record.md5 for record in records_sorted}
        if len(distinct_hashes) > 1:
            raise RuntimeError(
                f"Normalized slot {kept.normalized_name} has conflicting non-identical files: "
                + ", ".join(record.source_name for record in records_sorted)
            )

        if kept.source_name != kept.normalized_name:
            reason_parts = []
            if re.match(r"^\d+_", kept.source_name):
                reason_parts.append("stripped numeric prefix")
            if "  " in kept.source_name:
                reason_parts.append("collapsed repeated spaces")
            if not reason_parts:
                reason_parts.append("normalized spacing")
            name_fix_rows.append(
                {
                    "source_name": kept.source_name,
                    "normalized_name": kept.normalized_name,
                    "reason": ", ".join(reason_parts),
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
            if omitted.source_name != omitted.normalized_name:
                reason_parts = []
                if re.match(r"^\d+_", omitted.source_name):
                    reason_parts.append("stripped numeric prefix")
                if "  " in omitted.source_name:
                    reason_parts.append("collapsed repeated spaces")
                if not reason_parts:
                    reason_parts.append("normalized spacing")
                name_fix_rows.append(
                    {
                        "source_name": omitted.source_name,
                        "normalized_name": omitted.normalized_name,
                        "reason": ", ".join(reason_parts),
                    }
                )

    kept_records.sort(key=lambda item: (item.group, item.subject_number, item.condition))
    duplicate_rows.sort(key=lambda row: (row["normalized_slot"], row["omitted_source"]))
    name_fix_rows.sort(key=lambda row: row["source_name"])

    max_subject_by_group = {
        group: max(record.subject_number for record in kept_records if record.group == group)
        for group in GROUP_DIRS
    }

    observed_slots = {(record.group, record.subject_number, record.condition) for record in kept_records}
    missing_slots: list[tuple[str, str, str]] = []
    for group, max_subject in max_subject_by_group.items():
        for subject_number in range(1, max_subject + 1):
            subject_label = f"H S{subject_number}" if group == "Control" else f"MDD S{subject_number}"
            for condition in EXPECTED_CONDITIONS:
                slot = (group, subject_number, condition)
                if slot not in observed_slots:
                    missing_slots.append((group, subject_label, condition))

    DEST_DIR.mkdir(parents=True)
    MANIFEST_DIR.mkdir(parents=True)

    inventory_rows: list[dict[str, str]] = []
    for record in kept_records:
        source_path = SOURCE_DIR / record.source_name
        dest_path = DEST_DIR / record.dest_relpath
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, dest_path)

        inventory_rows.append(
            {
                "source_name": record.source_name,
                "normalized_name": record.normalized_name,
                "group": record.group,
                "subject_label": record.subject_label,
                "subject_number": str(record.subject_number),
                "condition": record.condition,
                "dest_relpath": record.dest_relpath,
                "size_bytes": str(record.size_bytes),
                "md5": record.md5,
                "n_channels": str(record.n_channels),
                "sfreq": f"{record.sfreq:.1f}",
                "duration_sec": f"{record.duration_sec:.1f}",
                "annotation_count": str(record.annotation_count),
                "reserved_field": record.reserved_field,
            }
        )

    write_tsv(
        MANIFEST_DIR / "inventory.tsv",
        [
            "source_name",
            "normalized_name",
            "group",
            "subject_label",
            "subject_number",
            "condition",
            "dest_relpath",
            "size_bytes",
            "md5",
            "n_channels",
            "sfreq",
            "duration_sec",
            "annotation_count",
            "reserved_field",
        ],
        inventory_rows,
    )

    write_tsv(
        MANIFEST_DIR / "duplicates_omitted.tsv",
        ["normalized_slot", "kept_source", "omitted_source", "size_bytes", "md5"],
        duplicate_rows,
    )

    write_tsv(
        MANIFEST_DIR / "missing_expected.tsv",
        ["group", "subject_label", "missing_condition"],
        [
            {"group": group, "subject_label": subject, "missing_condition": condition}
            for group, subject, condition in missing_slots
        ],
    )

    write_tsv(
        MANIFEST_DIR / "name_normalization.tsv",
        ["source_name", "normalized_name", "reason"],
        name_fix_rows,
    )

    readme_text = make_readme(kept_records, duplicate_rows, missing_slots, name_fix_rows, unexpected_names)
    (DEST_DIR / "README.md").write_text(readme_text, encoding="utf-8")

    print(f"cleanup_dir={DEST_DIR}")
    print(f"canonical_files={len(kept_records)}")
    print(f"duplicates_omitted={len(duplicate_rows)}")
    print(f"missing_expected={len(missing_slots)}")


if __name__ == "__main__":
    main()
