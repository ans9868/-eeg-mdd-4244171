from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import mne
import numpy as np


DATASET_DIR = Path("/Users/user/projects/EEG-playground/3385168")
OUTPUT_DIR = Path("/Users/user/projects/EEG-playground/outputs/welch")
PAGE_SIZE = 12
FMIN = 0.5
FMAX = 45.0


@dataclass
class WelchRecord:
    name: str
    freqs: np.ndarray
    mean_db: np.ndarray
    std_db: np.ndarray
    n_channels: int
    duration_sec: float
    condition: str
    group: str


def natural_key(name: str) -> list[object]:
    parts = re.split(r"(\d+)", name)
    key: list[object] = []
    for part in parts:
        if not part:
            continue
        key.append(int(part) if part.isdigit() else part.lower())
    return key


def classify_file(path: Path) -> tuple[str, str]:
    condition = "EO" if path.stem.endswith("EO") else "EC"
    group = "MDD" if path.name.startswith("MDD ") else "Control"
    return group, condition


def compute_welch_record(path: Path) -> WelchRecord:
    raw = mne.io.read_raw_edf(path, preload=False, infer_types=True, verbose="ERROR")
    eeg_picks = mne.pick_types(raw.info, eeg=True, exclude="bads")
    if len(eeg_picks) == 0:
        raise RuntimeError(f"No EEG channels found in {path.name}")

    spectrum = raw.compute_psd(
        method="welch",
        picks=eeg_picks,
        fmin=FMIN,
        fmax=FMAX,
        verbose="ERROR",
    )
    psd = spectrum.get_data()
    freqs = spectrum.freqs
    mean_power = psd.mean(axis=0)
    std_power = psd.std(axis=0)
    group, condition = classify_file(path)
    return WelchRecord(
        name=path.name,
        freqs=freqs,
        mean_db=10 * np.log10(mean_power),
        std_db=10 * np.log10(np.maximum(mean_power + std_power, 1e-30)) - 10 * np.log10(np.maximum(mean_power, 1e-30)),
        n_channels=len(eeg_picks),
        duration_sec=raw.n_times / raw.info["sfreq"],
        condition=condition,
        group=group,
    )


def build_records() -> list[WelchRecord]:
    edf_files = sorted(DATASET_DIR.glob("*.edf"), key=lambda path: natural_key(path.name))
    return [compute_welch_record(path) for path in edf_files]


def choose_color(record: WelchRecord) -> str:
    if record.group == "MDD" and record.condition == "EC":
        return "#9f2f2f"
    if record.group == "MDD" and record.condition == "EO":
        return "#d95f0e"
    if record.group == "Control" and record.condition == "EC":
        return "#1f5aa6"
    return "#2b8c7b"


def save_page(records: list[WelchRecord], page_number: int, total_pages: int, y_limits: tuple[float, float]) -> Path:
    cols = 3
    rows = 4
    fig, axes = plt.subplots(rows, cols, figsize=(15, 18), constrained_layout=True)
    axes_flat = axes.ravel()

    for axis, record in zip(axes_flat, records):
        color = choose_color(record)
        axis.plot(record.freqs, record.mean_db, color=color, linewidth=1.5)
        axis.fill_between(
            record.freqs,
            record.mean_db - record.std_db,
            record.mean_db + record.std_db,
            color=color,
            alpha=0.18,
        )
        axis.set_xlim(FMIN, FMAX)
        axis.set_ylim(*y_limits)
        axis.grid(alpha=0.2, linewidth=0.5)
        axis.set_title(record.name, fontsize=9)
        axis.set_xlabel("Hz", fontsize=8)
        axis.set_ylabel("PSD (dB)", fontsize=8)
        axis.tick_params(labelsize=7)
        axis.text(
            0.98,
            0.03,
            f"{record.group} {record.condition} | {record.n_channels} ch | {record.duration_sec:.0f}s",
            transform=axis.transAxes,
            ha="right",
            va="bottom",
            fontsize=7,
            bbox={"facecolor": "white", "alpha": 0.7, "edgecolor": "none", "pad": 1.5},
        )

    for axis in axes_flat[len(records) :]:
        axis.axis("off")

    fig.suptitle(
        f"Welch PSD Gallery ({page_number}/{total_pages})\nMean across EEG channels, {FMIN}-{FMAX} Hz",
        fontsize=16,
    )
    output_path = OUTPUT_DIR / f"welch_gallery_page_{page_number:02d}.png"
    fig.savefig(output_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return output_path


def write_summary(records: list[WelchRecord]) -> Path:
    summary_path = OUTPUT_DIR / "welch_summary.tsv"
    with summary_path.open("w", encoding="utf-8") as handle:
        handle.write("file\tgroup\tcondition\tn_channels\tduration_sec\n")
        for record in records:
            handle.write(
                f"{record.name}\t{record.group}\t{record.condition}\t{record.n_channels}\t{record.duration_sec:.1f}\n"
            )
    return summary_path


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    records = build_records()

    min_y = min(float(record.mean_db.min() - record.std_db.max()) for record in records)
    max_y = max(float(record.mean_db.max() + record.std_db.max()) for record in records)
    margin = 1.5
    y_limits = (math.floor(min_y - margin), math.ceil(max_y + margin))

    total_pages = math.ceil(len(records) / PAGE_SIZE)
    page_paths = []
    for start in range(0, len(records), PAGE_SIZE):
        page_number = start // PAGE_SIZE + 1
        page_records = records[start : start + PAGE_SIZE]
        page_paths.append(save_page(page_records, page_number, total_pages, y_limits))

    summary_path = write_summary(records)

    print(f"records={len(records)}")
    print(f"pages={len(page_paths)}")
    for path in page_paths:
        print(path)
    print(summary_path)


if __name__ == "__main__":
    main()
