# M62V reference

- [Shure M62V data sheet, Figure 1 transfer, Figure 6 schematic and parts](https://pubs.shure.com/view/guide/M62V/en-US.pdf)
- [onsemi 2N5088 datasheet and SPICE model](https://www.onsemi.com/download/data-sheet/pdf/2n5088-d.pdf)
- [Fairchild TIS93 datasheet](https://www.mouser.com/datasheet/2/308/TIS93-1124342.pdf)
- [onsemi original 2N5458 datasheet](https://www.onsemi.com/download/data-sheet/pdf/2n5457-d.pdf)
- [Diodes Incorporated MMBT4403 model](https://www.diodes.com/spice/download/2965/MMBT4403.spice.txt)
- [InterFET 2N5485-H SPICE card, CTC-023](https://interfet.com/wp-content/uploads/jfet-spice-modeling-ctc-023-interfet.pdf)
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

## Device models and validation

Figure 6 lists selected high-gain NPN devices similar to the 2N5088
for Q1–Q5 and Q8. The onsemi card is used for those positions. The
original Q6/Q7 TIS93 and Q9 2N5458 are represented by manufacturer
cards for the Diodes Incorporated MMBT4403 and InterFET 2N5485-H.
The substitutions are within the original parts' intended operating
class and retain the Figure 6 circuit and component values. The
2N5485-H is an upper-current 2N5485 model rather than a card for an
interchangeable, measured 2N5458. The device cards describe the named
manufacturer's silicon. No physical M62V was characterized for this build.

The native solver evaluates Gummel–Poon BJT transport and junction
charge, including bias-dependent forward transit charge, reverse
transit charge and internal terminal resistances. It evaluates the
InterFET JFET card with nonlinear gate junction charge. Depletion charge
uses cubic interpolation within its tabulated region and the analytical
expression outside. Both simulators run at 27 °C. The native engine is
deterministic and omits noise and temperature variation.

The native threshold is the intersection of low-level linear gain and
the regulated output estimate at 20 dB above the published knee.
The timing harness uses a 1 kHz sine, a 75 Ω source, a 33 kΩ high-mic
load, a positive-going zero crossing and delay-aligned half-cycle RMS
windows. It measures the +20 dB step from either the inferred threshold
or Shure's listed input voltage, then returns to that voltage. The CSV
reports checkpoint gain errors, first entrance into the 2 dB band,
and an additional 4 ms or 20 ms hold check. Neither the knee nor the
timing checkpoint is tuned to the datasheet.

The solver runs at 2× with 50 host samples of combined resampling delay.
Reported phase subtracts that delay. Shure specifies a 40 Hz to 20 kHz
amplitude tolerance of ±2 dB. The comparison script can also check the
native results against the SPICE deck.

Run `M62VMeasure` for the static CSV, `M62VMeasure --timing`
for the step check, `M62VMeasure --factory-timing` for the published
step voltages, `M62VMeasure --line-response` for the loaded
DAW path, and `M62VMeasure --bench` for the stereo 512-sample test. Optional independent comparison with Python and NumPy:

```console
M62VMeasure > native.csv
python research/m62v/compare.py native.csv --output native-vs-spice.csv
```
