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
| BC167, BC168, BC169, BC169C, BC184, BC382 | ADC 441 documents BC414LC as an equivalent for most small-signal NPN devices. The fixed-rail fixtures use the BC550C model from the OrCAD European BJT library for BC168/169/169C. Philips lists BC550 as the BC414 replacement. The same model provides the BC167, BC184 and BC382 aliases in the powered fixture. [Philips replacement guide](https://tubedata.altanatubes.com.br/other/Philips/elcoma/Philips_ReplacementGuideForSemiconductors_1977-09.pdf) |
| BC212, BC214, 2N3702, 2N4058 | ADC 441 documents BC416LC as an equivalent for most small-signal PNP devices. The fixed-rail module uses the BC560C OrCAD model as the BC214 replacement per the Philips BC416-to-BC560 family cross-reference. The North American BJT library provides exact-type 2N4058 and 2N3702 cards derived from National Semiconductor data. [Central Semiconductor 2N4058 data sheet](https://www.mouser.com/datasheet/2/68/2n4058-4062-740844.pdf) |
| BFR40, BFR80 | NXP BCX56 and BCX52 models implement the line output pair. Philips cross-references these surface-mount devices to the BC639 and BC638 used as historical equivalents. The complete line stage passes the independent 850 Hz Cat. 35 check. |
| 1S920, SFD108 | The 1S920 card is fitted to Fairchild’s Diode D1 forward and capacitance curves for the original 1S920. The 25 °C forward fit is within 8 mV over the six points from 10 µA to 200 mA. Transit time uses the stored-charge upper bound. For SFD108, the fixture uses the OA95 OrCAD diode model. Philips explicitly lists OA95 as the SFD108 replacement. [Philips replacement guide](https://frank.pocnet.net/other/Philips/elcoma/Philips_ReplacementGuideForSemiconductors_1978-10.pdf#page=164) |
| TIP31 | Exact TIP31 model from the North American OrCAD power-BJT library. [Virginia Tech model library](https://www.opel.ece.vt.edu/reference/datasheets.html) |
| 1N914, 1N4148 | Both exact manufacturer files were retrieved and identify Central Semiconductor as their author. Vendor licenses restrict redistribution. [1N914](https://central.aeminc.com/docs/ENGINEERING/CSM/1N914.LIB), [1N4148](https://central.aeminc.com/docs/ENGINEERING/CSM/1N4148.LIB) |
| BZY88 C6V8, C9V1 | The model uses the NXP BZX79-C6V8 and BZX84-C9V1 cards. ADC 441 specifies a selected ±1% 6.8 V part for ZD600. The selected alias has a 6.82 V knee at 5 mA, compared with 6.67 V for the unselected vendor card. |
| 2N4871 | Exact Central Semiconductor wrapper acquired. The unchanged Central Semiconductor wrapper uses `gen_ujt` and its dependencies from the PSpice library. The generator translates the OrCAD support library’s TABLE and POLY expressions into equivalent ngspice equations. Adapter `CAT22_2N4871` remaps the vendor B2, emitter, B1 order to emitter, B1, B2. [Manufacturer model](https://central.aeminc.com/docs/ENGINEERING/CSM/2N4871.LIB) |

The acquisition script pins the original library bytes by SHA-256 and assembles the locally used model cards. It preserves the Central 1N914 manufacturer file. ngspice 39 caps that model's junction potential `VJ` at 2 V. The ngspice JFET cards omit the LTspice-only avalanche parameters. These bench tests do not characterize reverse-breakdown behavior.

## Factory-selected components

The trim file must supply `r101/r102/r111/r112/r117` and their counterparts in Bands 2–4, plus `r583`, `r816`, and the unvalued `r817` from the tone section. The tone and meter values are bench starting points pending factory calibration. ADC 441 prints R831 twice. The transcription uses `R831B` for the 33 kΩ control resistor and `R831` for the 2.2 kΩ supply resistor.

### 850 Hz fit and validation

With the stock analog signal topology and 850 Hz external generator, the four bands meet every published Cat. 35 gain/law AC window and the 6–8 V DC window. For Bands 1–2 the selected effective bias/control values are 24 kΩ and 165 kΩ. For Bands 3–4 they are 23.8 kΩ and 155 kΩ. These are fitted values for the substitute models. The remaining parallel resistors in these pairs and the optional gain trim position are left open in the calibration fixture.

The separate fixed-rail pin 10 → pin 4 path test gives 16.114 mV in encode, 5.022 mV in direct, and 1.637 mV in decode from 3 mV at 850 Hz. These independent checks fall within the Cat. 35 windows. The model uses the actual band circuits and summing stages. The data are archived under `measurements/spice/`.

### Discrete-supply results

The powered audio fit uses 25.6 kΩ and 177 kΩ for Bands 1–2 and 25.4 kΩ and 180 kΩ for Bands 3–4. The extra trim pads remain open. With these values, all 12 AC checks and their DC reads pass. The independent transfer check at pin 4 measures 16.126 mV in encode, 5.017 mV in direct, and 1.634 mV in decode. The loaded fixture settles at 17.864 V, 10.186 V, 9.064 V, 3.942 V, and 3.236 V on the labeled rails. With a 600 mV stimulus on the raw supply, the simulated 120 Hz ripple is 0.532 mV on the 18 V rail, above the 0.400 mV limit.

The separate Cat. 35 line amplifier fixture measures 1.986 V RMS and 8.480 V DC at pin 12 from a 300 mV RMS, 850 Hz input. These pass the 1.9–2.1 V AC and 8–10 V DC ranges. Powered audio uses the AOC 369 output potentiometer network and ideal ratio and electrical load for the host transformer.

### Full stock netlist with tone switched off

The full netlist settles at 17.857 V and passes all 12 850 Hz band AC checks and their DC reads. The 3 mV transfer gives 15.433 mV in encode, 5.018 mV in direct and 1.634 mV in decode. These checks use an external sine. The tone circuit remains installed and loads the supply. Under the same 120 Hz stimulus used with the powered fixture, the full netlist gives 0.545 mV on the regulated rail, above the 0.400 mV limit.

With a 300 mV RMS external 850 Hz source in direct mode and a 4.99 kΩ meter load, the full stock card measures 300.652 mV RMS at pin 6, 501.765 mV RMS at pin 4, and 1.849 V RMS at the meter output. These meet the corresponding Cat. 35 AC windows with the external source. The switched Dolby Tone and meter response under its internal stimulus are still open.

The separate enabled-tone bench with FM held off measures 169.6 mV RMS at pin A versus the published 290–310 mV window. The waveform shows irregular periods in the measurement window. It has yet to reproduce the specified 850 Hz tone, and the FM adjustment remains unverified. The checked-in 100 Hz and 1 kHz harmonic spot checks use the powered audio fixture. Full-level frequency, phase and THD specifications remain open.

## Circuit checks

The first test is the power regulator, with nominal 24 V input and a published 18.0 V ±0.3 V output. For each compressor, the manual's 850 Hz signal levels are 2 mV, 10 mV, and 40 mV at the band test input. The output windows are 16–18 mV, 55–63 mV, and 67–77 mV respectively, with 6–8 V DC. Separately, applying 3 mV at pin 10 gives pin 4 AC windows of 15–17 mV in encode, 4.8–5.2 mV in direct, and 1.5–1.7 mV in decode. The stock-card measurement fixture drives the module pins directly. Whole-system specifications require the Model 361 I/O network, output transformer and correct termination.

Dolby Section 10.11 identifies R109/R209/R309/R409 as the compressor-to-sum resistors. Orchid Electronics documents opening R109/R209 for Vocal. The R309/R409 counterpart is the planned Boom SPICE test after stock validation. [Orchid Electronics Vocal modification](https://www.atomheartstudio.com/gears/Dolby%20Cat%2022%20mod_2.pdf)
