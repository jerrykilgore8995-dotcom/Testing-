# E26 Lab — Crush prototype r1 (offline investigation)

This is a new experimental frequency-selective shunt-FET compressor stage for
the output of the existing E26 Lab E/G/X-Logic compressor. This is not a circuit
copy or claim of exact Smart C2 emulation; it is an independently designed
stage using the user's desired characteristics. No plugin source or existing
GitHub commit was modified.

## Circuit and selection

InterFET CTC-023, Table 1 p. 11, published 2N5457 SPICE parameters:
https://interfet.com/wp-content/uploads/jfet-spice-modeling-ctc-023-interfet.pdf#page=11
The manufacturer offers this model as reference data, not a guaranteed fitted
model for every physical specimen. The deck uses all provided electrical
parameters, omitting only manufacturer-name metadata unsupported by ngspice.
JFET voltage-controlled resistor method and feedback guidance:
https://www.vishay.com/docs/70598/70598.pdf

- Two buffered 10k/120nF RC high-pass sections, each at 132.6 Hz, composite
  magnitude at approximately -3 dB at 206 Hz. The full-band dry path is
  not crossed over; a filtered FET attenuation residual is subtracted
  from the full-band signal. This preserves the low band with a small
  phase-dependent low-mid magnitude rise under heavy gain reduction.
- Pre-emphasis network: 10k series in parallel with 18nF, 10k shunt, x2 buffer.
  Approximately +6 dB high-frequency drive relative to mid/low passband.
- Scale pre-emphasized signal by 0.14 at the FET (approximately 0.28 at HF).
  1k series resistor, shunt 2N5457, gate connected through 10k stopper.
  Feed 46% of drain AC voltage into gate bias. Tested 0/25/35/40/43/45/46/50%
  compensation and different drive/series resistor combinations; r1 favors
  46% with hotter drain swing to reveal K3 at loud HF while controlling K2.
- De-emphasis network after subtracting FET input from drain, rescaling
  by 1/0.14: 10k series, 10k + 9nF series shunt. Complementary to the pre-
  emphasis. Add this residual back to full-band signal.
- Wet-only HF shelf: 2.2k series in parallel with 33nF, 10k shunt, gain
  1.22 for unity DC. Asymptotic +1.73 dB versus its low-frequency response.
  The measured total compressed response has less relative HF tilt
  because gain reduction also affects the upper band.
- Separate detector high-pass 10k/82nF (194 Hz) follows both audio HP
  sections; rectifier responds mostly to mids and treble rather than bass.
  Ideal full-wave precision rectifier and ideal diode-equivalent switch
  charge 100nF through 3.3k; 1Meg release. 0.33ms and 100ms RC constants.
  The control amplifier maps envelope to -1.27..-0.7715 V through a
  0.1425 V/V slope and modest deadband; min/max bounds correspond to
  near cutoff and 6dB small-signal gain reduction in this selected cell.
  This prototype does not yet include a measured opamp or diode rectifier,
  regulator, stereo link network, or control interaction with the E26 CV.
  Actual envelope and nonlinear JFET resistance produce the gain change.
- Blend implemented as original compressor output plus blend fraction
  times the difference between full Crush output and original. No
  original pre-existing compression is diluted. At zero blend, out-in
  null was exactly zero in two test files. Bypass switch/knob automation
  and state smoothing not yet implemented in production.

## Results

All SPICE tests are single-channel, with continuous-time internal time
steps, postprocessed using coherent FFTs and nominal 0.775 Vrms per dBu.
THD (no noise) includes harmonics through 20 kHz, up to K20. Fundamental
normalized for harmonic levels. This is a stage-only signal-path experiment;
input level is the signal presented to this stage, not the plugin's input.
The stage is not run at 4x/44.1k yet.

| Input, +4 dBu | Wet output gain | THD |
|---|---:|---:|
| 50 Hz | +0.001 dB | negligible |
| 100 Hz | +0.026 dB | 0.144% |
| 200 Hz | -0.308 dB | 0.308% |
| 500 Hz | -1.949 dB | 0.421% |
| 1 kHz | -2.518 dB | 0.533% |
| 2 kHz | -2.319 dB | 0.753% |
| 5 kHz | -1.699 dB | 0.946% |
| 10 kHz | -1.477 dB | 0.982% |

At 1k/+4,+12,+18 dBu, FET divider GR 2.998, 6.041, 6.074 dB;
wet net attenuation 2.518, 5.099, 5.126 dB; THD 0.533, 0.631, 1.252%.
At 5k/+18 dBu, wet THD 2.15%, K2 -33.55 dB and K3 -47.60 dB
(normalized to fundamental).
Bass protection not absolute: 60 Hz/+12 dBu plus 1k/+4 dBu yielded
+0.306 dB at bass, -2.715 dB at 1k, 0.558% first IMD sideband-pair
RMS ratio and 0.373% second pair. +18 dBu bass yielded +0.331dB bass,
-2.994dB mid, 1.030% and 0.501% sideband ratios. This is a measurable
remaining interaction, not a zero-IMD or completely isolated bass claim.
A 1k step +4 -> +12 -> +4 dBu yielded 1.2ms attack to 90% and 82.2ms
release to 90% of the transition, estimated from the SPICE DC transfer
table and measured control voltage; actual timing varies with input.

## UI and follow-up

- Keep current E / G / X mode behavior independent of Crush.
- **Capitalize the existing control as G-Series** in the final editor
  and host display. Keep parameter ID gseries and existing automation.
- Crush dropdown/toggle reveals a 0–100% Blend pot when enabled.
- Crush disabled must be output-identical to existing E/G/X, same
  latency and bypass behavior. 0% Blend retains original output.
- Link new detector between L/R to retain image, match the FETs, test
  device tolerances, actual measured opamp feedback networks and rail
  effects, noise, stereo tracking, phase, IMD, aliasing at existing 4x,
  and 512-sample timing before integrating. Test E/G/X with dynamic
  signals after the respective VCA, including makeup effects.
- Validate against C2 curves if obtainable, but this is an original
  circuit with exploratory targets. HF fatigue and punch require
  listening tests, not only THD measurements.

## Reproduction

ngspice -b crush_r1.cir creates crush_r1_output.dat in this folder.
The Python scripts need numpy and ngspice installed. Set environment
variable NGSPICE to an alternate executable if needed. Run in order:
python probe.py, python refine.py, python dynamic.py,
python stress.py, python dynamic_imd.py, python selected.py.
Historical core.csv was generated with the initial 30-cycle fixture
before its settling/bandwidth improvements; the current script will
generate the equivalent sweep with improved settling.
selected.csv, selected_imd.csv, timing.csv are the r1 results.
Other CSVs preserve the search, comparisons, and rejected candidates.
