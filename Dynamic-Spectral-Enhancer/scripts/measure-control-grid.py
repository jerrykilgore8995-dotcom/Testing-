#!/usr/bin/env python3
"""Measure the SPICE fixture at each effective input drive and expand output trim."""

import argparse
from collections import deque
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
from io import StringIO
from itertools import product
import json
import math
from pathlib import Path
import shutil
import sys
from tempfile import NamedTemporaryFile

import numpy as np

from ideal_audio import BAND_CONTROLS, BAND_OUTPUTS, BENCH, MIX_RESISTORS, PROCESSING, make_deck, run_spice


NODES = ("src", "primary", "mix", *BAND_OUTPUTS, *BAND_CONTROLS)


@dataclass(frozen=True)
class Condition:
    mode: str
    frequency: int
    effective_db_u: Decimal


def trim(position):
    return Decimal("0.48") * (position - 50)


def tone_measurement(ngspice, condition, settle):
    mode, frequency, effective_db_u = (
        condition.mode, condition.frequency, condition.effective_db_u
    )
    peak = math.sqrt(2) * 0.775 * 10 ** (float(effective_db_u) / 20)
    deck = make_deck(mode).replace("DC 0 AC 1", f"SIN(0 {peak:.15g} {frequency})")
    periods = 8
    first = math.ceil(settle * frequency) / frequency
    stop = first + periods / frequency
    step = min(30e-6, 1 / (96 * frequency))
    vectors = " ".join(f"v({node})" for node in NODES)
    observation = run_spice(
        ngspice, deck,
        f"tran {step:.15g} {stop:.15g} {first-step:.15g} {step:.15g}\n"
        f"wrdata @WAVE@ {vectors}", timeout=360,
    )
    waveform = np.loadtxt(StringIO(observation), skiprows=1)
    if waveform[-1, 0] < stop - step / 4:
        raise RuntimeError(f"SPICE transient ended before the measurement window: {condition}")

    phases = 4096
    time = first + np.arange(phases) * periods / (frequency * phases)
    trace = np.array([np.interp(time, waveform[:, 0], node) for node in waveform[:, 1:].T])
    trace[1] *= 2   # Secondary of the ideal line transformer.
    currents = (trace[3:7] - trace[2]) / np.array(MIX_RESISTORS[mode])[:, None]
    spectrum = np.fft.rfft(np.vstack((trace[:2], currents)), axis=1)[:, periods*np.arange(21)]
    source_tone = spectrum[0, 1]
    if not abs(source_tone) > 1e-15:
        raise RuntimeError(f"Input fundamental fell below the measurement floor: {condition}")
    spectrum *= 2 / phases
    line = spectrum[1]
    fund = abs(line[1])
    in_band = min(20, (22049 // frequency))
    in_band_rms = np.linalg.norm(line[2:in_band + 1])
    full_rms = np.linalg.norm(line[2:])
    return (
        fund / math.sqrt(2),
        20 * np.log10(fund / abs(spectrum[0, 1])),
        np.angle(line[1] / spectrum[0, 1], deg=True),
        100 * in_band_rms / fund,
        100 * full_rms / fund,
        *(abs(tone) / math.sqrt(2) for tone in spectrum[2:, 1]),
        *trace[7:11].mean(axis=1),
        *(20*np.log10(max(abs(tone) / fund, 1e-10)) for tone in line[2:]),
        *(np.angle(tone * np.exp(-1j * k * np.angle(spectrum[0, 1])), deg=True)
          for k, tone in enumerate(line[2:], start=2)),
    )


def measure(task):
    ngspice, condition, settle, cache = task
    if cache is None:
        return condition, tone_measurement(ngspice, condition, settle)
    key = sha256(f"{condition.mode}:{condition.frequency}:{condition.effective_db_u.normalize()}".encode())
    path = cache / (key.hexdigest() + ".json")
    if path.is_file():
        return condition, json.loads(path.read_text())
    reading = tone_measurement(ngspice, condition, settle)
    partial = None
    try:
        with NamedTemporaryFile("w", dir=cache, delete=False) as stream:
            partial = Path(stream.name)
            json.dump(reading, stream, allow_nan=False)
        partial.replace(path)
    finally:
        if partial is not None:
            partial.unlink(missing_ok=True)
    return condition, reading


def cache_directory(directory, ngspice, settle):
    executable = shutil.which(ngspice)
    if executable is None:
        raise FileNotFoundError(ngspice)
    stamp = sha256(repr(settle).encode())
    files = [Path(executable), Path(__file__), Path(__file__).with_name("ideal_audio.py")]
    files.extend(sorted(path for path in BENCH.parent.rglob("*") if path.is_file()
                        and path.suffix.lower() in (".cir", ".inc", ".lib", ".sub", ".mod")))
    for path in files:
        stamp.update(path.name.encode())
        stamp.update(sha256(path.read_bytes()).digest())
    cache = directory / stamp.hexdigest()
    cache.mkdir(parents=True, exist_ok=True)
    return cache


def coarse_to_fine(levels):
    """Cover the drive range early while retaining every requested level."""
    if not levels:
        return
    yield levels[0]
    if len(levels) == 1:
        return
    yield levels[-1]
    intervals = deque([(0, len(levels) - 1)])
    while intervals:
        low, high = intervals.popleft()
        center = (low + high) // 2
        if center != low:
            yield levels[center]
            intervals.extend(((low, center), (center, high)))


def expand(condition, reading, controls, output_positions):
    volts, gain, *invariant = reading
    for level, input_position in controls:
        for output_position in output_positions:
            output_db = float(trim(output_position))
            yield (
                condition.mode, condition.frequency, level, input_position, output_position,
                condition.effective_db_u,
                volts * 10 ** (output_db / 20), gain + output_db + float(trim(input_position)),
                *invariant,
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ngspice", default="ngspice")
    parser.add_argument("--mode", nargs="+", choices=PROCESSING, default=PROCESSING)
    parser.add_argument("--frequency", nargs="+", type=int,
                        default=(30, 50, 100, 850, 1000, 3000, 5000, 10000, 15000, 20000))
    parser.add_argument("--level", nargs="+", type=Decimal, default=tuple(map(Decimal, (-60, -48, -36, -24))))
    parser.add_argument("--input-position", nargs="+", type=int, default=range(101))
    parser.add_argument("--output-position", nargs="+", type=int, default=range(101))
    parser.add_argument("--settle", type=float, default=.35)
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--cache", type=Path, help="Reuse completed SPICE captures across sweeps")
    args = parser.parse_args()
    if any(f < 20 or f > 20000 for f in args.frequency):
        parser.error("Use audio-band frequencies between 20 Hz and 20 kHz")
    if any(not level.is_finite() for level in args.level):
        parser.error("Use finite input levels")
    if any(not 0 <= pos <= 100 for pos in (*args.input_position, *args.output_position)):
        parser.error("Control positions must be integers between 0 and 100")
    if args.jobs < 1 or not math.isfinite(args.settle) or args.settle <= 0:
        parser.error("Use a positive worker count and settling interval")

    controls = {}
    for level, position in product(args.level, args.input_position):
        controls.setdefault(level + trim(position), []).append((level, position))
    conditions = [Condition(mode, frequency, effective_level)
                  for effective_level, frequency, mode in product(coarse_to_fine(sorted(controls)),
                                                                  args.frequency, args.mode)]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("mode", "frequency_hz", "source_db_u", "input_position_pct", "output_position_pct",
                     "effective_db_u", "trimmed_line_v_rms", "trimmed_gain_db", "phase_deg",
                     "in_band_thd_pct", "analog_k2_to_k20_thd_pct",
                     *(f"band{i}_mix_a_rms" for i in range(1, 5)),
                     *(f"band{i}_cv_v" for i in range(1, 5)),
                     *(f"k{i}_normalized_dbfs" for i in range(2, 21)),
                     *(f"k{i}_phase_deg" for i in range(2, 21))))
    print(f"{len(conditions)} SPICE captures for "
          f"{len(args.mode)*len(args.frequency)*len(args.level)*len(args.input_position)*len(args.output_position)}"
          " control combinations", file=sys.stderr, flush=True)
    cache = cache_directory(args.cache, args.ngspice, args.settle) if args.cache else None
    tasks = ((args.ngspice, case, args.settle, cache) for case in conditions)
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for condition, reading in pool.map(measure, tasks):
            writer.writerows(expand(condition, reading, controls[condition.effective_db_u], args.output_position))
            sys.stdout.flush()


if __name__ == "__main__":
    main()
