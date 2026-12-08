# M62V reference

- [Shure M62V data sheet, Figure 1 transfer, Figure 6 schematic and parts](https://pubs.shure.com/view/guide/M62V/en-US.pdf)
- [onsemi 2N5088 datasheet and SPICE model](https://www.onsemi.com/download/data-sheet/pdf/2n5088-d.pdf)
- [Fairchild TIS93 datasheet](https://www.mouser.com/datasheet/2/308/TIS93-1124342.pdf)
- [2N5458 published model-card listing](https://www.diyaudio.com/community/threads/ltspice-in-audio-design.358653/page-3)
- [UMC1820 specifications](https://behringer.com/en/products/0805-AAN)
- [ADA8200 specifications](https://behringer.com/en/products/0800-AAB)

The transformer is an estimated linear equivalent. Load and source
resistance are reflected by the square of the Shure 20 dB turns ratio.
The high-side estimates are 240 H magnetizing inductance, 93 kΩ core
loss, 850 Ω high winding DCR, 300 Ω referred low winding DCR, 12 mH
referred series leakage inductance and 35 pF winding capacitance. The
three-position network combines the 12 kΩ series and 22 kΩ and 5.6 kΩ
termination values shown around S4. The S4 contact routing is inferred
from Figure 6 and the 6 dB position increments. Verify against a wired
unit if measured winding or selector data becomes available.

Run `ngspice -b m62v.cir` for the reference operating point. The test
deck represents the measured port voltage through source impedance and
emits the microphone or aux voltage as `v(measured)`. Set INLOW and
OUTPATH for the three output and two input modes.

## Calibration results

The baseline reference uses the Figure 6 detector's 2 µF, 1 MΩ and
ground reference. With the replacement silicon models it took 10 ms to
attack and 188 ms to recover in the 18-inch, 1 kHz, +20 dB step check.
The fitted native circuit and fitted reference instead use an effective
0.10 µF detector capacitor, a 2.7 MΩ bleed and a 3.07 V idle reference
below Q9 conduction. The detector still charges through Q6 and Q7.
Set CALIBRATED=0 in the SPICE deck for the schematic values.

| Distance | Native threshold estimate | Attack to within 2 dB | Recovery to within 2 dB |
|---|---:|---:|---:|
| 6 inches | −47.28 dBV | 1.5 ms | 711 ms |
| 12 inches | −53.24 dBV | 1.0 ms | 711 ms |
| 18 inches | −59.94 dBV | 1.0 ms | 721 ms |

Shure's stated 18-inch threshold is −56 dBV and the other positions add
6 and 12 dB. The model's thresholds in this low-source-impedance test
are around 3–4 dB lower. Attack exceeds Shure's 0.5 ms figure. Recovery
is within 21 ms of the published 700 ms. This test uses a 1 kHz sine,
a 20 dB amplitude step at a positive-going zero crossing, 75 Ω source,
33 kΩ high-mic load, 0.5 ms RMS windows, and thresholds estimated from the
intersection of the linear and regulated curves.

At 1 kHz the calibrated SPICE fixture gives approximately 300 Ω at
the low input, 42.7 kΩ at the high input, 45 Ω at the low mic output,
3.3 kΩ at the high mic output and 9.1 kΩ at the aux output. These
correspond to Shure's nominal 300 Ω, 50 kΩ, <50 Ω, 3.3 kΩ and 10 kΩ.
The tests use a below-threshold point with the input pot at 10. In the
native high-input, high-mic test the response stays within ±1 dB of 1 kHz
from 40 Hz to 20 kHz. THD remains under 2% at the sampled 1 kHz points.
At 1 kHz, the native solver and calibrated ngspice deck differ by
at most 0.051 dB in fundamental level and 0.11 percentage points in THD
over the sampled grid. At 20 kHz, the single-rate solver measures
about 30° more phase lag and 0.53 dB less amplitude than ngspice.
The transformer
estimates do not establish core saturation or exact physical-unit THD.

Run `M62VMeasure` for the static CSV, `M62VMeasure --timing`
for the step check, and `M62VMeasure --bench` for the stereo 512-sample
test. Optional independent comparison with Python and NumPy:

```console
M62VMeasure > native.csv
python research/m62v/compare.py native.csv --output native-vs-spice.csv
```
