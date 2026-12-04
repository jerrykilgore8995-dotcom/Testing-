#!/usr/bin/env python3
"""Compare the change caused by +6 dB at 10 kHz in a flat multitone stimulus."""

import argparse
import csv
from io import StringIO
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.interpolate import PchipInterpolator

from ideal_audio import COMB_TONES, COMB_TOPS, PROCESSING, comb_program


RATE = 44100
FIRST = round(.55 * RATE)
LAST = round(.75 * RATE)


def coefficients(waveform, tones):
    phase = np.exp(-2j*np.pi*np.outer(np.arange(FIRST, LAST) / RATE, tones))
    return 2 * waveform[..., FIRST:LAST] @ phase / (LAST - FIRST)


def noncarrier_pct(waveform, tones):
    spectrum = np.fft.rfft(waveform[FIRST:LAST])
    indices = np.rint(np.asarray(tones) * (LAST - FIRST) / RATE).astype(int)
    carriers = np.linalg.norm(spectrum[indices])
    spectrum[indices] = 0
    spectrum[0] = 0
    return 100 * np.linalg.norm(spectrum) / carriers


def load(renderer, directory, mode, variant, level, tones, admittance, mix_to_line):
    path = directory / f"{mode}-{comb_program(variant, level, tones[-1])}.npz"
    with np.load(path) as reference:
        if int(reference["rate"]) != RATE or len(reference["stimulus"]) < LAST:
            raise ValueError(f"Invalid capture duration or rate in {path}")
        source = reference["stimulus"]
        raw_current = coefficients(reference["band_current"], tones)
        # Subtract the current that flows back from the shared summing
        # node using the same admittance used by the bounded fitting tool.
        norton = raw_current + admittance * coefficients(reference["mix"], tones)
        spice_line = reference["line"]
        spice = np.vstack((coefficients(spice_line, tones), mix_to_line * norton))
        controls = reference["control_voltage"][:, FIRST:LAST].mean(axis=1)
    result = subprocess.run([renderer, str(PROCESSING.index(mode)), "--branches"],
                            input="\n".join(map(str, source)), text=True, capture_output=True,
                            timeout=35, check=True)
    stats = dict(item.split("=") for item in result.stderr.split())
    delay = int(stats["latency_samples"])
    model = np.loadtxt(StringIO(result.stdout), delimiter=",").T
    if model.shape != (5, len(source)) or not np.isfinite(model).all() or model.shape[1] - delay < LAST:
        raise ValueError(f"Invalid bounded trace for {path}")
    model = model[:, delay:]
    spectrum = noncarrier_pct(spice_line, tones), noncarrier_pct(model[0], tones)
    return coefficients(source, tones), spice, coefficients(model, tones), controls, raw_current, spectrum


def change(flat, bright, minimum):
    if min(abs(flat), abs(bright)) <= minimum:
        return None
    return 20 * np.log10(abs(bright / flat))


def transfer(table, mode, tones):
    data = table[table["mode"] == mode]
    if not len(data):
        raise ValueError(f"Missing AC reference for {mode}")

    def sample(prefix):
        return np.array([
            PchipInterpolator(data["frequency_hz"], data[f"{prefix}{i}_real"])(tones)
            + 1j * PchipInterpolator(data["frequency_hz"], data[f"{prefix}{i}_imag"])(tones)
            for i in range(1, 5)])

    currents = sample("current")
    outputs = sample("band")
    # Infer the common gain from Norton current to line voltage, choosing
    # the branch with the best numerical signal at each frequency.
    column = np.arange(len(tones))
    branch = abs(currents).argmax(axis=0)
    return sample("admittance"), outputs[branch, column] / currents[branch, column]


def compare(renderer, directory, mode, level, ac, tones):
    admittance, mix_to_line = transfer(ac, mode, tones)
    flat_source, flat_spice, flat_model, flat_control, flat_current, flat_spectrum = load(
        renderer, directory, mode, "flat", level, tones, admittance, mix_to_line)
    bright_source, bright_spice, bright_model, bright_control, bright_current, bright_spectrum = load(
        renderer, directory, mode, "bright", level, tones, admittance, mix_to_line)
    for j, hz in enumerate(tones):
        input_change = change(flat_source[j], bright_source[j], 1e-9)
        expected = 6 if hz == tones[-1] else 0
        if input_change is None or abs(input_change - expected) > .03:
            raise ValueError(f"Unexpected input change at {hz} Hz in {mode} {level}: {input_change}")
        for row, name in enumerate(("line", "band1", "band2", "band3", "band4")):
            reference = change(flat_spice[row, j], bright_spice[row, j], 1e-8)
            model = change(flat_model[row, j], bright_model[row, j], 1e-8)
            flat_error = change(flat_spice[row, j], flat_model[row, j], 1e-8)
            bright_error = change(bright_spice[row, j], bright_model[row, j], 1e-8)
            flat_phase = None if flat_error is None else np.angle(flat_model[row, j]/flat_spice[row, j], deg=True)
            bright_phase = None if bright_error is None else np.angle(bright_model[row, j]/bright_spice[row, j], deg=True)
            change_error = None if model is None or reference is None else model - reference
            assessed = all(value is not None for value in (change_error, flat_phase, bright_phase))
            passed = (abs(flat_phase) <= 5 and abs(bright_phase) <= 5
                      and all(abs(10 ** (error / 20) - 1) <= .05
                              for error in (flat_error, bright_error, change_error))) if assessed else None
            if row == 0 and passed:
                passed = all(abs(model_ratio - reference_ratio) <= max(.001, .05 * reference_ratio)
                             for reference_ratio, model_ratio in (flat_spectrum, bright_spectrum))
            yield (mode, level, name, hz, input_change, reference, model,
                   change_error, flat_error, bright_error, flat_phase, bright_phase,
                   change(flat_current[row-1, j], bright_current[row-1, j], 1e-12) if row else None,
                   bright_control[row-1] - flat_control[row-1] if row else None,
                   *(flat_spectrum + bright_spectrum if row == 0 else (None,)*4),
                   "" if passed is None else int(passed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("renderer", type=Path)
    parser.add_argument("captures", type=Path)
    parser.add_argument("ac", type=Path, help="CSV from extract-bounded-linear.py")
    parser.add_argument("--mode", nargs="+", choices=PROCESSING, default=PROCESSING)
    parser.add_argument("--level", nargs="+", choices=("quiet", "driven"), default=("quiet", "driven"))
    parser.add_argument("--boost-frequency", type=int, choices=COMB_TOPS, default=COMB_TONES[-1])
    args = parser.parse_args()
    ac = np.genfromtxt(args.ac, names=True, delimiter=",", dtype=None, encoding="utf-8")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("mode", "level", "probe", "frequency_hz", "input_change_db",
                     "spice_change_db", "bounded_change_db", "change_error_db",
                     "flat_gain_error_db", "bright_gain_error_db", "flat_phase_error_deg",
                     "bright_phase_error_deg", "spice_loaded_current_change_db", "spice_cv_change_v",
                     "spice_flat_noncarrier_pct", "bounded_flat_noncarrier_pct",
                     "spice_bright_noncarrier_pct", "bounded_bright_noncarrier_pct",
                     "passed"))
    failed = False
    tones = (*COMB_TONES[:-1], args.boost_frequency)
    for mode in args.mode:
        for level in args.level:
            for row in compare(str(args.renderer.resolve()), args.captures, mode, level, ac, tones):
                writer.writerow(row)
                failed |= row[-1] == 0
            sys.stdout.flush()
    if failed:
        raise SystemExit(5)


if __name__ == "__main__":
    main()
