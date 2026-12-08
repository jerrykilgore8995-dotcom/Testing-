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

## Figure 6 circuit values and measurements

The detector uses the published 2 µF capacitor and 1 MΩ resistor to
circuit common. The 18-inch selector path uses a closed contact
modeled as 1 Ω. The source passes into the circuit at its modeled port
voltage and impedance, with the published turns ratio for low-impedance
operation. The fixed DAW level conversion is outside the circuit.
The deck and plug-in use a fixed 9 V battery rail, so the schematic's
250 µF bypass across that ideal rail has no effect. Chassis is treated
as isolated from external ground currents, leaving no current through
the schematic's 10 Ω chassis-to-common connection. The DAW master
switch provides crossfaded dry bypass.

| Distance | Shure threshold | Native threshold |
|---|---:|---:|
| 6 inches | −44 dBV | −46.04 dBV |
| 12 inches | −50 dBV | −52.00 dBV |
| 18 inches | −56 dBV | −58.73 dBV |

The reported native threshold is the intersection of the low-level
linear gain and the regulated output estimate sampled 20 dB above the
factory target. The dynamic measurement starts at the inferred threshold,
steps up 20 dB for one second and then steps back. It uses a 1 kHz sine,
a positive-going zero crossing, a 75 Ω source, a 33 kΩ high-mic load
and delay-aligned half-cycle RMS windows. The CSV includes the gain
error at Shure's 0.5 ms and 700 ms checkpoints, the first window within
2 dB, and an additional 4 ms or 20 ms hold check. The stock-value model
misses the attack checkpoint and falls inside the recovery band earlier
than Shure's nominal recovery time. The figures describe this model
and its fixture. The transistor models and transformer equivalent
are approximations, and the test has not been verified on a physical
M62V.

The solver runs at 2× with 50 host samples of combined resampling delay.
Reported phase subtracts that delay. Shure specifies a 40 Hz to 20 kHz
amplitude tolerance of ±2 dB. The comparison script can also check the
native results against the SPICE deck.

Run `M62VMeasure` for the static CSV, `M62VMeasure --timing`
for the step check, `M62VMeasure --line-response` for the loaded
DAW path, and `M62VMeasure --bench` for the stereo 512-sample test. Optional independent comparison with Python and NumPy:

```console
M62VMeasure > native.csv
python research/m62v/compare.py native.csv --output native-vs-spice.csv
```
