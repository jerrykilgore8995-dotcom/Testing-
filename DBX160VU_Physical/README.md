# dbx 160VU electrical-model development — 2026-12-31

**Not a released VST3.** Separate branch, no production changes. Target is the later original dbx 160 service schematic (factory PDF below), not the previous 160 retrofit. Its physical module drawing explicitly marks RMS 208 and VCA 200. Earlier units/revisions must be traced independently. Neither an exact transistor die nor a 100% hardware match is established.

## Sources
* dbx factory calibration and BOM: https://adn.harmanpro.com/product_documents/documents/595_1324058194/160-161%20Calibration%20Procedure_original.pdf
* Factory owner schematic: https://adn.harmanpro.com/product_documents/documents/604_1324058562/160-161%20Owners%20Manual_original.pdf
* 200 internal drawing 110057 rev 07 and prior DBX160VU_Lab; selected components are bench calibration candidates, not certified selected values.
* 208 user drawing; Intersil CA3083 model; BC550B replacement only for unavailable original output BJT model; original 209 remains unverified.
* BC109C/BC179B Philips and BC550B Zetex numerical vendor models from https://github.com/kicad-spice-library/KiCad-Spice-Library/blob/master/Models/Transistor/BJT/BJT.lib . J200 is 2N3687 proxy, not guaranteed original.
* TL082 published Boyle-family JFET macro (archived https://ltwiki.org/files/SPICE_MODEL_LIB-copyright.htm); linear dependent-source decomposition in tl082.lib to work without XSPICE. Not full die, noise/distortion not qualified.
* SSL E26E27/research/physical_components.hpp is copied unmodified; charge law and Johnson current density are reused at nodal device terminals in charge_stamp.hpp. Original main-branch 160 mkii/Mna.hpp reference kernel copied unchanged. Native production engine from 160-mkii-native is the next port target.
* GUI source snapshot: original 160-mkii-native at e04a7b9ad87ac4afa7905348629a975f372962d5. Original GUI and protocol retained, not wired to this new circuit yet.

## What is connected
- Original balanced RF filter, OA3 TL082 difference stage, C11/C12 0.33u Mylar (not 0.47u), R38 23.2k detector input, 200 current-in/current-out VCA, external trim/200-ohm command network, OA4 TL082 I/V R32 100k and C14 22p, coupling C21 4.7u and actual RMS C15 22u. C16 factory selected remains open, not zero-valued capacitance.
- Physical capacitor ESR, leakage and optional dielectric absorption branch. ESR values 0.05/1 ohm are provisional placeholders, not measured period parts; no invented dielectric harmonic coefficients. SPICE resistor thermal noise is inherent. No random output noise or arbitrary harmonic injection. Supply ripple, regulator Z, capacitor DA and distortion are not yet measured.
- Fixed ±15 V and +7.5 V VCA supply and external gain command are fixtures; remaining Q7 selected/regulation circuit, threshold comparator/release filter, ratio amp, meter loading, output stage incl. LM301/BC341/BC361, protection/mute and mains PSU are explicitly not connected. 10k after coupling cap is a test load, not original output stage. Cannot evaluate compressor ratio, THD, IMD, output loading, noise or timing as a full unit yet.

## LM301 compensation investigation
TI seven-pin macro remains preserved in dbx208.cir. Candidate is a datasheet-constrained engineering model with explicit C1 and C8, stage gain 4, rail anti-windup and nominal input bias 250 nA. No changes to the CA3083 circuit or external compensation values. Independent 30pF unity follower results: candidate 935 kHz -3dB BW, 0.455 V/us slew into 10k; TI macro 1.233 MHz and 0.577 V/us. Nominal LM301 1MHz and 0.5V/us. First-order candidate has no verified second pole or detailed internal crossover, so do not consider these model parameters extracted die values.

100 Hz RMS input at 1.228 Vrms reference, -60/-50/-40 dB, avg last 50 ms of 0.9s. DC +/-1.228mV symmetry trim before sweep. Candidate 4x +292.995 / +225.422 / +163.796 mV; previous single-stage candidate +347.290 / +230.938 / +164.776 mV. The latter result at -20/0/+10 dB is +43.498 / -75.990 / -135.622 mV. Extrapolating its 0dB output with 6mV/dB gives +284.010 mV at -60dB. 4x candidate gain-law upper levels incomplete, so crossover fix is **not accepted** for release. Ripple at -60 dB improved from 3.225 to 1.882 mVpp. 8x and 20x low-level 289.593 and 287.902mV but upper-level runs not complete. Standalone compensation bandwidth cannot identify internal stage scaling alone. Factory calibrated reference and polarity/crossover sweeps still required.

## Local tests completed
- ngspice through shared library: connected front_end.cir operating point and AC. Differential 1k gain at OA3 -6.967 dB; at OA4 -6.971 dB; OA4 20k relative to 1k -0.595 dB, phase -29.907 degrees, VCA input DC 0.147uV, OA4 DC 0.377mV. Partial input/VCA stage gain only, not complete unit gain. RMS idle 0.483 V with diode clamp.
- C++17 reference nodal RC integration (4x at 44.1k), 17640 steps, max difference from implicit analytic companion 9.38e-15 V; 100k Johnson density 40.5779 nV/sqrtHz at 298.15K. Does not qualify nonlinear whole circuit or real-time CPU.

## Run
On Linux with libngspice.so.0, Python NumPy and SciPy: `python front_bench.py`, `python opamp_check.py`, and `python sweep.py 4` (can be slow). Build native test: `g++ -std=c++17 -O3 nodal_test.cpp -o nodal_test && ./nodal_test`. The sweep writes temporary candidate.cir and scratch.cir; run each gain in a separate working copy. No VST3 packaged yet.

## Acceptance gates
1. Verify LM301 internal compensation and crossover on both detector polarities from below 1nA to high signal, both 100Hz and 1kHz plus frequency extremes; benchmark standalone input bias, GBW, phase margin, slew, output current, overload recovery, THD and noise; only accept common parameter set.
2. Complete original threshold/ratio/makeup/meter loading and output driver, Q7 supply and regulator circuits using factory calibration. Derive period-passive ESR/DA, resistor 1/f noise, transistor and capacitor tolerances from measurements, not tuning to guessed THD.
3. Reuse native sparse engine and existing GUI. Extend its flattening compiler for the final device set, compile SPICE DC/charge states, compare every node and waveform, then whole-unit THD K2-K20, timing, static curves, CV feedthrough, FR/phase, impedances, noise and current, plus 44.1k 512-sample block latency <=11.6ms. Release only after measured errors are qualified against original hardware.
