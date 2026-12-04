#!/usr/bin/env python3
"""Measure the stock card transfer at the Cat. 35 record/direct/play stimulus."""

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import math
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

FIXTURE = Path(__file__).resolve().parent.parent / "spice/testbenches"
MEASUREMENTS = ("source_dc", "source_rms", "output_mean", "output_dc", "output_rms")
FREQ_HZ = 850
WINDOW_SECONDS = 20 / FREQ_HZ
SETTLE_SECONDS = 0.60
MODE_NETS = {
    "encode": "Vencode send record 0\nVrec rec_interlock 0 24",
    "direct": "Vencode send record 0\nVdirect record 0 0\nVrec rec_interlock 0 24",
    "decode": "Vdecode send decode 0\nVrec rec_interlock 0 0",
}
EXPECTED_MV = {"encode": (15.0, 17.0), "direct": (4.8, 5.2), "decode": (1.5, 1.7)}
COMPRESSOR_WINDOWS = {2: (16, 18), 10: (55, 63), 40: (67, 77)}


def run_deck(executable, deck, base, source_node, output_node):
    stop_time = SETTLE_SECONDS + WINDOW_SECONDS
    span = f"from={SETTLE_SECONDS:.12g} to={stop_time:.12g}"
    base += f""".control
tran 15u {stop_time:.12g} 0 15u
let source_delta = v({source_node}) - v({source_node})[0]
let output_delta = v({output_node}) - v({output_node})[0]
meas tran source_dc avg source_delta {span}
meas tran source_rms rms source_delta {span}
meas tran output_mean avg output_delta {span}
meas tran output_rms rms output_delta {span}
let output_dc = output_mean + v({output_node})[0]
print output_dc
quit
.endc
.end
"""
    deck.write_text(base, encoding="ascii")
    result = subprocess.run(
        [executable, "-n", "-b", str(deck)],
        cwd=FIXTURE,
        capture_output=True,
        check=True,
        text=True,
        timeout=120,
    )
    values = {}
    for metric in MEASUREMENTS:
        match = re.search(rf"^{metric}\s+=\s+([+-]?[0-9.eE+-]+)", result.stdout, re.MULTILINE)
        if not match:
            raise RuntimeError(f"Missing {metric} in {deck.name}:\n{result.stdout}\n{result.stderr}")
        values[metric] = float(match[1])

    def ac_mv(point):
        return math.sqrt(max(0.0, values[point + "_rms"] ** 2 - values["output_mean" if point == "output" else "source_dc"] ** 2)) * 1000

    return ac_mv("source"), ac_mv("output"), values["output_dc"] * 1000


def measure(executable, directory, mode, rms_mv, fixture):
    base = (FIXTURE / fixture).read_text(encoding="ascii").split(".control", 1)[0]
    base = base.replace("Vrec rec_interlock 0 24\n", "")
    base = base.replace("Vencode send record 0", MODE_NETS[mode])
    peak = math.sqrt(2) * rms_mv / 1000
    base = base.replace("DC 0 AC 1", f"SIN(0 {peak:.12g} {FREQ_HZ})")
    source, output, dc = run_deck(executable, directory / f"{rms_mv}-{mode}.cir", base,
                                  "input", "output2")
    return (
        mode, FREQ_HZ, rms_mv, f"{source:.6f}", f"{output:.6f}", f"{dc:.6f}",
    )


def measure_compressor(executable, directory, band, rms_mv, fixture):
    base = (FIXTURE / fixture).read_text(encoding="ascii").split(".control", 1)[0]
    if fixture != "band-calibration.cir":
        base = base.replace("Vrec rec_interlock 0 24\n", "")
        base = base.replace("Vencode send record 0", MODE_NETS["direct"])
    input_node = f"b{band}_in"
    output_node = f"b{band}_out"
    peak = math.sqrt(2) * rms_mv / 1000
    base += f"""
* Drive the DC-biased tester input with an AC voltage source.
Vtest test_signal 0 SIN(0 {peak:.12g} {FREQ_HZ})
Ctest test_signal {input_node} 100u
* Approximated Cat. 35 AC input load, including the blocking capacitors.
C900 {output_node} test_coupled 15u
C901 test_coupled test_load 33u
R901 test_load 0 4.99k
"""
    deck = directory / f"band-{band}-{rms_mv}.cir"
    source, output, dc = run_deck(executable, deck, base, input_node, output_node)
    lower, upper = COMPRESSOR_WINDOWS[rms_mv]
    return (band, FREQ_HZ, rms_mv, f"{source:.6f}", f"{output:.6f}", f"{dc / 1000:.6f}",
            lower, upper, lower <= output <= upper, 6 <= dc / 1000 <= 8)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ngspice", default="ngspice")
    parser.add_argument("--mv", type=float, nargs="+", default=[3.0], help="Input generator RMS in mV")
    parser.add_argument("--compressors", action="store_true", help="Measure each band test point")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--isolated-bands", action="store_true",
                       help="Use the fixed-rail compressor fixture")
    scope.add_argument("--module-audio", action="store_true",
                       help="Use the fixed-rail audio path and measure pin 4")
    scope.add_argument("--powered-audio", action="store_true",
                       help="Use the discrete regulator and line stage with tone disabled")
    scope.add_argument("--ideal-rail", action="store_true",
                       help="Use the ideal-rail audio reference with the line amplifier loaded")
    args = parser.parse_args()
    if any(not math.isfinite(level) or level <= 0 for level in args.mv):
        parser.error("Input levels must be positive finite values.")
    csv_writer = csv.writer(sys.stdout, lineterminator="\n")
    fixture = "stock-card.cir"
    if args.module_audio:
        fixture = "module-audio-calibration.cir"
    if args.powered_audio:
        fixture = "powered-audio.cir"
    if args.ideal_rail:
        fixture = "ideal-rail-audio.cir"
    if args.compressors or args.isolated_bands:
        if args.isolated_bands:
            fixture = "band-calibration.cir"
        csv_writer.writerow(("band", "frequency_hz", "generator_mv_rms", "test_in_mv_rms",
                             "test_out_mv_rms", "test_out_dc_v", "manual_min_mv",
                             "manual_max_mv", "ac_in_published_window", "dc_in_published_window"))
        with TemporaryDirectory(prefix="cat22-band-test-") as work:
            with ThreadPoolExecutor(max_workers=4) as pool:
                jobs = [
                    pool.submit(measure_compressor, args.ngspice, Path(work), band, level, fixture)
                    for band, level in product(range(1, 5), COMPRESSOR_WINDOWS)
                ]
                csv_writer.writerows(job.result() for job in jobs)
        return
    csv_writer.writerow(("mode", "frequency_hz", "generator_mv_rms", "pin10_mv_rms",
                         "pin4_mv_rms", "pin4_dc_mv", "manual_min_mv", "manual_max_mv",
                         "in_published_window"))
    with TemporaryDirectory(prefix="cat22-transfer-") as work:
        for level, mode in product(args.mv, MODE_NETS):
            row = measure(args.ngspice, Path(work), mode, level, fixture)
            if level == 3:
                lower, upper = EXPECTED_MV[mode]
                csv_writer.writerow((*row, lower, upper, lower <= float(row[4]) <= upper))
            else:
                csv_writer.writerow((*row, "", "", ""))


if __name__ == "__main__":
    main()
