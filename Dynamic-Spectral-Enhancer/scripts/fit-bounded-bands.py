#!/usr/bin/env python3
"""Fit branch dynamics to offline SPICE current and detector waveforms."""

import argparse
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.interpolate import PchipInterpolator
from scipy.optimize import lsq_linear

from ideal_audio import PROCESSING
from band4_spectral_fit import CONTEXT_SECONDS, SPECTRAL_TAPS, fit as fit_band4_spectral, spectral_context


RATE = 44100
DELAY = 128
TAPS = 1024
KNOTS = np.arange(-78., 13., 6.)
SETTLING = 2048
FIT_CASES = ("bass-step", "vocal-step", "bright-step", "dense")
HOLDOUTS = ("holdout", "percussive")


def kernel(frequencies, transfer):
    size = 16384
    target = np.fft.rfftfreq(size, 1 / RATE)
    f = np.r_[0, frequencies]
    h = np.r_[0, transfer]
    h = PchipInterpolator(f, h.real)(target) + 1j * PchipInterpolator(f, h.imag)(target)
    edge = target >= 20000
    h[edge] *= (1 + np.cos(np.pi * (target[edge] - 20000) / (RATE / 2 - 20000))) / 2
    impulse = np.roll(np.fft.irfft(h), DELAY)[:TAPS]
    # Fade only the far tail. The reconstruction delay leaves the leading
    # portion available for actual measured in-band phase correction.
    impulse[-128:] *= (1 + np.cos(np.linspace(0, np.pi, 128))) / 2
    return impulse


def profile(archive, mode):
    table = archive[archive["mode"] == mode]
    if not len(table):
        raise ValueError(f"No SPICE AC transfer for {mode}")
    names = ("direct", *(f"band{i}" for i in range(1, 5)),
             *(f"detector{i}" for i in range(1, 5)), *(f"current{i}" for i in range(1, 5)),
             *(f"admittance{i}" for i in range(1, 5)))
    transfer = [table[f"{name}_real"] + 1j*table[f"{name}_imag"] for name in names]
    # The second response per branch is its quadrature component. It lets
    # the fit preserve measured phase movement as the feedback bias changes.
    transfer.extend(1j*curve for curve in transfer[1:5] + transfer[9:13])
    return np.stack([kernel(table["frequency_hz"], h) for h in transfer])


def features(probe, attack, release):
    positive = np.maximum(probe, 0)
    # The physical rectifier has two arms. The DC-free audio probe is
    # available as a small-signal SPICE transfer for each branch.
    envelope = np.abs(probe) + .25 * positive
    a = np.exp(-1 / (RATE * attack))
    r = np.exp(-1 / (RATE * release))
    fast = signal.lfilter([1-a], [1, -a], envelope)
    slow = signal.lfilter([1-r], [1, -r], envelope)
    log_env = 20 * np.log10(np.maximum(np.maximum(fast, slow), 1e-8))
    return np.maximum(0, 1 - abs(log_env[:, None].clip(KNOTS[0], KNOTS[-1]) - KNOTS) / 6)


def aligned(wave):
    return np.pad(wave[..., :-DELAY], [(0, 0)] * (wave.ndim - 1) + [(DELAY, 0)])


def quiescent_bias(path):
    quiet = slice(1024, 1400)
    with np.load(path) as wave:
        if np.max(abs(wave["stimulus"][quiet])) > 1e-7:
            raise ValueError(f"{path} is active in the quiescent reference window")
        return (wave["band_current"][:, quiet].mean(axis=1), wave["line"][quiet].mean(),
                wave["mix"][quiet].mean())


def load_program(path, taps, bias=None):
    with np.load(path) as wave:
        stimulus = wave["stimulus"]
        current = wave["band_current"]
        line = wave["line"]
        mix = wave["mix"]
        if bias is None:
            initial = slice(1024, 1536)
            bias = current[:, initial].mean(axis=1), line[initial].mean(), mix[initial].mean()
    current_bias, line_bias, mix_bias = bias
    measured = aligned(current - current_bias[:, None])
    line = aligned(line - line_bias)
    mix = mix - mix_bias
    measured += signal.fftconvolve(mix[None, :], taps[13:17], axes=-1)[:, :len(stimulus)]
    model = signal.fftconvolve(stimulus[None, :], taps, axes=-1)[:, :len(stimulus)]
    return model, measured, line


def fit_gain(programs, band, balance_levels):
    channels = [(model[5+band], model[9+band], model[21+band], measured[band])
                for model, measured, _ in programs]
    count = len(KNOTS)
    default = np.r_[np.ones(count), np.zeros(count)]
    if all(np.max(abs(y)) < 1e-10 for *_, y in channels):
        return .01, .1, default
    best = None
    for attack in (.001, .003, .008, .016):
        for release in (.03, .075, .15):
            design, observed = [], []
            for detector, current, quadrature, measured in channels:
                stencil = features(detector, attack, release)
                idx = slice(SETTLING, None, 4)
                # Balance quiet and driven intervals. Without this, the
                # strongest examples dominate the low-level enhancement fit.
                weight = np.ones_like(current[idx])
                if balance_levels:
                    norm = np.sqrt(signal.lfilter([.006], [1, -.994], measured**2))[idx]
                    weight = 1 / np.maximum(norm, max(np.max(norm) * .008, 1e-10))
                design.append(weight[:, None] * np.hstack((current[idx, None] * stencil[idx],
                                                          quadrature[idx, None] * stencil[idx])))
                observed.append(weight * measured[idx])
            matrix, target = np.concatenate(design), np.concatenate(observed)
            # Gain maps have support only at excited levels. Penalize
            # unsupported changes and force unity at the noise-floor knot.
            scale = max(np.linalg.norm(matrix) / len(KNOTS), 1e-12)
            regularizer = scale * .025 * np.eye(2 * count)
            regularizer[0, 0] *= 10
            regularizer[count, count] *= 10
            result = lsq_linear(np.vstack((matrix, regularizer)),
                                np.r_[target, regularizer @ default],
                                bounds=(np.r_[np.zeros(count), -np.ones(count)],
                                        np.r_[np.full(count, 2), np.ones(count)]))
            error = np.linalg.norm(matrix @ result.x - target)
            if best is None or error < best[0]:
                best = (error, attack, release, result.x)
    return best[1:]


