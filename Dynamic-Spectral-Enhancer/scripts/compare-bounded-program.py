#!/usr/bin/env python3
"""Validate the compiled bounded circuit against withheld SPICE waveforms."""

import argparse
import csv
from pathlib import Path
import subprocess
import sys

import numpy as np

from ideal_audio import PROCESSING


def compare(renderer, mode, path):
    with np.load(path) as trace:
        source = trace["stimulus"]
        reference = trace["line"]
    result = subprocess.run([str(renderer), str(PROCESSING.index(mode))],
                            input="\n".join(map(str, source)), text=True, capture_output=True,
                            timeout=30, check=True)
    stats = dict(item.split("=") for item in result.stderr.split())
    delay = int(stats["latency_samples"])
    bounded = np.fromstring(result.stdout, sep="\n")
    if bounded.shape != source.shape or not np.isfinite(bounded).all():
        raise RuntimeError(f"Invalid output from renderer for {path}")
    # Capture padding covers the offline antialias filter's startup
    # transient. Compare the complete remaining wave, including the first hit.
    window = slice(2048, len(reference) - delay)
    spice = reference[window]
    candidate = bounded[2048 + delay:]
    # The comparison window need not start in silence. Compute the AC
    # waveform error from the same aligned interval on both signals and
    # report their DC bias difference independently.
    dc_error = float(candidate.mean() - spice.mean())
    spice = spice - spice.mean()
    candidate = candidate - candidate.mean()
    error = np.linalg.norm(candidate - spice) / np.linalg.norm(spice)
    level_error = 20 * np.log10(np.linalg.norm(candidate) / np.linalg.norm(spice))
    return (mode, path.stem.removeprefix(mode + "-"), 100*error, level_error,
            stats["stereo_p50_ms"], stats["stereo_max_ms"], delay, dc_error)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("captures", type=Path)
    parser.add_argument("--program", nargs="+", default=("holdout", "percussive"))
    parser.add_argument("--mode", nargs="+", choices=PROCESSING, default=PROCESSING)
    parser.add_argument("--maximum-error-pct", type=float, default=5)
    args = parser.parse_args()
    if not 0 < args.maximum_error_pct <= 100:
        parser.error("Use a positive percentage no greater than 100")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("mode", "stimulus", "relative_rms_error_pct", "rms_level_error_db",
                     "stereo_p50_ms", "stereo_max_ms", "aligned_latency_samples", "dc_error_v"))
    failed = False
    for mode in args.mode:
        for case in args.program:
            row = compare(args.renderer.resolve(), mode, args.captures / f"{mode}-{case}.npz")
            writer.writerow(row)
            sys.stdout.flush()
            failed |= row[2] > args.maximum_error_pct or float(row[5]) > 11.6
    if failed:
        raise SystemExit(5)


if __name__ == "__main__":
    main()
