#!/usr/bin/env python3
"""Measure AC transfer and level-dependent audio of the ADC 441 reference."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from io import StringIO
from itertools import product
import math
from pathlib import Path
import sys

import numpy as np

from ideal_audio import MODES, make_deck, run_spice

NODES = ("input", "driver", "output2", "primary", "b1_out", "b2_out", "b3_out", "b4_out",
         "xbands.b1_cv_out", "xbands.b2_cv_out", "xbands.b3_cv_out", "xbands.b4_cv_out")
FILTER_NODES = ("xbands.b1_filtered", "xbands.b2_filtered", "xbands.b3_filtered", "xbands.b4_filtered")
VECTORS = " ".join(f"v({node})" for node in NODES)
PERIODS = 12


def ac(executable, mode):
    commands = "ac dec 72 20 40000\n"
    nodes = (*NODES, *FILTER_NODES)
    commands += "wrdata @WAVE@ " + " ".join(f"v({node})" for node in nodes)
    data = np.loadtxt(StringIO(run_spice(executable, make_deck(mode), commands)), skiprows=1)
    voltages = data[:, 1::2] + 1j * data[:, 2::2]
    for j, node in enumerate(nodes[1:], 1):
        ratio = voltages[:, j] / voltages[:, 0]
        if node in FILTER_NODES:
            ratio = voltages[:, j] / voltages[:, 1]
        if node == "primary":
            ratio *= 2
        phase = np.unwrap(np.angle(ratio))
        delay = -np.gradient(phase, data[:, 0]) / (2 * np.pi)
        for f, gain, radians, sec in zip(data[:, 0], 20 * np.log10(abs(ratio)), phase, delay, strict=True):
            yield mode, node, f, gain, np.degrees(radians), sec


def transient(executable, mode, frequency, level, settle):
    rms = 0.775 * 10 ** (level / 20)
    peak = math.sqrt(2) * rms
    deck = make_deck(mode).replace("DC 0 AC 1", f"SIN(0 {peak:.12g} {frequency})")
    stop = (math.ceil(settle * frequency) + PERIODS) / frequency
    start = stop - PERIODS / frequency
    step = min(25e-6, 1 / (frequency * 96))
    commands = (f"tran {step:.12g} {stop:.12g} {start - step:.12g} {step:.12g}\n"
                f"wrdata @WAVE@ {VECTORS}")
    data = np.loadtxt(StringIO(run_spice(executable, deck, commands)), skiprows=1)
    if data[-1, 0] < stop - step / 4:
        raise RuntimeError("Transient did not reach the measurement window")
    time = np.linspace(start, stop, 4096, endpoint=False)
    samples = np.array([np.interp(time, data[:, 0], data[:, j])
                        for j in range(1, len(NODES) + 1)])
    spectrum = np.fft.rfft(samples, axis=1)[:, np.arange(21) * PERIODS]
    results = []
    for node, components in zip(NODES, spectrum, strict=True):
        fundamental = components[1]
        if abs(fundamental) < 1e-12:
            continue
        ratio = fundamental / spectrum[0, 1]
        output_rms = abs(fundamental) * math.sqrt(2) / len(time)
        if node == "primary":
            ratio *= 2
            output_rms *= 2
        harmonics = abs(components[2:] / fundamental)
        results.append((mode, frequency, level, node, components[0].real / len(time), output_rms,
                        20 * np.log10(abs(ratio)), np.angle(ratio, deg=True),
                        100 * np.linalg.norm(harmonics),
                        *np.maximum(-160, 20 * np.log10(np.maximum(harmonics, 1e-8)))))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ngspice", default="ngspice")
    parser.add_argument("--mode", choices=MODES, nargs="+", default=list(MODES))
    parser.add_argument("--ac", action="store_true")
    parser.add_argument("--frequency", type=float, nargs="+", default=[50, 850, 5000, 10000, 20000])
    parser.add_argument("--level", type=float, nargs="+", default=[-60, -40, -20, -8, 0])
    parser.add_argument("--settle", type=float, default=.35)
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    if args.ac:
        writer.writerow(("mode", "node", "frequency_hz", "gain_db", "phase_deg_unwrapped", "delay_seconds"))
        for mode in args.mode:
            writer.writerows(ac(args.ngspice, mode))
        return
    writer.writerow(("mode", "frequency_hz", "input_db_u", "node", "mean_v", "fundamental_v_rms",
                     "gain_db", "phase_deg", "thd_pct",
                     *(f"k{k}_normalized_dbfs" for k in range(2, 21))))
    failed = False
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        work = [(case, pool.submit(transient, args.ngspice, *case, args.settle))
                for case in product(args.mode, args.frequency, args.level)]
        for case, job in work:
            try:
                writer.writerows(job.result())
                sys.stdout.flush()
            except (RuntimeError, ValueError, TimeoutError) as error:
                failed = True
                print(f"{case}: {error}", file=sys.stderr, flush=True)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
