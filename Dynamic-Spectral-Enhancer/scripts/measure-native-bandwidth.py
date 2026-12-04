#!/usr/bin/env python3
"""Compare native 44.1 kHz bandwidth and folded harmonics to offline SPICE."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from io import StringIO
from itertools import product
import math
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy import signal

from ideal_audio import PROCESSING, make_deck, run_spice


RATE = 44100
WINDOW = 4410       # 0.1 s, matching all default tones on FFT bins
SETTLE = 15435      # 0.35 s
ANCHORS = (100, 850, 5000, 10000, 15000, 18000, 20000)
ALIAS_TONES = (15000, 18000, 20000)
RATIO = 16          # Offline analog reference sampling, separate from solver rate
REFERENCE_RATE = RATE * RATIO


def analog_reference(ngspice, mode, frequency, level):
    vpeak = 0.775 * math.sqrt(2) * 10 ** (level / 20)
    deck = make_deck(mode).replace("DC 0 AC 1", f"SIN(0 {vpeak:.12g} {frequency})")
    # Capture a padded reference window, so the antialias filter has settled
    # before the measured interval and its centered end stays in the data.
    start = (SETTLE - 512) / RATE
    stop = (SETTLE + WINDOW + 512) / RATE
    step = 1 / REFERENCE_RATE
    commands = (f"tran {step:.12g} {stop:.12g} {start-step:.12g} {step:.12g}\n"
                "wrdata @WAVE@ v(input) v(output2) v(primary)")
    samples = np.loadtxt(StringIO(run_spice(ngspice, deck, commands, timeout=220)), skiprows=1)
    if samples[-1, 0] < stop - step / 4:
        raise RuntimeError("SPICE transient ended before the reference window")
    uniform = np.arange((WINDOW + 1024) * RATIO) / REFERENCE_RATE + start
    reference = np.array([np.interp(uniform, samples[:, 0], x) for x in samples[:, 1:].T])
    # Nominal 21 kHz transition with 513 host-equivalent taps. Frame slicing
    # discards the filter's edge padding before spectral comparison.
    kernel = signal.firwin(8193, 21000, fs=REFERENCE_RATE, window=("kaiser", 10.0))
    filtered = signal.resample_poly(reference, 1, RATIO, axis=1, window=kernel)
    return filtered[:, 512:512 + WINDOW]


def native_frame(renderer, mode, frequency, level, internal_rate):
    factor = internal_rate // RATE
    stop = SETTLE + WINDOW + (512 if factor > 1 else 0)
    run = subprocess.run([renderer, str(internal_rate), str(PROCESSING.index(mode)), str(frequency),
                          str(level), str((stop + 1) / RATE), "0"],
                         capture_output=True, text=True, timeout=160, check=False)
    if run.returncode not in (0, 4):
        raise RuntimeError(run.stderr)
    values = np.loadtxt(StringIO(run.stdout), delimiter=",", skiprows=1)
    stats = dict(item.split("=") for item in run.stderr.split())
    if factor == 1:
        result = values[SETTLE:SETTLE + WINDOW, 2:].T.copy()
    else:
        padded = values[(SETTLE - 512)*factor:stop*factor, 2:].T.copy()
        kernel = signal.firwin(512 * factor + 1, 21000, fs=internal_rate, window=("kaiser", 10.0))
        filtered = signal.resample_poly(padded, 1, factor, axis=1, window=kernel)
        result = filtered[:, 512:512 + WINDOW]
    if result.shape != (3, WINDOW) or not np.all(np.isfinite(result)):
        raise RuntimeError("Native render ended before the measured window")
    return result, int(stats["failures"])


def bounded_frame(renderer, mode, frequency, level):
    peak = .775 * math.sqrt(2) * 10 ** (level / 20)
    frames = SETTLE + WINDOW + 1024
    samples = peak * np.sin(2 * np.pi * frequency * np.arange(frames) / RATE)
    run = subprocess.run([renderer, str(PROCESSING.index(mode))],
                         input="\n".join(map(str, samples)), text=True, capture_output=True,
                         timeout=30, check=True)
    stats = dict(item.split("=") for item in run.stderr.split())
    delay = int(stats["latency_samples"])
    line = np.fromstring(run.stdout, sep="\n")
    if len(line) != frames or not np.isfinite(line).all() or not 0 <= delay <= 1024:
        raise RuntimeError("Unexpected bounded renderer output or alignment delay")
    start = SETTLE + delay
    return np.stack((samples[SETTLE:SETTLE + WINDOW], line[start:start + WINDOW]))


def normalized(value, fundamental):
    return 20 * np.log10(max(abs(value) / max(abs(fundamental), 1e-30), 1e-12))


def examine(ngspice, renderers, mode, frequency, level):
    reference = analog_reference(ngspice, mode, frequency, level)
    # A sine at an integer multiple of 10 Hz lands exactly on an FFT bin.
    # Native line output includes the ideal 2:1 transformer voltage gain.
    reference[2] *= 2
    expected = np.fft.rfft(reference, axis=1)
    spacing = RATE / WINDOW
    tone = int(round(frequency / spacing))
    expected_transfer = expected[1:, tone] / expected[0, tone]
    folded = {}
    for k in range(2, 13):
        analog_hz = k * frequency
        alias_hz = abs(((analog_hz + RATE / 2) % RATE) - RATE / 2)
        if analog_hz < RATE / 2 or not 0 < alias_hz < RATE / 2 or alias_hz == frequency:
            continue
        if any(alias_hz == h * frequency for h in range(2, 13) if h * frequency < RATE / 2):
            continue
        folded.setdefault(int(round(alias_hz / spacing)), []).append(k)
    for label, renderer, internal_rate in renderers:
        if internal_rate is None:
            actual = bounded_frame(renderer, mode, frequency, level)
            expected_nodes = ((1, "line", 2),)
            rejected = 0
        else:
            actual, rejected = native_frame(renderer, mode, frequency, level, internal_rate)
            expected_nodes = ((1, "pin4", 1), (2, "line", 2))
        observed = np.fft.rfft(actual, axis=1)
        transfer = observed[1:, tone] / observed[0, tone]
        if not np.all(np.isfinite(transfer)) or not np.all(np.abs(transfer) > 0):
            raise RuntimeError(f"{label} returned an invalid fundamental")
        for j, node, reference_index in expected_nodes:
            ratio = transfer[j-1] / expected_transfer[reference_index - 1]
            yield (label, mode, frequency, level, node, "fundamental", 1, frequency,
                   20 * np.log10(abs(transfer[j-1])), 20 * np.log10(abs(ratio)),
                   np.angle(ratio, deg=True), "", "", rejected)
            if frequency not in ALIAS_TONES:
                continue
            for slot, harmonics in sorted(folded.items()):
                yield (label, mode, frequency, level, node, "fold_bin",
                       "/".join(f"K{k}" for k in harmonics), slot * spacing, "", "", "",
                       normalized(observed[j, slot], observed[j, tone]),
                       normalized(expected[reference_index, slot], expected[reference_index, tone]), rejected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--renderer", nargs=3, action="append", default=[],
                        metavar=("LABEL", "PATH", "INTERNAL_RATE"))
    parser.add_argument("--bounded-renderer", nargs=2, action="append", default=[],
                        metavar=("LABEL", "PATH"))
    parser.add_argument("--ngspice", default="ngspice")
    parser.add_argument("--mode", nargs="+", choices=PROCESSING, default=["encode"])
    parser.add_argument("--frequency", nargs="+", type=int, default=list(ANCHORS))
    parser.add_argument("--level", nargs="+", type=float, default=[-40])
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    if not args.renderer and not args.bounded_renderer:
        parser.error("Specify a nodal or bounded renderer")
    if any(f % 10 or not 0 < f <= 20000 for f in args.frequency):
        parser.error("Frequencies must be positive multiples of 10 Hz through 20 kHz")
    if any(not math.isfinite(level) for level in args.level):
        parser.error("Input levels must be finite")
    renderers = []
    for label, path, rate in args.renderer:
        if rate not in ("44100", "88200"):
            parser.error("Use an internal rate of 44100 or 88200")
        renderers.append((label, str(Path(path).resolve()), int(rate)))
    renderers.extend((label, str(Path(path).resolve()), None) for label, path in args.bounded_renderer)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("solver", "mode", "frequency_hz", "input_db_u", "node", "metric",
                     "harmonic_order", "measured_bin_hz", "gain_db", "gain_error_db",
                     "phase_error_deg", "native_normalized_dbfs",
                     "bandlimited_spice_normalized_dbfs", "rejected_samples"))
    def run(case):
        return list(examine(args.ngspice, renderers, *case))
    with ThreadPoolExecutor(max_workers=args.jobs) as workers:
        for rows in workers.map(run, product(args.mode, args.frequency, args.level)):
            writer.writerows(rows)
            sys.stdout.flush()


if __name__ == "__main__":
    main()
