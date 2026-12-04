#!/usr/bin/env python3
"""Compare the compiled bounded engine across the measured SPICE control grid."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
from pathlib import Path
import math
import subprocess
import sys

import numpy as np

from ideal_audio import PROCESSING


RATE = 44100


def native(case):
    renderer, (mode, frequency, level) = case
    period = math.ceil(.35*frequency) / frequency
    window = 8 / frequency
    length = math.ceil((period + window + .02) * RATE)
    peak = .775 * math.sqrt(2) * 10 ** (level / 20)
    sample_time = np.arange(length) / RATE
    source = peak * np.sin(2 * np.pi * frequency * sample_time)
    run = subprocess.run([renderer, str(PROCESSING.index(mode))], input="\n".join(map(str, source)),
                         text=True, capture_output=True, timeout=30, check=True)
    output = np.fromstring(run.stdout, sep="\n")
    if output.shape != source.shape or not np.isfinite(output).all():
        raise RuntimeError(f"Invalid bounded tone render for {mode}, {frequency} Hz, {level} dBu")
    stats = dict(item.split("=") for item in run.stderr.split())
    delay = int(stats["latency_samples"])
    # Evaluate the exact measured interval at the host sample times.
    # Least squares avoids interpolating near-Nyquist samples onto an
    # artificial high-rate grid and biasing their amplitude or harmonics.
    ids = (sample_time >= period) & (sample_time < period + window)
    index = np.flatnonzero(ids)
    max_order = min(20, 22049 // frequency)
    angle = 2 * np.pi * frequency * sample_time[ids, None] * np.arange(1, max_order + 1)
    if len(index) < 2 * max_order + 1:
        raise RuntimeError(f"Insufficient host samples at {frequency} Hz")
    design = np.column_stack((np.sin(angle), np.cos(angle), np.ones(len(angle))))
    fit = np.linalg.lstsq(design, output[index + delay], rcond=None)[0]
    components = fit[:max_order] + 1j * fit[max_order:2*max_order]
    fundamental = abs(components[0])
    return (mode, frequency, level), (fundamental / math.sqrt(2), np.angle(components[0], deg=True),
                                     100*np.linalg.norm(components[1:]) / max(fundamental, 1e-30),
                                     float(stats["stereo_max_ms"]), max_order)


def key(row):
    return row["mode"], int(row["frequency_hz"]), float(row["effective_db_u"])


def read(path):
    return gzip.open(path, "rt", newline="") if path.suffix == ".gz" else path.open(newline="")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--error-pct", type=float, default=5)
    parser.add_argument("--phase-error-deg", type=float, default=5)
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    if not 0 < args.error_pct <= 10 or not 0 < args.phase_error_deg <= 180 or args.jobs < 1:
        parser.error("Use a positive gain/THD tolerance up to 10%, phase tolerance and worker count")
    with read(args.reference) as reference:
        conditions = sorted(set(map(key, csv.DictReader(reference))))
    if not conditions:
        raise RuntimeError("Reference grid is empty")
    tasks = ((str(args.renderer.resolve()), condition) for condition in conditions)
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        cases = dict(pool.map(native, tasks))

    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("mode", "frequency_hz", "source_db_u", "input_position_pct", "output_position_pct",
                     "effective_db_u", "line_amplitude_error_pct", "phase_error_deg",
                     "spice_in_band_thd_pct", "bounded_in_band_thd_pct",
                     "max_stereo_ms", "gain_pass", "phase_pass", "thd_pass", "accepted"))
    failures = 0
    with read(args.reference) as reference:
        for row in csv.DictReader(reference):
            voltage, phase, thd, time, max_order = cases[key(row)]
            trimmed = voltage * 10 ** (.48 * (int(row["output_position_pct"]) - 50) / 20)
            error = 100 * (trimmed / float(row["trimmed_line_v_rms"]) - 1)
            angle = (phase - float(row["phase_deg"]) + 180) % 360 - 180
            thd_ref = float(row["in_band_thd_pct"])
            # 0.001% equates to -100 dBFS with the fundamental normalized to 0.
            gain_pass = abs(error) <= args.error_pct
            phase_pass = abs(angle) <= args.phase_error_deg
            # Above half Nyquist, an in-band THD figure cannot certify the
            # response. These rows need the separate folded-spectrum check.
            thd_pass = (abs(thd - thd_ref) <= max(.001, args.error_pct * thd_ref / 100)
                        if max_order > 1 else None)
            accepted = gain_pass and phase_pass and bool(thd_pass) and time <= 11.6
            failures += not accepted
            writer.writerow((*[row[name] for name in ("mode", "frequency_hz", "source_db_u",
                             "input_position_pct", "output_position_pct", "effective_db_u")],
                             error, angle, thd_ref, thd, time, int(gain_pass), int(phase_pass),
                             "" if thd_pass is None else int(thd_pass), int(accepted)))
    if failures:
        print(f"{failures} combinations exceeded at least one tolerance", file=sys.stderr)
        raise SystemExit(5)


if __name__ == "__main__":
    main()
