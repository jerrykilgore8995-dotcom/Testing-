# M62V reference

- [Shure M62V data sheet, Figure 1 transfer, Figure 6 schematic and parts](https://pubs.shure.com/view/guide/M62V/en-US.pdf)
- [onsemi 2N5088 datasheet and SPICE model](https://www.onsemi.com/download/data-sheet/pdf/2n5088-d.pdf)
- [Fairchild TIS93 datasheet](https://www.mouser.com/datasheet/2/308/TIS93-1124342.pdf)
- [2N5458 published model-card listing](https://www.diyaudio.com/community/threads/ltspice-in-audio-design.358653/page-3)
- [UMC1820 specifications](https://behringer.com/en/products/0805-AAN)
- [ADA8200 specifications](https://behringer.com/en/products/0800-AAB)

The transformer is an estimated linear equivalent. Load and source
resistance are reflected by the square of the Shure 20 dB turns ratio.
The high-side estimates are 240 H magnetizing inductance, 180 kΩ core
loss, 1.9 kΩ high winding DCR, 900 Ω referred low winding DCR, 12 mH
referred series leakage inductance and 35 pF winding capacitance. The
three-position network combines the 12 kΩ series and 22 kΩ and 5.6 kΩ
termination values shown around S4. The S4 contact routing is inferred
from Figure 6 and the 6 dB position increments. Verify against a wired
unit if measured winding or selector data becomes available.

Run `ngspice -b m62v.cir` for the reference operating point. The test
deck represents the measured port voltage through source impedance and
emits the microphone or aux voltage as `v(measured)`. Set INLOW and
OUTPATH for the three output and two input modes.
