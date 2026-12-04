#!/usr/bin/env python3
"""Fit the physical linear-step defect at the circuit nodes for offline experiments."""

import argparse
import os
from pathlib import Path

# A sequence of small 371-node solves is faster without BLAS thread startup.
os.environ["OPENBLAS_NUM_THREADS"] = "1"

import numpy as np
from scipy import linalg


HALF_LENGTH = 80
RANK = 14
MODES = ("stock", "vocal", "boom")


def read_linearization(path):
    with path.open("rb") as stream:
        counts = np.fromfile(stream, dtype="<i4", count=4)
        if len(counts) != 4:
            raise ValueError(f"Incomplete linearization header in {path}")
        n, in_node, pin4, primary = map(int, counts)
        values = np.fromfile(stream, dtype="<f8")
    if n < 1 or len(values) != n * (2 * n + 1) or not np.isfinite(values).all():
        raise ValueError(f"Invalid linearization in {path}")
    if any(not 0 <= node < n for node in (in_node, pin4, primary)):
        raise ValueError(f"Invalid probe node in {path}")
    size = n * n
    return values[:size].reshape(n, n), values[size:2 * size].reshape(n, n), values[2 * size:], primary


def calculate(path, rate, method):
    conductance, charge, source, primary = read_linearization(path)
    passband = np.unique(np.r_[0, np.geomspace(20, 2000, 90), np.linspace(2000, 20000, 365),
                              850, 5000, 10000, 15000])
    frequencies = np.r_[passband, np.linspace(20010, 22050, 80)]
    omega = 2 * np.pi * frequencies
    taps = np.arange(-HALF_LENGTH, HALF_LENGTH + 1)
    phase = omega / rate
    basis = np.exp(-1j * phase[:, None] * taps)
    weights = np.r_[15., np.ones(len(passband) - 1), np.full(80, .1)][:, None]
    design = np.r_[weights * basis.real, weights * basis.imag, 1e-4 * np.eye(len(taps))]
    if method == "trapezoidal":
        derivative = 2j * rate * np.tan(phase / 2)
    else:
        z = np.exp(-1j * phase)
        derivative = rate * (1.5 - 2 * z + .5 * z * z)
    target = np.zeros((len(frequencies), len(source)), dtype=complex)
    reference = []
    for i, w in enumerate(omega):
        hz = frequencies[i]
        if hz >= 21950:
            continue
        continuous = linalg.solve(conductance + 1j * w * charge, source)
        edge = 1.0 if hz <= 20000 else .5 + .5 * np.cos(np.pi * (hz - 20000) / 1950)
        # This is a nodal-current residual, (s_discrete - s) C V.
        # It enters the KCL solve at the capacitor nodes.
        target[i] = edge * (derivative[i] - 1j * w) * (charge @ continuous)
        if hz <= 20000:
            reference.append(continuous[primary])
    fit = linalg.lstsq(design, np.r_[weights * target.real, weights * target.imag,
                                  np.zeros((len(taps), len(source)))])[0]
    scale = np.maximum(np.linalg.norm(target, axis=0), 1e-12)
    left, singular, right = linalg.svd(fit / scale, full_matrices=False)
    filters = left[:, :RANK] * singular[:RANK]
    inject = right[:RANK] * scale
    result = (basis @ filters) @ inject
    difference = []
    for i, expected in enumerate(reference):
        if frequencies[i] < 1 or abs(expected) < 1e-12:
            continue
        corrected = linalg.solve(conductance + derivative[i] * charge, source + result[i])[primary]
        ratio = corrected / expected
        difference.append((abs(20 * np.log10(abs(ratio))), abs(np.angle(ratio, deg=True))))
    return filters.T, inject.T, np.max(difference, axis=0)


def write_array(output, values, name):
    rows, columns = values.shape
    print(f"inline constexpr double {name}[{rows}][{columns}] = {{", file=output)
    for row in values:
        print("    {" + ", ".join(format(x, ".16g") for x in row) + "},", file=output)
    print("};", file=output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("linearizations", nargs=3, type=Path, metavar="MODE_BIN")
    parser.add_argument("--rate", type=int, choices=(44100, 88200), default=44100)
    parser.add_argument("--method", choices=("trapezoidal", "bdf2"), default="trapezoidal")
    args = parser.parse_args()
    profiles = [calculate(file, args.rate, args.method) for file in args.linearizations]
    with args.output.open("w", encoding="ascii") as output:
        print("#pragma once\nnamespace dse::defect {", file=output)
        print(f"inline constexpr int sampleRate = {args.rate};", file=output)
        print(f"inline constexpr bool trapezoidal = {str(args.method == 'trapezoidal').lower()};",
              file=output)
        print(f"inline constexpr int unknowns = {profiles[0][1].shape[0]};", file=output)
        print(f"inline constexpr int taps={2 * HALF_LENGTH + 1}, delay={HALF_LENGTH}, rank={RANK};",
              file=output)
        for i, (filters, inject, error) in enumerate(profiles):
            write_array(output, filters, f"filter{i}")
            write_array(output, inject, f"inject{i}")
            print(f"{MODES[i]} linear primary error {error[0]:.5f} dB and {error[1]:.5f} degrees")
        print("inline constexpr const double (*filters[])[taps]={filter0,filter1,filter2};", file=output)
        print("inline constexpr const double (*injections[])[rank]={inject0,inject1,inject2};\n}", file=output)


if __name__ == "__main__":
    main()
