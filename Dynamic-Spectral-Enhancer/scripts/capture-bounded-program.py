#!/usr/bin/env python3
"""Capture host-band SPICE waveforms for fitting and testing a bounded engine."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from io import StringIO
from itertools import product
from pathlib import Path
import math

import numpy as np
from scipy.signal import firwin, resample_poly

from ideal_audio import (BAND_CONTROLS, BAND_OUTPUTS, COMB_TONES, COMB_TOPS, MIX_RESISTORS, PROCESSING,
                         comb_program, make_deck, run_spice)


RATE = 44100
REFERENCE_RATE = RATE * 8
WINDOW_PADDING = 384
FILTERS = tuple(f"xbands.b{i}_filtered" for i in range(1, 5))
NODES = ("src", "input", "driver", "output2", "primary", "mix",
         *FILTERS, *BAND_OUTPUTS, *BAND_CONTROLS)
CONTROL_NODES = tuple(f"xbands.xband{i}.{node}" for i in range(1, 5)
                      for node in ("detector_in", "timing_cap", "gate_bootstrap",
                                   "fet_reference", "j01_gate", "j02_gate"))
SIGNALS = {
    "bass-step": ([(100, -46), (400, -49)], [(100, -22)], .36, .55),
    "vocal-step": ([(850, -46), (5000, -52)], [(5000, -24)], .36, .48),
    "bright-step": ([(850, -46), (15000, -54)], [(10000, -23), (15000, -35)], .36, .53),
    "mixed": ([(50, -42), (850, -40), (5000, -46), (10000, -49)],
              [(100, -24), (3000, -29), (15000, -38)], .35, .57),
    "holdout": ([(217, -45), (1373, -47), (7103, -46)],
                [(1373, -28), (7103, -27), (12413, -38)], .33, .52),
    "percussive": ([], [(74, -16), (193, -26), (619, -32), (1559, -36), (8011, -35)],
                   .21, .71),
    "dense": ([(53, -42), (119, -40), (235, -44), (451, -48), (937, -47), (1531, -43),
               (2789, -45), (5693, -46), (7417, -44), (9533, -50), (14617, -52), (18701, -53)],
              [(173, -26), (1079, -29), (3109, -30), (8293, -31), (17027, -39)], .31, .61),
    "drive-bass": ([(97, 0), (213, -9), (1073, -15)], [], 0, 0),
    "drive-bright": ([(853, -15), (4213, 0), (9173, -9), (17123, -20)], [], 0, 0),
    "pink-noise": ([], [], 0, 0),
}
DEFAULT_PROGRAMS = tuple(SIGNALS)
SIGNALS["shape-steps"] = ([], [], 0, 0)
for top in COMB_TOPS:
    for label, level in (("quiet", -42), ("driven", -30)):
        for kind, high_boost in (("flat", 0), ("bright", 6)):
            tones = [(hz, level) for hz in COMB_TONES[:-1]] + [(top, level + high_boost)]
            SIGNALS[comb_program(kind, label, top)] = (tones, [], 0, 0)


def expression(name):
    constant, changing, begin, end = SIGNALS[name]

    def multisine(tones, first_phase=0):
        return " + ".join(
            f"{math.sqrt(2)*.775*10**(level/20):.12g}*sin({2*math.pi*frequency:.15g}*time+{i*i*.217:.8g})"
            for i, (frequency, level) in enumerate(tones, start=first_phase)
        ) or "0"

    if name == "shape-steps":
        low = (73, 173, 419, 937, 1867, 2861)
        upper = (4373, 7321, 9613, 11827, 15121, 18041)
        low_gates, upper_gates = [], []
        for i, (level, tilt) in enumerate(((-49, -8), (-38, 3), (-26, -6), (-43, 10),
                                            (-28, 7), (-21, -7), (-33, 0))):
            start = .035 + .103 * i
            stop = start + .103
            gate = f".25*(1+tanh((time-{start:.6f})/.0009))*(1+tanh(({stop:.6f}-time)/.0009))"
            low_gates.append(f"{10**(level/20):.12g}*({gate})")
            upper_gates.append(f"{10**((level+tilt)/20):.12g}*({gate})")
        low_signal = multisine([(hz, 0) for hz in low])
        upper_signal = multisine([(hz, 0) for hz in upper], first_phase=len(low))
        return f"({low_signal})*({' + '.join(low_gates)})+({upper_signal})*({' + '.join(upper_gates)})"

    if name.startswith("drive-"):
        stages = []
        for i, level in enumerate((-66, -48, -36, -24, -12, -6, 0)):
            start = .095 * i + .035
            end = start + .095
            gain = 10**(level / 20)
            stages.append(f"{gain:.12g}*.25*(1+tanh((time-{start:.6f})/.0006))"
                          f"*(1+tanh(({end:.6f}-time)/.0006))")
        return f"({multisine(constant)})*({' + '.join(stages)})"

    if name == "percussive":
        envelope = f"exp(-max(time-{begin},0)/.037) * (1-exp(-max(time-{begin},0)/.0017))"
    else:
        envelope = f".25*(1+tanh((time-{begin})/.0004))*(1+tanh(({end}-time)/.0004))"
    return f"({multisine(constant)}) + ({envelope})*({multisine(changing)})"


def stimulus(name):
    if name != "pink-noise":
        return f"Bstim src 0 V={{{expression(name)}}}"
    # The actual PWL source is captured beside the outputs, so the comparison
    # runs the same waveform even across differences in SPICE timesteps.
    rate = 2 * RATE
    count = round(.84 * rate)
    time = np.arange(count) / rate
    frequency = np.fft.rfftfreq(count, 1 / rate)
    rng = np.random.default_rng(220441)
    amplitude = np.where((frequency >= 25) & (frequency <= 18000), 1/np.sqrt(np.maximum(1, frequency)), 0)
    voltage = np.fft.irfft(amplitude * np.exp(2j*np.pi*rng.random(len(frequency))), n=count)
    voltage *= .775 * 10**(-24/20) / np.std(voltage)
    gate = .25 * (1 + np.tanh((time - .22) / .003)) * (1 + np.tanh((.62 - time) / .003))
    voltage *= gate
    lines = ["Vstim src 0 PWL("]
    for start in range(0, count, 8):
        lines.append("+ " + " ".join(f"{t:.12g} {v:.12g}" for t, v in
                                    zip(time[start:start+8], voltage[start:start+8], strict=True)))
    lines.append("+ )")
    return "\n".join(lines)


def capture(task):
    ngspice, directory, mode, name, device_state = task
    deck = make_deck(mode).replace("Vin src 0 DC 0 AC 1", stimulus(name))
    length = round(.82 * RATE)
    padding = WINDOW_PADDING * (REFERENCE_RATE // RATE)
    count = length * (REFERENCE_RATE // RATE)
    step = 1 / REFERENCE_RATE
    stop = (count + padding) * step
    nodes = (*NODES, *CONTROL_NODES) if device_state else NODES
    vectors = " ".join(f"v({node})" for node in nodes)
    raw = run_spice(ngspice, deck, f"tran {step:.15g} {stop:.15g} 0 {step:.15g}\n"
                    f"wrdata @WAVE@ {vectors}", timeout=360)
    data = np.loadtxt(StringIO(raw), skiprows=1)
    if data[-1, 0] < stop - step / 4:
        raise RuntimeError(f"Incomplete SPICE program capture for {mode} {name}")
    uniform = np.arange(count + padding) * step
    waves = np.array([np.interp(uniform, data[:, 0], trace) for trace in data[:, 1:].T])
    kernel = firwin(4097, 21000, fs=REFERENCE_RATE, window=("kaiser", 10.0))
    host_waves = resample_poly(waves, 1, REFERENCE_RATE // RATE, axis=1, window=kernel)[:, :length]
    input_volts, card_in, driver, pin4, primary, mix = host_waves[:6]
    filters, band_voltage, control = host_waves[6:10], host_waves[10:14], host_waves[14:18]
    band_current = (band_voltage - mix) / np.array(MIX_RESISTORS[mode])[:, None]
    path = directory / f"{mode}-{name}.npz"
    states = {}
    if device_state:
        measured = host_waves[len(NODES):].reshape(4, 6, length)
        states = {
            "detector_input": measured[:, 0],
            "timing_cap_voltage": measured[:, 1],
            "bootstrap_voltage": measured[:, 2],
            "j01_vgs": measured[:, 4] - measured[:, 3],
            "j02_vgs": measured[:, 5] - measured[:, 3],
        }
    np.savez_compressed(path, rate=RATE, stimulus=input_volts, card_input=card_in, driver=driver,
                        pin4=pin4, line=2*primary, mix=mix, filters=filters,
                        band_current=band_current, control_voltage=control, **states)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--ngspice", default="ngspice")
    parser.add_argument("--mode", nargs="+", choices=PROCESSING, default=PROCESSING)
    parser.add_argument("--program", nargs="+", choices=SIGNALS, default=DEFAULT_PROGRAMS)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--device-state", action="store_true",
                        help="Also capture detector, bootstrap and both attenuator JFET voltages")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("Use at least one worker")
    args.directory.mkdir(parents=True, exist_ok=True)
    tasks = [(args.ngspice, args.directory, mode, name, args.device_state)
             for mode, name in product(args.mode, args.program)]
    with ProcessPoolExecutor(max_workers=args.jobs) as workers:
        for completed in workers.map(capture, tasks):
            print(completed, flush=True)


if __name__ == "__main__":
    main()
