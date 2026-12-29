# Bus Compressor v0.19 — circuit-derived stereo compressor
Windows x64 VST3, six variants using the same nominal 82E26/82E27 topology:
- Cubic: ngspice 202C nonlinear DC grid, bicubic interpolation, 2x audio oversampling, trapezoidal timing.
- Linear: same grid, bilinear interpolation, 2x audio oversampling, backward Euler timing.
- Precision: same nonlinear grid, bicubic interpolation, 4x cascaded oversampling, trapezoidal timing.

- Variance: same 4x engine, four independently solved 202C specimens with 2–5% pair AREA mismatch, nominal factory-trim estimates retained.

- Variance1: same model with precisely 1% pair mismatch, same signs as Variance.

- GoldCanPrimary: selected 4x model with independent 1–3% pair mismatch. See documentation/V12.md; v0.7 accepted decisions are in V07.md.

v0.17 names the primary VST3 Bus Compressor and consolidates the G-Series, X-Logic, noise, sidechain HPF and new phase-aligned parallel Blend controls in a collapsible Settings drawer. The original DSP is unchanged at 100% Blend; 0% uses a linearized, uncompressed reference through the same oversampling chain. See documentation/V17.md.

v0.18 adds optional stereo-linked 2N5457 Crush after the VCA (46/48/49% gate feedback, default Crush 2 when enabled), and independent Crush Blend. Off by default. The original VCA path, detector, main Blend reference and 90-sample latency are unchanged. See documentation/V18.md for measured physical-model, phase, alias, stereo, CPU and regression limits.

v0.19 leaves the original 4x VCA engine unchanged and raises ONLY the auxiliary Crush cell to a local 16x FET KCL solve and 8x linked peak detector. Circuit parameters, controls and 90-sample latency retained. See documentation/V19.md for the 243-point isolated alias sweep, full-engine tests, sample-exact legacy regression and CPU limitations.

v0.16 adds a physical series-film sidechain HPF switch (Off/60/100/150 Hz) to the primary E/G-Series/X-Logic modes. The C18 detector coupling model is retained. See documentation/V16.md.

v0.15 adds a third X-Logic voicing (single trimmed THAT2181A per VCA and matched low-loss signal capacitors). See documentation/V15.md for the measured model endpoints and limitations. E and G retain their existing circuits; Mix Amp remains hidden and disabled in the primary build.

v0.14 adds an experimental G-series fixed-1%-mismatch switch to GoldCanPrimary, replacing and disabling Mix Amp in that build. Default E mode remains the original full 1–3% engine. Comparison to the measured FX G384 is documented in V14.md and gseries_mismatch_g384_v14.csv. v0.13 was an editor-only update (V13.md).

New 1.5:1 position in all six variants uses switched 120k/27k R40/R41 in the E26 ratio network, not gain scaling. Original ratios retain their settings. See documentation/V06.md.

This is a complete integrated compressor engine, NOT an experimentally verified
90% reconstruction of the hardware. All six model signal AND detector
VCAs, patch input/output stages, original ratio resistors, threshold and
makeup controls, timing, control and rail loading, analog noise and hum.
The optional console mix amplifier is a linear SPICE-derived equivalent
(calibrated current-input boundary); individual console channels are outside
the scope. Default patch-level input, +18 dBu = 0 dBFS full-scale sine,
10k output load. Threshold displayed as nominal 1kHz dBFS calibrated at 4:1.
Bypass is latency compensated. Noise can be disabled for harmonic analysis.
No lookahead. 60 host samples 2x, 90 host samples 4x.

Reference: independently entered dbx 202C rev02 device connectivity and
82E26/82E27 stereo path, TI NE5534 and TL081 period macro models, National LM324 family proxy for CA324 and National LF351. All reference device model
files must be acquired separately. The original 202C factory trim procedure
and matched transistor device parameters are still unavailable, thus
provisional values are not guaranteed to reproduce the actual vintage unit.
Actual 202C port impedance in provisional model is ~800 ohm; historical
datasheet quotes 650 ohm, with conflicting 750 ohm series resistor drawing.
The user-facing controls are modeled through the actual nominal resistor
networks; original service manual confirms ratio switch assignment.

Run offline reference with Python and ngspice: see netlists/reference/run_reference.py.
Original drawings https://www.ka-electronics.com/images/SSL/ssl_82E26.pdf
https://www.ka-electronics.com/images/SSL/ssl_82E27.pdf
Module schematic: https://proaudiodesignforum.com/images/pdf/dBx_200_202_202C_2001_2000T_202XT_Schematics_Merged.pdf
TI vendor model resources: SLOJ049 (NE5534), SLOJ069 (TL081), SGLM009D (LM324).
Model assumptions and source links: documentation/PHYSICAL-MODEL-REQUIREMENTS.md.
Historical v0.2–v0.5 test files are not v0.6 performance evidence.

## Build and test
Windows x64 MSVC, CMake 3.22+, JUCE 8.0.6 from upstream:
cmake -S . -B build -G "Visual Studio 17 2022" -A x64
cmake --build build --config Release --parallel 2
g++ -O3 -std=c++17 tests/bench.cpp -o bench && ./bench
g++ -O3 -std=c++17 tests/audio_test.cpp -o audio && ./audio
g++ -O3 -std=c++17 tests/extended_test.cpp -o extended && ./extended
For regeneration: python tests/generate_spice_table.py --ngspice ngspice
(Requires numpy). Review VCA resistor/device models before regenerating.

## Remaining hardware accuracy gates
Real E-series reference measurements for full input/output transfer, phase,
harmonics K2..K20 at many levels and GR settings, IMD, noise spectrum,
exact unit's power rail noise and device matching, timing and ratio curves.
The reduced op-amp and diode equations are not exact macro-model transient
simulations and retain reduced input/rectifier stages; the primary audio/detector TIA differential law and output impedance are fitted at actual nominal loads. Cap nonlinear charge
coefficients and leakage/ESR are representative estimates, not original
part measurements; actual dielectric selection and tolerances remain unknown.
No 90% hardware accuracy claim is established by comparison to a provisional
SPICE reference. No proprietary GUI or SSL branding reproduced.
