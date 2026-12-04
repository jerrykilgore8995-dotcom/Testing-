#!/usr/bin/env python3
"""Capture Cat. 22 branch current and detector voltage on stepped and multitone inputs."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from io import StringIO
from itertools import product
import math
import sys

import numpy as np

from ideal_audio import PROCESSING, make_deck, run_spice

MIX_RESISTORS = {
    "encode": (11000, 11300, 8870, 9530),
    "vocal": (1e15, 1e15, 8870, 9530),
    "boom": (11000, 11300, 1e15, 1e15),
}
BURSTS = ((50, 0), (100, 0), (400, 0), (1000, 0), (5000, 0), (10000, 0))
MULTITONE = ((50, 1000), (100, 400), (100, 5000), (1000, 5000), (5000, 10000), (10000, 15000))
NODE_NAMES = ("input", "output2", "primary", "mix", *(f"b{i}_out" for i in range(1, 5)),
              *(f"xbands.b{i}_cv_out" for i in range(1, 5)))
VECTORS = " ".join(f"v({node})" for node in NODE_NAMES)


def peak(level):
    return 0.775 * math.sqrt(2) * 10 ** (level / 20)


def run(executable, case):
    mode, (first, second) = case
    base = f"{peak(-45):.12g}*sin(2*pi*{first}*time)"
    if second:
        # First tone stays at -45 dBu. The second tone switches to -20 dBu
        # for 200 ms so both its IMD and its effect on the first band can be read.
        extra = f"{peak(-20):.12g}*sin(2*pi*{second}*time)"
    else:
        extra = f"{peak(-20) - peak(-45):.12g}*sin(2*pi*{first}*time)"
    source = (f"Bstim src 0 V={{{base} + (time>=0.35 && time<0.55) * {extra}}}"
              .replace("pi", "3.141592653589793"))
    deck = make_deck(mode).replace("Vin src 0 DC 0 AC 1", source)
    step = min(25e-6, 1 / (max(first, second) * 48))
    data = np.loadtxt(StringIO(run_spice(executable, deck,
                                           f"tran {step:.12g} 0.9 0.3 {step:.12g}\n"
                                           f"wrdata @WAVE@ {VECTORS}", timeout=210)), skiprows=1)
    if data[-1, 0] < 0.9 - step / 4:
        raise RuntimeError(f"Incomplete {mode} simulation at {first} and {second} Hz")
    # Export period-synchronous windows for both gain and detector response.
    # A 2-ms minimum prevents window sizes of a few samples at high frequency.
    length = max(1 / first, .002)
    windows = np.arange(.32, .855, .005)
    result = []
    for begin in windows:
        time = np.linspace(begin, begin + length, 128, endpoint=False)
        points = np.array([np.interp(time, data[:, 0], volt) for volt in data[:, 1:].T])
        input_signal, pin4, primary, mix, *bands = points
        currents = (np.array(bands[:4]) - mix) / np.array(MIX_RESISTORS[mode])[:, None]
        result.append((mode, first, second, begin, length, np.std(input_signal),
                       np.std(pin4), 2 * np.std(primary), *np.std(currents, axis=1),
                       *np.mean(bands[4:], axis=1)))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ngspice", default="ngspice")
    parser.add_argument("--mode", choices=PROCESSING, nargs="+", default=list(PROCESSING))
    parser.add_argument("--case", choices=("burst", "multitone"), default="burst")
    parser.add_argument("--index", type=int, nargs="+", default=list(range(6)))
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    cases = BURSTS if args.case == "burst" else MULTITONE
    if any(i < 0 or i >= len(cases) for i in args.index):
        parser.error("Indexes must be between 0 and 5.")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("mode", "first_hz", "second_hz", "window_start_s", "window_length_s",
                     "input_v_rms", "pin4_v_rms", "line_v_rms",
                     *(f"band{i}_mix_a_rms" for i in range(1, 5)),
                     *(f"band{i}_cv_v" for i in range(1, 5))))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for rows in pool.map(lambda case: run(args.ngspice, case),
                             product(args.mode, (cases[i] for i in args.index))):
            writer.writerows(rows)
            sys.stdout.flush()


if __name__ == "__main__":
    main()
