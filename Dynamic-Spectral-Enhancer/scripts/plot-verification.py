#!/usr/bin/env python3
"""Render SPICE response and SPAN-style harmonic plots from measured CSVs."""

import argparse
import csv
import gzip
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def rows(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", newline="") as stream:
        return list(csv.DictReader(stream))


def response(ac_rows, output):
    fig, (gain, phase) = plt.subplots(2, 1, sharex=True, figsize=(10, 7), layout="constrained")
    for mode in ("direct", "encode", "decode", "vocal", "boom"):
        curve = [row for row in ac_rows if row["mode"] == mode and row["node"] == "primary"]
        series = [[float(row[key]) for row in curve]
                  for key in ("frequency_hz", "gain_db", "phase_deg_unwrapped")]
        freq, magnitude, radians = series
        gain.semilogx(freq, magnitude, label=mode)
        phase.semilogx(freq, radians)
    gain.set(ylabel="Gain (dB)", title="Cat. 22 ideal-rail SPICE · small signal · loaded line output")
    phase.set(xlabel="Frequency (Hz)", ylabel="Unwrapped phase (°)")
    for ax in (gain, phase):
        ax.grid(True, which="both", alpha=.2)
        ax.set_xlim(20, 40000)
    gain.legend(ncol=5, frameon=False)
    fig.savefig(output, dpi=140)
    plt.close(fig)


def spectrum(all_tones, output, frequency, level):
    fig, ax = plt.subplots(figsize=(10, 4.6), layout="constrained")
    off = [-0.22, 0, 0.22]
    modes = ("encode", "vocal", "boom")
    keys = [f"k{k}_normalized_dbfs" for k in range(2, 21)]
    labels = np.arange(1, 21)
    for position, mode in zip(off, modes, strict=True):
        row = next(x for x in all_tones if x["node"] == "primary" and x["mode"] == mode
                   and float(x["frequency_hz"]) == frequency and float(x["input_db_u"]) == level)
        harmonics = np.maximum(-100, [0, *[float(row[k]) for k in keys]])
        ax.bar(labels + position, harmonics + 100, bottom=-100, width=.21, label=mode)
    ax.set(title=f"Cat. 22 SPICE · {frequency:g} Hz · {level:+g} dBu module source",
           ylabel="Normalized level (dBFS)", xlabel="Harmonic", ylim=(-100, 3),
           xticks=labels, xticklabels=[f"K{k}" for k in labels])
    ax.grid(axis="y", alpha=.2)
    ax.legend(loc="upper right", frameon=False)
    fig.savefig(output, dpi=140)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ac_csv", type=Path)
    parser.add_argument("tone_csv", type=Path)
    parser.add_argument("output_directory", type=Path)
    args = parser.parse_args()
    out = args.output_directory
    out.mkdir(parents=True, exist_ok=True)
    response(rows(args.ac_csv), out / "spice-response.png")
    tones = rows(args.tone_csv)
    for frequency in (850, 5000):
        for level in (-60, -20):
            spectrum(tones, out / f"spice-harmonics-{frequency}Hz-{abs(level)}dBu.png", frequency, level)


if __name__ == "__main__":
    main()