def drive(model, settings):
    result = model[0].copy()
    for band, (attack, release, coefficients) in enumerate(settings):
        basis = features(model[5+band], attack, release)
        gain, phase = np.split(coefficients, 2)
        result += model[1+band] * (basis @ gain) + model[17+band] * (basis @ phase)
    return result


def emit_header(path, tap_banks, coefficients, spectral_band4=()):
    def initializer(value):
        if isinstance(value, (list, tuple, np.ndarray)):
            return "{" + ", ".join(map(initializer, value)) + "}"
        return f"{value:.14e}"

    with path.open("w", encoding="ascii") as out:
        print("#pragma once\nnamespace dse::bounded::fit {", file=out)
        print(f"inline constexpr int sampleRate = {RATE}, taps = {TAPS}, delay = {DELAY};", file=out)
        print(f"inline constexpr int knots = {len(KNOTS)};", file=out)
        print(f"inline constexpr double minimumDb = {KNOTS[0]}, intervalDb = 6;", file=out)
        print("inline constexpr double kernels[3][13][taps] = {", file=out)
        for bank in tap_banks:
            print("    " + initializer(np.concatenate((bank[:9], bank[17:21]))) + ",", file=out)
        print("};\ninline constexpr double dynamics[3][4][2 + 2 * knots] = {", file=out)
        for settings in coefficients:
            print("    " + initializer([[attack, release, *gain] for attack, release, gain in settings]) + ",",
                  file=out)
        print("};", file=out)
        if spectral_band4:
            print("#define CAT22_BAND4_SPECTRAL_FIT 1", file=out)
            smoothing = -np.expm1(-1 / (CONTEXT_SECONDS * RATE))
            print(f"inline constexpr double band4Smoothing = {smoothing:.16e};", file=out)
            print(f"inline constexpr double band4SpectralKernels[3][2][{SPECTRAL_TAPS}] = "
                  + initializer([bank for bank, _ in spectral_band4]) + ";", file=out)
            print("inline constexpr double band4SpectralWeights[3][4][knots] = "
                  + initializer([fit for _, fit in spectral_band4]) + ";", file=out)
        print("}", file=out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ac", type=Path)
    parser.add_argument("captures", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--training-extra", nargs="*", default=())
    parser.add_argument("--balance-levels", action="store_true")
    parser.add_argument("--bias-reference", metavar="PROGRAM",
                        help="Use the silent opening of this SPICE program as the circuit bias")
    parser.add_argument("--band4-spectral-fit", action="store_true",
                        help="Fit the upper band 4 Norton-current residual across spectral balances")
    parser.add_argument("--band4-extra", nargs="*", default=(),
                        help="Additional training captures for the band 4 residual only")
    args = parser.parse_args()
    if args.band4_extra and not args.band4_spectral_fit:
        parser.error("--band4-extra requires --band4-spectral-fit")
    archive = np.genfromtxt(args.ac, names=True, delimiter=",", dtype=None, encoding="utf-8")
    taps = [profile(archive, mode) for mode in PROCESSING]
    modes = []
    spectral = []
    for mode, bank in zip(PROCESSING, taps, strict=True):
        bias = quiescent_bias(args.captures / f"{mode}-{args.bias_reference}.npz") if args.bias_reference else None
        paths = [args.captures / f"{mode}-{case}.npz" for case in (*FIT_CASES, *args.training_extra)]
        programs = [load_program(path, bank, bias) for path in paths]
        settings = [fit_gain(programs, band, args.balance_levels) for band in range(4)]
        modes.append(settings)
        if args.band4_spectral_fit:
            extra_paths = [args.captures / f"{mode}-{case}.npz" for case in args.band4_extra]
            extra = [load_program(path, bank, bias) for path in extra_paths]
            stimuli = []
            for path in paths + extra_paths:
                with np.load(path) as wave:
                    stimuli.append(wave["stimulus"])
            spectral.append(fit_band4_spectral(archive[archive["mode"] == mode], programs + extra, stimuli,
                                               settings[3], kernel, features, RATE, SETTLING, DELAY))
        for case in HOLDOUTS:
            path = args.captures / f"{mode}-{case}.npz"
            model, _, measured = load_program(path, bank, bias)
            prediction = drive(model, settings)
            if args.band4_spectral_fit:
                filters, weights = spectral[-1]
                with np.load(path) as wave:
                    source = wave["stimulus"]
                perturbed = signal.fftconvolve(source[None, :], filters, axes=1)[:, :len(source)]
                stencil = features(model[8], *settings[3][:2])
                gains = weights @ stencil.T
                context = spectral_context(model, RATE)
                prediction += perturbed[0] * (gains[0] + context*gains[1])
                prediction += perturbed[1] * (gains[2] + context*gains[3])
            idx = slice(SETTLING, -DELAY)
            relative = np.linalg.norm(prediction[idx] - measured[idx]) / np.linalg.norm(measured[idx])
            print(f"{mode},{case},{100 * relative:.6f}", flush=True)
    emit_header(args.output, taps, modes, spectral)


if __name__ == "__main__":
    main()
