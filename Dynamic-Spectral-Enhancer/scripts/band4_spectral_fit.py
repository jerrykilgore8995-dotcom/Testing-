"""Fit a bandwidth-limited correction to the measured band 4 Norton drive."""

import numpy as np
from scipy import signal
from scipy.linalg import solve


CONTEXT_SECONDS = .008
SPECTRAL_TAPS = 256


def shoulder(frequency):
    # Leave the lower bands' crossover region alone and lift the fitting
    # degrees of freedom gradually into band 4's upper response.
    t = np.clip((frequency - 3300) / 2200, 0, 1)
    return t*t*(3 - 2*t)


def smooth_rectified(samples, rate):
    decay = np.exp(-1 / (CONTEXT_SECONDS * rate))
    return signal.lfilter([1-decay], [1, -decay], np.abs(samples))


def spectral_context(model, rate):
    high = smooth_rectified(model[8], rate)
    low = smooth_rectified(model[5] + model[6], rate)
    return np.clip(np.log((high + 1e-7) / (low + 1e-7)) / 3, -1, 1)


def fit(table, programs, stimuli, settings, kernel, features, rate, settling, delay):
    """Fit the remaining measured current with upper-band filter and envelope terms."""
    frequency = table["frequency_hz"]
    attack, release, original = settings
    knots = len(original) // 2
    transfer = {}
    for name in ("current4", "band4"):
        value = table[f"{name}_real"] + 1j * table[f"{name}_imag"]
        high = value * shoulder(frequency)
        response = np.stack([kernel(frequency, h) for h in (high, 1j*high)])
        retained = response[:, :SPECTRAL_TAPS]
        if np.any(np.abs(response[:, SPECTRAL_TAPS:]).sum(axis=1)
                  > .001 * np.abs(response).sum(axis=1)):
            raise ValueError(f"Band 4 {name} impulse tail exceeds the truncation budget")
        transfer[name] = retained
    if np.max(np.abs(transfer["band4"])) < 1e-8:
        return transfer["band4"], np.zeros((4, knots))

    sample = slice(settling, -delay, 4)
    matrix, target = [], []
    for (model, measured, _), source in zip(programs, stimuli, strict=True):
        stencil = features(model[8], attack, release)
        context = spectral_context(model, rate)
        weights = np.column_stack((stencil, stencil * context[:, None]))[sample]
        probe = signal.fftconvolve(source[None, :], transfer["current4"], axes=1)[:, :len(source)]
        residual = (measured[3] - model[12]*(stencil @ original[:knots])
                    - model[24]*(stencil @ original[knots:]))
        bins = np.fft.rfftfreq(len(source), 1 / rate)
        residual = np.fft.irfft(np.fft.rfft(residual)*shoulder(bins), n=len(source))
        current = measured[3]
        rms = np.sqrt(signal.lfilter([.004], [1, -.996], current**2))
        balance = 1 / np.maximum(rms[sample], max(np.max(np.abs(current)) * .005, 1e-10))
        matrix.append(np.column_stack((probe[0, sample, None]*weights,
                                        probe[1, sample, None]*weights)) * balance[:, None])
        target.append(residual[sample]*balance)

    design, target = np.vstack(matrix), np.concatenate(target)
    gram = design.T @ design
    normalization = np.sqrt(np.maximum(1e-16, np.diag(gram)))
    gram /= np.outer(normalization, normalization)
    gram.flat[::len(gram)+1] += .01
    rhs = (design.T @ target) / normalization
    weights = solve(gram, rhs, assume_a="pos") / normalization
    return transfer["band4"], weights.reshape(4, knots)
