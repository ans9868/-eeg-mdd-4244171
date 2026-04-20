from __future__ import annotations

from pathlib import Path

import mne
import numpy as np


DATASET_DIR = Path("/Users/user/projects/EEG-playground/3385168")
OUTPUT_DIR = Path("/Users/user/projects/EEG-playground/outputs/markers")


def read_fixed_field(path: Path, offset: int, length: int) -> str:
    with path.open("rb") as handle:
        handle.seek(offset)
        return handle.read(length).decode("latin-1", errors="replace").strip()


def detect_filename_condition(path: Path) -> str:
    return "EO" if path.stem.endswith("EO") else "EC"


def detect_recording_condition(recording_field: str) -> str:
    upper = recording_field.upper()
    if "_EO" in upper:
        return "EO"
    if "_EC" in upper:
        return "EC"
    return ""


def summarize_status(raw: mne.io.BaseRaw) -> tuple[bool, int, str, str]:
    if "Status" not in raw.ch_names:
        return False, 0, "", ""
    values = raw.get_data(picks=["Status"])[0]
    nonzero_idx = np.flatnonzero(values != 0)
    unique_values = np.unique(values)
    preview_times = ",".join(f"{idx / raw.info['sfreq']:.3f}" for idx in nonzero_idx[:10])
    preview_values = ",".join(str(v) for v in unique_values.tolist())
    return True, int(nonzero_idx.size), preview_values, preview_times


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    summary_path = OUTPUT_DIR / "edf_marker_summary.tsv"
    mismatch_path = OUTPUT_DIR / "edf_header_condition_mismatches.tsv"

    rows: list[dict[str, str]] = []
    mismatches: list[dict[str, str]] = []

    for path in sorted(DATASET_DIR.glob("*.edf")):
        raw = mne.io.read_raw_edf(path, preload=False, infer_types=True, verbose="ERROR")
        recording_field = read_fixed_field(path, 88, 80)
        patient_field = read_fixed_field(path, 8, 80)
        reserved_field = read_fixed_field(path, 192, 44)

        group = "MDD" if path.name.startswith("MDD ") else "Control"
        filename_condition = detect_filename_condition(path)
        recording_condition = detect_recording_condition(recording_field)
        has_status, status_nonzero_count, status_unique_values, status_first_times = summarize_status(raw)
        annotation_count = len(raw.annotations)
        annotation_descriptions = "|".join(raw.annotations.description.tolist())
        channel_names = "|".join(raw.ch_names)

        row = {
            "file": path.name,
            "group": group,
            "filename_condition": filename_condition,
            "recording_condition": recording_condition,
            "recording_field": recording_field,
            "reserved_field": reserved_field,
            "annotation_count": str(annotation_count),
            "annotation_descriptions": annotation_descriptions,
            "has_status_channel": str(has_status),
            "status_nonzero_count": str(status_nonzero_count),
            "status_unique_values": status_unique_values,
            "status_first_nonzero_times_sec": status_first_times,
            "n_channels": str(len(raw.ch_names)),
            "channel_names": channel_names,
            "patient_field": patient_field,
        }
        rows.append(row)

        if recording_condition and recording_condition != filename_condition:
            mismatches.append(
                {
                    "file": path.name,
                    "filename_condition": filename_condition,
                    "recording_condition": recording_condition,
                    "recording_field": recording_field,
                }
            )

    headers = [
        "file",
        "group",
        "filename_condition",
        "recording_condition",
        "recording_field",
        "reserved_field",
        "annotation_count",
        "annotation_descriptions",
        "has_status_channel",
        "status_nonzero_count",
        "status_unique_values",
        "status_first_nonzero_times_sec",
        "n_channels",
        "channel_names",
        "patient_field",
    ]
    with summary_path.open("w", encoding="utf-8") as handle:
        handle.write("\t".join(headers) + "\n")
        for row in rows:
            handle.write("\t".join(row[h] for h in headers) + "\n")

    mismatch_headers = ["file", "filename_condition", "recording_condition", "recording_field"]
    with mismatch_path.open("w", encoding="utf-8") as handle:
        handle.write("\t".join(mismatch_headers) + "\n")
        for row in mismatches:
            handle.write("\t".join(row[h] for h in mismatch_headers) + "\n")

    print(summary_path)
    print(mismatch_path)


if __name__ == "__main__":
    main()
