# 160VU connected circuit work — engineering candidate (2026-12-31)
Supersedes the partial-circuit status of README.md, not its previously measured results. Development only; no production plugin changes.

## Wiring and source
Factory dbx 160/161 service manual (schematic, BOM, calibration procedures), user-supplied 208 reverse-engineering drawing, original 200 circuit diagram, existing user SSL E26/E27 physical-component work, and 160-mkii-native source. Main deck full_160.cir joins the original balanced input, 200 VCA, 208 detector candidate, TL082 input/I-V, Q7 selected avalanche supply, R31 corrected from 249k to 24.9k, OA3B level reference, OA5 4558 threshold/rectifier and ratio, makeup, OA4B meter amp, OA6 LM301/BC341/BC361 driver, impedance-balanced cold leg and JFET mute. The full_160_psu.cir variant joins the rectification and tracking regulators. Board rail fixture deliberately isolates regulator convergence from signal/control topology.

## Reproducible results
Run python test_full.py, python supply_bench.py, python supply_load_sweep.py (libngspice.so.0, NumPy). Full-board small-signal results below use 600 ohm differential load, 100 ohm source per leg, ideal rail fixture, idle control, not final hardware calibration.

| Measurement | Result |
|---|---:|
| Q7 VCA rail | +7.499623 V |
| VCA I/V DC | +0.393209 mV |
| Output differential DC | -11.747376 mV |
| Output LM301 supply pins | +15.761564 / -15.744294 V |
| 1 kHz differential gain | +0.128940 dB |
| ~30 Hz relative to 1 kHz | -0.121661 dB |
| 20 kHz relative to 1 kHz | -0.122261 dB |
| Max deviation 30 Hz–20 kHz | 0.160894 dB |
| 20 kHz relative phase | -37.2370 degrees |
| Integrated modeled output noise 20 Hz–20 kHz | 84.492 uVrms (not hardware-comparable; incomplete noise models) |
| PSU standalone +15 rail (750-ohm load each, 2.4k raw loads) | +15.000757 V DC |
| PSU standalone -15 rail | -14.998671 V DC |
| PSU standalone regulated ripple, 60Hz mains | +0.113893 / -0.116296 mVpp |
| PSU standalone unregulated ripple | +0.875862 / -0.782217 Vpp |

Factory rail tolerance +15 +/-0.05 V, -15 +/-0.2 V: standalone DC rails pass, not coupled board. The 723 reference/error-amplifier is an engineering candidate, not a physical die model; R10/CR20 auxiliary connection unverified. Full coupled PSU op did not converge to a physically valid bias; test_full.py rejects invalid rails. Transformer winding resistance and lamp thermal behavior are placeholders.

Static_cal.py is a DC-equivalent detector fixture, not a dynamic measurement. Candidate LEVELCAL 0.1831118642 yielded -11mV at 1.228 Vrms reference under that fixture. With extreme threshold and RATIOPOS=.9, gains at -30/-20/-10/0dB relative to reference were -12.140917/-21.259909/-30.361506/-39.443490 dB; implied settled slope near 11.12:1. Several other DC solves hit invalid states. The subsequent full ratio trim search was inconsistent and rejected; no final ratio calibration. Full audio transient THD, timing, IMD, and crossover have not passed. Existing RMS candidate upper-range and low-current asymmetry remain open.
 
## Device uncertainty and port
B263/B261 BC179B-derived estimates, selected Q7/Q3 modeled avalanche, KE4858 representative JFET; exact parts not independently extracted. OA4558 and LM301 board macros have unqualified crossover/noise; TL082 existing engineering macro. Original meter switch contacts, R102 selection (factory nominal 150k, presently open in candidate), meter coil (1k placeholder), R72 reading and selected caps require verification against board. Capacitors have explicit ESR/leakage/optional DA but not measured vintage ESR/DA or nonlinear coefficients. Resistor thermal noise is intrinsic to SPICE; excess noise unqualified. No claim of 100% accuracy.

Native compiler translates connected board and SPICE bias into C++ MNA deck, with automatic B-source derivatives, JFET series resistance and junction charge, diode avalanche and nonlinear BJT stamps. 309 unknowns, seven fixed potentials. Native prepare now succeeds after resolving source/voltage-node naming collision. Probe at 176.4kHz, 100 samples of 10mV peak 1kHz: 47 step failures, 9 subdivisions. This is a failed native transient, not a performance pass. Missing BJT transit-time/temp terms reported by compiler. GUI parameter mapping, exact native noise/DA stamps and VST3 integration not ready. Do not use native output as validated audio.

Build: python native/compile_160.py full_160.cir native/bias.raw native/Deck.hpp; g++ -O2 -std=c++20 native/probe_160.cpp -o probe160; ./probe160 100. Raw bias taken from the fixture DC analysis. The source and generated deck are provided so failures can be reproduced. Native solver reuses user 160-mkii-native kernel; existing artwork is not changed.
