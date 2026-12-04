#!/usr/bin/env python3
"""Measure steady-state gain, phase and K2–K20 of the powered Cat. 22 audio path."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from itertools import product
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

FIXTURE = Path(__file__).resolve().parent.parent / "spice/testbenches"
NODES = ("input", "output2", "line_output", "rail18")
PERIODS = 16
SAMPLES = 8192


def measure(executable, fixture, frequency, level, mode):
    voltage_rms = 0.3 * 10 ** (level / 20)
    peak = voltage_rms * math.sqrt(2)
    deck_text = fixture.replace("DC 0 AC 1", f"SIN(0 {peak:.12g} {frequency})")
    if mode == "direct":
        deck_text = deck_text.replace("Vencode send record 0",
                                      "Vencode send record 0\nVdirect record 0 0")

    window = PERIODS / frequency
    stop = math.ceil(max(0.35, window + 0.2) * frequency) / frequency
    start = stop - window
    step = min(15e-6, 1 / (frequency * 96))

    with TemporaryDirectory(prefix="cat22-audio-") as folder:
        path = Path(folder)
        waveform = path / "waveform.dat"
        deck = path / "measure.cir"
        vectors = " ".join(f"v({node})" for node in NODES)
        deck.write_text(deck_text + f""".control
set wr_singlescale
set wr_vecnames
set numdgt=12
tran {step:.12g} {stop:.12g} {start - step:.12g} {step:.12g}
wrdata {waveform} {vectors}
quit
.endc
.end
""", encoding="ascii")
        result = subprocess.run([executable, "-n", "-b", str(deck)], cwd=FIXTURE,
                                capture_output=True, text=True, timeout=180, check=True)
        if not waveform.exists():
            raise RuntimeError(f"{frequency} Hz {level} dB {mode}: {result.stderr[-1500:]}")
        data = np.loadtxt(waveform, skiprows=1)

    if data.ndim != 2 or data[-1, 0] < stop - step / 4:
        raise RuntimeError(f"Incomplete transient at {frequency} Hz {level} dB {mode}.")

    times = np.linspace(start, stop, SAMPLES, endpoint=False)
    samples = np.array([np.interp(times, data[:, 0], data[:, i + 1])
                        for i in range(len(NODES))])
    harmonic = np.fft.rfft(samples, axis=1)[:, np.arange(21) * PERIODS]
    output = []
    for node, components in zip(NODES, harmonic, strict=True):
        fundamental = components[1]
        if abs(fundamental) < 1e-12:
            raise RuntimeError(f"Missing fundamental at {node}, {frequency} Hz {level} dB {mode}.")
        rms = abs(fundamental) * math.sqrt(2) / SAMPLES
        transfer = fundamental / harmonic[0, 1]
        ratios = abs(components[2:]) / abs(fundamental)
        output.append((frequency, level, mode, node, rms, 20 * np.log10(abs(transfer)),
                       np.angle(transfer, deg=True), 100 * np.linalg.norm(ratios),
                       *np.maximum(-160, 20 * np.log10(np.maximum(ratios, 1e-8)))))
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ngspice", default="ngspice")
    parser.add_argument("--frequency", type=int, nargs="+", default=[100, 1000, 5000, 10000, 15000])
    parser.add_argument("--level", type=float, nargs="+", default=[-40, 4])
    parser.add_argument("--mode", choices=("encode", "direct"), nargs="+", default=["encode", "direct"])
    args = parser.parse_args()
    if any(frequency <= 0 for frequency in args.frequency):
        parser.error("Frequencies must be positive.")
    if any(not math.isfinite(level) for level in args.level):
        parser.error("Levels must be finite.")
    fixture = (FIXTURE / "powered-audio.cir").read_text(encoding="ascii").split(".control", 1)[0]
    csv_writer = csv.writer(sys.stdout, lineterminator="\n")
    csv_writer.writerow(("frequency_hz", "level_db_rel_300mv", "mode", "node", "fundamental_v_rms",
                         "gain_db", "phase_deg", "thd_pct",
                         *(f"k{i}_db_rel_fundamental" for i in range(2, 21))))
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs = [pool.submit(measure, args.ngspice, fixture, freq, level, mode)
                for freq, level, mode in product(args.frequency, args.level, args.mode)]
        for job in jobs:
            csv_writer.writerows(job.result())


if __name__ == "__main__":
    main()
