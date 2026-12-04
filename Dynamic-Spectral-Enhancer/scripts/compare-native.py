#!/usr/bin/env python3
"""Compare the compiled nodal renderer to the ideal-rail SPICE measurements."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from io import StringIO
from itertools import product
from pathlib import Path
import subprocess
import sys

import numpy as np

from ideal_audio import PROCESSING


def compare(binary, reference, prewarp, rate, mode, frequency, level):
    case = (mode, frequency, level)
    stop = (np.ceil(.35 * frequency) + 12) / frequency
    process = subprocess.run([binary, str(rate), str(PROCESSING.index(mode)), str(frequency),
                              str(level), str(stop + 1 / rate), str(prewarp)], capture_output=True,
                             text=True, timeout=120, check=False)
    if process.returncode not in (0, 4):
        raise RuntimeError(process.stderr)
    stats = dict(pair.split("=") for pair in process.stderr.strip().split())
    sequence = np.loadtxt(StringIO(process.stdout), delimiter=",", skiprows=1)
    sequence = sequence[sequence[:, 0] >= stop - 12 / frequency]
    time = sequence[:, 0]
    count = min(20, int((rate / 2 - 1) // frequency))
    phase = 2 * np.pi * frequency * time[:, None] * np.arange(1, count + 1)
    basis = np.concatenate((np.ones((len(time), 1)), np.cos(phase), np.sin(phase)), axis=1)
    fit = np.linalg.lstsq(basis, sequence[:, 2:], rcond=None)[0]
    harmonic = fit[1:count + 1] - 1j * fit[count + 1:]
    for channel, node in enumerate(("output2", "primary"), 1):
        row = reference[(*case, node)]
        ratio = harmonic[0, channel] / harmonic[0, 0]
        gain = 20 * np.log10(abs(ratio))
        angle = np.angle(ratio, deg=True)
        phase_error = (angle - float(row["phase_deg"]) + 180) % 360 - 180
        native_harmonics = abs(harmonic[1:, channel] / harmonic[0, channel])
        spice_harmonics = 10 ** (np.array([float(row[f"k{i}_normalized_dbfs"])
                                         for i in range(2, count + 1)]) / 20)
        thd = 100 * np.linalg.norm(native_harmonics) if count >= 2 else ""
        reference_thd = 100 * np.linalg.norm(spice_harmonics) if count >= 2 else ""
        yield (rate, prewarp, *case, node, gain, float(row["gain_db"]), gain - float(row["gain_db"]),
               angle, float(row["phase_deg"]), phase_error, count, thd, reference_thd,
               stats["failures"], stats["mean_iterations"], stats.get("block_p50_ms", ""),
               stats.get("block_p99_ms", ""), stats.get("block_max_ms", ""))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("renderer")
    parser.add_argument("spice_csv", type=Path)
    parser.add_argument("--rate", type=int, nargs="+", default=[44100])
    parser.add_argument("--mode", choices=PROCESSING, nargs="+", default=list(PROCESSING))
    parser.add_argument("--frequency", type=float, nargs="+", default=[100, 850, 5000, 10000, 15000])
    parser.add_argument("--level", type=float, nargs="+", default=[-40])
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--prewarp", type=float, default=0)
    args = parser.parse_args()
    with args.spice_csv.open() as file:
        reference = {(x["mode"], float(x["frequency_hz"]), float(x["input_db_u"]), x["node"]): x
                     for x in csv.DictReader(file)}
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("rate_hz", "prewarp_hz", "mode", "frequency_hz", "input_db_u", "node", "native_gain_db",
                     "spice_gain_db", "gain_error_db", "native_phase_deg", "spice_phase_deg",
                     "phase_error_deg", "max_harmonic", "native_thd_pct", "spice_bandlimited_thd_pct",
                     "failed_samples", "mean_iterations", "block_p50_ms", "block_p99_ms", "block_max_ms"))
    def render(case):
        return list(compare(args.renderer, reference, args.prewarp, *case))

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for rows in pool.map(render, product(args.rate, args.mode, args.frequency, args.level)):
            writer.writerows(rows)
            sys.stdout.flush()


if __name__ == "__main__":
    main()
