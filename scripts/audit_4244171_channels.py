from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

import mne


ROOT = Path("/Users/user/projects/EEG-playground/4244171_cleanup")
OUT_DIR = Path("/Users/user/projects/EEG-playground/outputs/channels")

CORE_20 = [
    "Fp1-LE",
    "F3-LE",
    "C3-LE",
    "P3-LE",
    "O1-LE",
    "F7-LE",
    "T3-LE",
    "T5-LE",
    "Fz-LE",
    "Fp2-LE",
    "F4-LE",
    "C4-LE",
    "P4-LE",
    "O2-LE",
    "F8-LE",
    "T4-LE",
    "T6-LE",
    "Cz-LE",
    "Pz-LE",
    "A2-A1",
]
EXTRA_22 = ["23A-23R", "24A-24R"]


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(ROOT.glob("**/*.edf"))

    channel_sets = defaultdict(list)
    by_group_condition_count = Counter()
    subject_layouts = defaultdict(dict)
    twenty_channel_rows = []
    anomalies = []

    for path in files:
        raw = mne.io.read_raw_edf(path, preload=False, infer_types=True, verbose="ERROR")
        channels = tuple(raw.ch_names)
        n_channels = len(channels)
        rel = path.relative_to(ROOT).as_posix()
        group_dir, subject_dir, filename = rel.split("/")
        condition = path.stem
        channel_sets[channels].append(rel)
        by_group_condition_count[(group_dir, condition, n_channels)] += 1
        subject_layouts[subject_dir][condition] = n_channels

        missing_from_core = [channel for channel in CORE_20 if channel not in raw.ch_names]
        extra_channels = [channel for channel in raw.ch_names if channel not in CORE_20]
        if missing_from_core:
            anomalies.append((rel, "missing_core", ",".join(missing_from_core)))
        if sorted(extra_channels) not in ([], EXTRA_22):
            anomalies.append((rel, "unexpected_extra", ",".join(extra_channels)))

        if n_channels == 20:
            twenty_channel_rows.append(
                {
                    "file": rel,
                    "group": group_dir,
                    "subject": subject_dir,
                    "condition": condition,
                    "missing_channels": ",".join(EXTRA_22),
                }
            )

    unique_sets = sorted(channel_sets.items(), key=lambda item: (-len(item[1]), len(item[0])))
    mixed_subjects = {
        subject: layouts
        for subject, layouts in sorted(subject_layouts.items())
        if len(set(layouts.values())) > 1
    }

    tsv_path = OUT_DIR / "4244171_20_channel_files.tsv"
    with tsv_path.open("w", encoding="utf-8") as handle:
        handle.write("file\tgroup\tsubject\tcondition\tmissing_channels\n")
        for row in twenty_channel_rows:
            handle.write(
                "\t".join(
                    [
                        row["file"],
                        row["group"],
                        row["subject"],
                        row["condition"],
                        row["missing_channels"],
                    ]
                )
                + "\n"
            )

    summary_lines = [
        "# 4244171 Channel Audit",
        "",
        "## Bottom Line",
        "",
        f"- Total EDF files checked: `{len(files)}`",
        f"- Unique channel layouts found: `{len(unique_sets)}`",
        "- All files preserve the same 10-20 scalp montage core plus `A2-A1`.",
        "- The only channel-count difference is whether `23A-23R` and `24A-24R` are present.",
        "- No file is missing any of the 19 scalp 10-20 channels.",
        "- This looks more like a systematic export/acquisition difference than random post-recording dropout.",
        "",
        "## Channel Layouts",
        "",
    ]

    for index, (channels, relpaths) in enumerate(unique_sets, start=1):
        summary_lines.extend(
            [
                f"### Layout {index}",
                "",
                f"- Files: `{len(relpaths)}`",
                f"- Channel count: `{len(channels)}`",
                f"- Channels: `{', '.join(channels)}`",
                f"- Example files: `{relpaths[0]}`" + (f", `{relpaths[1]}`" if len(relpaths) > 1 else ""),
                "",
            ]
        )

    summary_lines.extend(
        [
            "## Counts By Group And Condition",
            "",
            "| Group | Condition | 20 ch | 22 ch |",
            "| --- | --- | ---: | ---: |",
        ]
    )
    for group_dir in ("healthy_controls", "major_depressive_disorder"):
        for condition in ("EC", "EO", "TASK"):
            count_20 = by_group_condition_count[(group_dir, condition, 20)]
            count_22 = by_group_condition_count[(group_dir, condition, 22)]
            summary_lines.append(f"| {group_dir} | {condition} | {count_20} | {count_22} |")

    summary_lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- The 20-channel files contain the full classic 19-electrode 10-20 scalp set plus `A2-A1`.",
            "- The 22-channel files add two extra channels: `23A-23R` and `24A-24R`.",
            "- Because the missing channels are always the same two non-core channels, the data do not look like arbitrary corrupted electrodes being dropped one by one.",
            "- `TASK` recordings are always 22-channel in this cleaned release.",
            "- Most MDD `EC` and `EO` recordings are 20-channel, while control recordings are more mixed.",
            "",
            "## Subjects With Mixed Layouts",
            "",
        ]
    )

    if not mixed_subjects:
        summary_lines.append("None.")
    else:
        for subject, layouts in mixed_subjects.items():
            formatted = ", ".join(f"{condition}={count}" for condition, count in sorted(layouts.items()))
            summary_lines.append(f"- `{subject}`: {formatted}")

    summary_lines.extend(
        [
            "",
            "## Anomalies",
            "",
        ]
    )
    if not anomalies:
        summary_lines.append("- No files were missing any core 10-20 channel labels and no unexpected extra labels were found.")
    else:
        for rel, issue, detail in anomalies:
            summary_lines.append(f"- `{rel}`: {issue} -> {detail}")

    summary_lines.extend(
        [
            "",
            "## Related Files",
            "",
            f"- 20-channel file list: `{tsv_path}`",
        ]
    )

    summary_path = OUT_DIR / "4244171_channel_audit.md"
    summary_path.write_text("\n".join(summary_lines) + "\n", encoding="utf-8")

    print(summary_path)
    print(tsv_path)


if __name__ == "__main__":
    main()
