#!/usr/bin/env python3
"""Separate the Cat. 22's direct transfer and four branch contributions in SPICE."""

import argparse
import csv
from io import StringIO
import sys

import numpy as np

from ideal_audio import BAND_OUTPUTS, MIX_RESISTORS, PROCESSING, make_deck, run_spice


def ac(ngspice, deck):
    nodes = ("src", "driver", "primary", "mix", *BAND_OUTPUTS,
             *(f"xbands.xband{i}.detector_in" for i in range(1, 5)))
    vectors = " ".join(f"v({node})" for node in nodes)
    table = np.loadtxt(StringIO(run_spice(ngspice, deck, f"ac dec 100 1 40000\nwrdata @WAVE@ {vectors}")),
                       skiprows=1)
    volts = (table[:, 1::2] + 1j * table[:, 2::2]).T
    return table[:, 0], volts


def split(ngspice, mode, control=None):
    deck = make_deck(mode)
    if control is not None:
        band, voltage = control
        deck += f"\nVfrozen xbands.b{band}_cv_out 0 {voltage:.12g}\n"
    test_deck = deck.replace("Vin src 0 DC 0 AC 1",
                             "Vin src 0 DC 0 AC 0\nImix 0 mix DC 0 AC 1")
    frequencies, source = ac(ngspice, deck)
    current_freqs, injected = ac(ngspice, test_deck)
    if not np.array_equal(current_freqs, frequencies):
        raise RuntimeError(f"SPICE AC grids differ for {mode}")

    def mix_currents(voltages):
        return (voltages[4:8] - voltages[3]) / np.array(MIX_RESISTORS[mode])[:, None]

    # Each resistor current contains both the branch drive and the return
    # current due to common mix-node voltage. Isolate the Norton drive
    # by measuring that return term with the input source grounded.
    admittance = -mix_currents(injected) / injected[3]
    currents = (mix_currents(source) + admittance * source[3]) / source[0]
    bands = 2 * injected[2] * currents
    combined = 2 * source[2] / source[0]
    direct = combined - bands.sum(axis=0)
    for i, frequency in enumerate(frequencies):
        parts = (direct[i], *bands[:, i], combined[i], *currents[:, i],
                 *source[8:12, i] / source[0, i], *admittance[:, i])
        yield mode, frequency, *(number for part in parts for number in (part.real, part.imag))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ngspice", default="ngspice")
    parser.add_argument("--mode", nargs="+", choices=PROCESSING, default=PROCESSING)
    parser.add_argument("--frozen-band", type=int, choices=(1, 2, 3, 4))
    parser.add_argument("--control-voltage", type=float)
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    parts = ("direct", *(f"band{i}" for i in range(1, 5)), "line",
             *(f"current{i}" for i in range(1, 5)), *(f"detector{i}" for i in range(1, 5)),
             *(f"admittance{i}" for i in range(1, 5)))
    writer.writerow(("mode", "frequency_hz", *(f"{part}_{component}"
                     for part in parts
                     for component in ("real", "imag"))))
    if (args.frozen_band is None) != (args.control_voltage is None):
        parser.error("Specify the band and voltage together for a frozen-control measurement")
    if args.control_voltage is not None and not 2.8 <= args.control_voltage <= 7.0:
        parser.error("Use a control voltage from 2.8 to 7 V for this fixture")
    control = None if args.frozen_band is None else (args.frozen_band, args.control_voltage)
    for mode in args.mode:
        writer.writerows(split(args.ngspice, mode, control))


if __name__ == "__main__":
    main()
