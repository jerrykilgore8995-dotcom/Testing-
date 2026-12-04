# Stock Cat. 22 circuit reference

The transcription follows ADC 441, serial 15000 and up. The Dolby manual contains the full schematic on PDF page 75, the circuit description in Section 10, and the Cat. 35 verification procedure in Section 13. The large-format schematic scans preserve component labels and junctions better than the service-manual foldout.

- [Dolby 330/360 series service manual](https://richardhess.com/manuals/Dolby/dolby_361.pdf)
- [ADC 441 large-format scan](https://www.richardhess.com/manuals/Dolby/Dolby%20CAT%2022%20Schematic%20scan%2001.pdf)
- [ADC 441 large-format scan with service test points marked](https://www.richardhess.com/manuals/Dolby/Dolby%20CAT%2022%20Schematic%20scan%2002.pdf)
- [Model 361 calibration](https://www.richardhess.com/manuals/Dolby/Dolby_361_Section_8-2_Calibration.pdf)

## Device models

Keep inaccurate or unverified models out of the stock simulation. Use original manufacturer models where available, documented appropriate equivalents with manufacturer models, or independently verified models based on device measurements. Store copyrighted vendor files locally and use circuit-facing adapter names when required.

| Original part | Current source status |
| --- | --- |
| SPF321 | The selected substitute is the Siliconix 2N5484 for the matched attenuator pair, with its 2N5486 family member in the compressor amplifier position. Both model cards are sourced from the LTspice library. The measured fit used their supplied cutoff values of −1.5 V and −4.0 V respectively and adjusted the AOT resistors. |
| BC167, BC168, BC169, BC169C, BC184, BC382 | ADC 441 documents BC414LC as an equivalent for most small-signal NPN devices. The fixed-rail fixtures use the BC550C model from the OrCAD European BJT library for BC168/169/169C. Philips lists BC550 as the BC414 replacement. The unused positions have yet to be verified. [Philips replacement guide](https://tubedata.altanatubes.com.br/other/Philips/elcoma/Philips_ReplacementGuideForSemiconductors_1977-09.pdf) |
| BC212, BC214, 2N3702, 2N4058 | ADC 441 documents BC416LC as an equivalent for most small-signal PNP devices. The fixed-rail module uses the BC560C OrCAD model as the BC214 replacement per the Philips BC416-to-BC560 family cross-reference. The North American BJT library provides exact-type 2N4058 and 2N3702 cards derived from National Semiconductor data. [Central Semiconductor 2N4058 data sheet](https://www.mouser.com/datasheet/2/68/2n4058-4062-740844.pdf) |
| BFR40, BFR80 | These line output devices are outside the drawing's general NPN/PNP substitution rule. No verified SPICE card acquired. |
| 1S920, SFD108 | The 1S920 remains open. For SFD108, the fixed-rail fixture uses the OA95 OrCAD diode model. Philips explicitly lists OA95 as the SFD108 replacement. [Philips replacement guide](https://frank.pocnet.net/other/Philips/elcoma/Philips_ReplacementGuideForSemiconductors_1978-10.pdf#page=164) |
| TIP31 | Exact-number third-party model source located. Model provenance and suitability checks remain open. [Virginia Tech model library](https://www.opel.ece.vt.edu/reference/datasheets.html) |
| 1N914, 1N4148 | Both exact manufacturer files were retrieved and identify Central Semiconductor as their author. Vendor licenses restrict redistribution. [1N914](https://central.aeminc.com/docs/ENGINEERING/CSM/1N914.LIB), [1N4148](https://central.aeminc.com/docs/ENGINEERING/CSM/1N4148.LIB) |
| BZY88 C6V8, C9V1 | Locate exact models or verify an equivalent against the original reverse I–V curves at the regulator's operating currents. |
| 2N4871 | Exact Central Semiconductor wrapper acquired. The vendor model calls its additional `gen_ujt` subcircuit, which is absent from the download. The card expects adapter `CAT22_2N4871` in emitter, B1, B2 order. The vendor wrapper itself is B2, emitter, B1. [Manufacturer model](https://central.aeminc.com/docs/ENGINEERING/CSM/2N4871.LIB) |

The acquisition script pins the original library bytes by SHA-256 and assembles the locally used model cards. It preserves the Central 1N914 manufacturer file. ngspice 39 caps that model's junction potential `VJ` at 2 V. The ngspice JFET cards omit the LTspice-only avalanche parameters. These bench tests do not characterize reverse-breakdown behavior.

## Factory-selected components

The trim file must supply `r101/r102/r111/r112/r117` and their counterparts in Bands 2–4, plus `r583`, `r816`, and the unvalued `r817` from the tone section. For exact unit reproduction, record the effective pair resistances and individual values from the original hardware. Where an independently verified device model is available, use the Cat. 35 calibration windows to fit trims for a representative card and verify against separate test points. Resolve the drawing designation of the 33 kΩ tone control resistor, represented by `R831B` in the transcription.

### 850 Hz fit and validation

With the stock analog signal topology and 850 Hz external generator, the four bands meet every published Cat. 35 gain/law AC window and the 6–8 V DC window. For Bands 1–2 the selected effective bias/control values are 24 kΩ and 165 kΩ. For Bands 3–4 they are 23.8 kΩ and 155 kΩ. These are fitted values for the substitute models. The remaining parallel resistors in these pairs and the optional gain trim position are left open in the calibration fixture.

The separate fixed-rail pin 10 → pin 4 path test gives 16.114 mV in encode, 5.022 mV in direct, and 1.637 mV in decode from 3 mV at 850 Hz. These independent checks fall within the Cat. 35 windows. The model uses the actual band circuits and summing stages. The data are archived under `measurements/spice/`.

## Circuit checks

The first test is the power regulator, with nominal 24 V input and a published 18.0 V ±0.3 V output. For each compressor, the manual's 850 Hz signal levels are 2 mV, 10 mV, and 40 mV at the band test input. The output windows are 16–18 mV, 55–63 mV, and 67–77 mV respectively, with 6–8 V DC. Separately, applying 3 mV at pin 10 gives pin 4 AC windows of 15–17 mV in encode, 4.8–5.2 mV in direct, and 1.5–1.7 mV in decode. The stock-card measurement fixture drives the module pins directly. Whole-system specifications require the Model 361 I/O network, output transformer and correct termination.

Dolby Section 10.11 identifies R109/R209/R309/R409 as the compressor-to-sum resistors. Orchid Electronics documents opening R109/R209 for Vocal. The R309/R409 counterpart is the planned Boom SPICE test after stock validation. [Orchid Electronics Vocal modification](https://www.atomheartstudio.com/gears/Dolby%20Cat%2022%20mod_2.pdf)
