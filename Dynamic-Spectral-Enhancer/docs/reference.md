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
| SPF321 | No verified model or documented equivalent located. The model needs channel resistance over control and signal voltage, pinch-off, transfer, gate leakage and capacitance. The compressor shunt pairs are selected for similar pinch-off voltages. |
| BC167, BC168, BC169, BC169C, BC184, BC382 | ADC 441 documents BC414LC as an approved equivalent for most NPN devices. Exact or approved-equivalent model acquisition remains open. [BC167–169 device specifications](https://www.datasheetarchive.com/?q=bc169c) |
| BC212, BC214, 2N3702, 2N4058 | ADC 441 documents BC416LC as an approved equivalent for most PNP devices. Exact or approved-equivalent model acquisition remains open. [Central Semiconductor 2N4058 data sheet](https://www.mouser.com/datasheet/2/68/2n4058-4062-740844.pdf) |
| BFR40, BFR80 | These line output devices are outside the drawing's general NPN/PNP substitution rule. No verified SPICE card acquired. |
| 1S920, SFD108 | No verified model acquired. SFD108 is a germanium point-contact diode in each compressor's final integrator. [SFD108 documentation and cross-reference](https://www.radiomuseum.org/tubes/tube_sfd108.html) |
| TIP31 | Exact-number third-party model source located. Model provenance and suitability checks remain open. [Virginia Tech model library](https://www.opel.ece.vt.edu/reference/datasheets.html) |
| 1N914, 1N4148 | Both exact manufacturer files were retrieved and identify Central Semiconductor as their author. Vendor licenses restrict redistribution. [1N914](https://central.aeminc.com/docs/ENGINEERING/CSM/1N914.LIB), [1N4148](https://central.aeminc.com/docs/ENGINEERING/CSM/1N4148.LIB) |
| BZY88 C6V8, C9V1 | Locate exact models or verify an equivalent against the original reverse I–V curves at the regulator's operating currents. |
| 2N4871 | Exact Central Semiconductor wrapper acquired. The vendor model calls its additional `gen_ujt` subcircuit, which is absent from the download. The card expects adapter `CAT22_2N4871` in emitter, B1, B2 order. The vendor wrapper itself is B2, emitter, B1. [Manufacturer model](https://central.aeminc.com/docs/ENGINEERING/CSM/2N4871.LIB) |

## Factory-selected components

The trim file must supply `r101/r102/r111/r112/r117` and their counterparts in Bands 2–4, plus `r583`, `r816`, and the unvalued `r817` from the tone section. For exact unit reproduction, record the effective pair resistances and individual values from the original hardware. Where an independently verified device model is available, use the Cat. 35 calibration windows to fit trims for a representative card and verify against separate test points. Resolve the drawing designation of the 33 kΩ tone control resistor, represented by `R831B` in the transcription.

## Circuit checks

The first test is the power regulator, with nominal 24 V input and a published 18.0 V ±0.3 V output. For each compressor, the manual's 850 Hz signal levels are 2 mV, 10 mV, and 40 mV at the band test input. The output windows are 16–18 mV, 55–63 mV, and 67–77 mV respectively, with 6–8 V DC. Separately, applying 3 mV at pin 10 gives pin 4 AC windows of 15–17 mV in encode, 4.8–5.2 mV in direct, and 1.5–1.7 mV in decode. The stock-card measurement fixture drives the module pins directly. Whole-system specifications require the Model 361 I/O network, output transformer and correct termination.

Dolby Section 10.11 identifies R109/R209/R309/R409 as the compressor-to-sum resistors. Orchid Electronics documents opening R109/R209 for Vocal. The R309/R409 counterpart is the planned Boom SPICE test after stock validation. [Orchid Electronics Vocal modification](https://www.atomheartstudio.com/gears/Dolby%20Cat%2022%20mod_2.pdf)
