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
The fit also multiplies the input source voltage by 0.674, preserving
the modeled input loading, and uses 900 Ω for the effective 18-inch
selector path. Those two changes anchor the modeled Figure 1A knee to
the published input levels. Set CALIBRATED=0 in the SPICE deck for
the schematic-value baseline.

| Distance | Shure threshold | Native threshold | Attack to within 2 dB | Recovery to within 2 dB |
|---|---:|---:|---:|---:|
| 6 inches | −44 dBV | −44.04 dBV | 1.5 ms | 714.5 ms |
| 12 inches | −50 dBV | −50.00 dBV | 1.0 ms | 721 ms |
| 18 inches | −56 dBV | −56.00 dBV | 1.0 ms | 721 ms |

The native threshold is the intersection of the low-level linear gain
and the regulated output estimate at 20 dB above the factory target.
The step check uses 1 kHz, a +20 dB amplitude step at a positive-going
zero crossing, a 75 Ω source, a 33 kΩ high-mic load and 0.5 ms RMS
windows. Attack exceeds Shure's 0.5 ms figure. Recovery is within
21 ms of Shure's 700 ms. The measurement removes the resampling delay.

At 1 kHz the calibrated SPICE fixture gives approximately 300 Ω at
the low input, 42.7 kΩ at the high input, 45 Ω at the low mic output,
3.3 kΩ at the high mic output and 9.1 kΩ at the aux output. These
correspond to Shure's nominal 300 Ω, 50 kΩ, <50 Ω, 3.3 kΩ and 10 kΩ.
The tests use a below-threshold point with the input pot at 10. In the
native high-input, high-mic test the response stays within ±1 dB of 1 kHz
from 40 Hz to 20 kHz. THD remains under 2% at the sampled 1 kHz points.
The solver runs at 2×, with linear-phase filters whose combined delay
is 50 host samples. The reported phase measures the circuit plus
resampling after subtracting that delay. Shure specifies a 40 Hz to
20 kHz amplitude tolerance of ±2 dB. The comparison script also measures
phase relative to the fitted SPICE deck.
The transformer
estimates do not establish core saturation or exact physical-unit THD.

Run `M62VMeasure` for the static CSV, `M62VMeasure --timing`
for the step check, `M62VMeasure --line-response` for the loaded
DAW path, and `M62VMeasure --bench` for the stereo 512-sample test. Optional independent comparison with Python and NumPy:

```console
M62VMeasure > native.csv
python research/m62v/compare.py native.csv --output native-vs-spice.csv
```
