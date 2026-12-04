# Circuit reference and progress

The working revision is **ADC 441, serial 15000 and up**. The Dolby service manual identifies the schematic on PDF page 75, describes the module in Section 10, and gives the Cat. 35 test procedures in Section 13. The standalone first scan is the clearest copy found for reading part values and junctions.

- [Dolby Models 330/360 series service manual, including Cat. 22](https://richardhess.com/manuals/Dolby/dolby_361.pdf)
- [ADC 441 standalone high-resolution drawing](https://www.richardhess.com/manuals/Dolby/Dolby%20CAT%2022%20Schematic%20scan%2001.pdf)
- [Model 361 calibration](https://www.richardhess.com/manuals/Dolby/Dolby_361_Section_8-2_Calibration.pdf)
- [Orchid Electronics Vocal modification](https://www.atomheartstudio.com/gears/Dolby%20Cat%2022%20mod_2.pdf)
- [Cat. 22 module photograph reference](https://retrogearshop.com/collections/newest-arrivals/products/dolby-a-type-cat22-cards?_fid=82e6359f3&_pos=124&_ss=c)

## Model provenance

| Drawing parts in these stages | Selected source | Status |
| --- | --- | --- |
| BC169C, BC169, BC168 | Philips BC547C model from the pinned mirror of the LTspice BJT library | Preliminary substitute. High-gain NPN, comparable collector junction capacitance and sufficient voltage rating. Device gain, noise, and junction behavior still need comparison at the actual operating points. |
| 2N4058, BC214 | Philips BC557B model from the same pinned library | Preliminary substitute. PNP, B gain group, 45 V rating. Low-current gain and UHF behavior need direct comparison. |
| SPF321 | Unresolved | Characterize or justify a JFET replacement in the actual attenuation network and filter. Respect the use of a common gate bootstrap network and separately selected trims. |
| 1N914 and SFD108 | Unresolved | Acquire a documented silicon 1N914 model and characterize a germanium SFD108 candidate at the final integrator currents. |
| Circuit passives | ADC 441 designators and nominal values | Initial simulations use ideal R and C. Match specified tolerances and assess material capacitor parasitics before stock validation. |

ADC 441 lists BC414LC and BC416LC as approved equivalents for most small-signal NPN and PNP positions respectively. The current models are working candidates for circuit bring-up. Their use does not certify distortion or original device fidelity. `scripts/prepare-front-end-models.py` acquires the two model cards locally from a pinned source and removes simulator-specific library metadata. The repository does not redistribute those models.

## Initial SPICE result

ngspice 39, default 27 °C, 100 Ω signal source, stiff 18 V and 10 V rails, module output pin 6 with its schematic 47 kΩ return, and no hardware or additional external termination. The 100 Ω source is a fixture choice pending the host/card calibration. Bands 3 and 4 are connected at their filter inputs. Their outputs are not loaded by the compressor stages for this test.

| Quantity | Result |
| --- | ---: |
| Pin 6 gain at 1 kHz relative to module input | +0.0316 dB |
| Front-end upper −3 dB frequency relative to 1 kHz | 35.475 kHz |
| Error from Dolby's nominal 34 kHz filter corner | +4.34% |
| Filter driver idle voltage | 8.074 V |
| Driver input low-pass output idle voltage | 9.615 V |

The front-end corner is an isolated comparison. Whole-card frequency response, phase, harmonics, and timing remain unverified. The Band 1 and Band 2 filter transcription, compressor topology, summing stage Output 2 stage, line output and meter amplifiers also require integrated simulation. The stock model still needs verification of the discrete power supply, and transcription of the tone and switching network, host wiring, and final model selection and trim setup.

## Mode wiring and appearance

Dolby Section 10.11 identifies R109/R209/R309/R409 as the four compressor-to-sum resistors. The Orchid procedure removes R109/R209 for Vocal. Boom is the corresponding R309/R409 experiment, pending original-path validation. Implement the stock circuit first and compare each modification electrically after stock validation.

The plugin editor reference is the Cat. 22 module's own front faceplate, per the updated design instruction. Use the physical front faceplate as the visual reference and remove branding. Add the controls and band windows specified in the handoff.
