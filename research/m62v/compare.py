"""Run the independent ngspice deck against the native CSV measurements."""
import argparse
import csv
import math
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np


def reference(deck, work, ngspice, distance, frequency, level):
    stop = 0.65
    amplitude = math.sqrt(2) * 10 ** (level / 20)
    net = re.sub(r"\bDIST=\d+", f"DIST={distance}", deck)
    net = re.sub(r"^\.param AMP=.*", f".param AMP={amplitude} FREQ={frequency}", net, flags=re.M)
    net = net.replace(".op\n.end", f"""
.control
set wr_singlescale
tran {1/192000:.15g} {stop} 0 {1/192000:.15g}
wrdata trace.txt v(measured)
quit
.endc
.end""")
    (work / "run.cir").write_text(net)
    proc = subprocess.run([ngspice, "-b", "run.cir"], cwd=work,
                          capture_output=True, text=True, timeout=45)
    if proc.returncode or "aborted" in proc.stderr.lower():
        raise RuntimeError(proc.stdout + proc.stderr)
    time, voltage = np.loadtxt(work / "trace.txt", unpack=True)
    if time[-1] < stop - 0.00001:
        raise RuntimeError("ngspice did not reach the final time")
    fs = 192000
    samples = (fs // math.gcd(fs, int(frequency)))
    samples *= math.ceil(0.08 * fs / samples)
    t = 0.5 + np.arange(samples) / fs
    y = np.interp(t, time, voltage)
    nyquist_harmonics = min(20, int(22049 // frequency))
    coeff = np.exp(-2j * np.pi * np.outer(np.arange(1, nyquist_harmonics + 1), t) * frequency) @ y
    rms = abs(coeff[0]) * math.sqrt(2) / len(y)
    thd = 100 * np.linalg.norm(coeff[1:]) / abs(coeff[0]) if len(coeff) > 1 else math.nan
    phase = math.degrees(np.angle(coeff[0] * 1j))
    return 20 * math.log10(rms), phase, thd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native_csv", type=Path)
    parser.add_argument("--ngspice", default="ngspice")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    deck = Path(__file__).with_name("m62v.cir").read_text()
    with (tempfile.TemporaryDirectory() as path,
          args.native_csv.open(encoding="utf-8-sig") as src,
          args.output.open("w", newline="") as dest):
        rows = csv.DictReader(src)
        columns = ["spice_output_dbv", "spice_phase_deg", "spice_thd_percent",
                   "delta_level_db", "delta_phase_deg", "delta_thd_percentage_points"]
        writer = csv.DictWriter(dest, rows.fieldnames + columns)
        writer.writeheader()
        for row in rows:
            d, f, level = (float(row[k]) for k in ("distance", "frequency_hz", "input_dbv"))
            out, phase, thd = reference(deck, Path(path), args.ngspice, int(d), f, level)
            deltas = (float(row["output_dbv"]) - out,
                      (float(row["phase_deg"]) - phase + 180) % 360 - 180,
                      float(row["thd_percent"]) - thd)
            writer.writerow(row | {k: f"{v:.5f}" for k, v in zip(columns, (out, phase, thd, *deltas))})


if __name__ == "__main__":
    main()
