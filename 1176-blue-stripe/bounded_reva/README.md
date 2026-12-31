# Bounded Rev A development core
Original 125–216 schematic audio path; 106 unknowns/142 devices versus the
158/226 nominal full circuit. Actual input/output transformer windings,
physical nonlinear discrete preamp/line amplifier, Q1, C1/R6/R7/C6, original
input/output pots, AC ratio ladder and load remain. The control amplifier is
represented by its measured small-signal input port (78.2503 kΩ || 20.3 pF
after the original 1 µF coupling capacitor). DC sidechain control is a
closed-loop-reference fitted independent timing state, not a literal simulation
of the removed control amp/rectifier transistors. The core has a fixed
26-iteration maximum (6 primary + 20 fallback) per sample, no recursive retries, no per-sample allocation.

Raw control voltage target and attack/release timing are fitted ONLY from
C1-open direct measurements. C1-connected audio preamp fundamental
measurements independently calibrate the transfer from raw control state to
the analog gain cell. The independently calibrated gate-voltage domain is integrated before the physical gain cell, rather than applying a nonlinear transfer after integrating CV; this preserves 63% gate recovery without changing the static audio-transfer fit. The actual C1 feedback component remains in the audio
network. C1-open distortion plays no role in the calibration. Physical
component and PSU/noise parity must still be measured; aggregate output noise
is a preliminary estimate from the physical reference, not per-device parity.

The complete 20,453,005 condition grid is a **prediction grid**, generated
from direct measured anchors. The dense immutable 16-bit tables total about
78 MiB, shared by all instances; table quantization is checked for every
condition. Predictions outside the measured interpolation support are marked
as extrapolated or physics-only, not direct measurements. Reference validation
requires directly measured conditions and new withheld tests. Windows CPU
validation uses 44.1kHz/512 and both 2x/4x oversampling with noise on.

Two separate timing criteria are recorded: C1-open raw control recovery and
factory audible 63% final amplitude recovery. They differ at slow release;
an optional audio-only release scale tests the factory bound without altering
raw timing state. It is not silently substituted for the C1-open audible
reference. Default scale=1.0. The VST source adapter retains existing UI
artwork and controls; the build option is non-release. No VST delivery until
audio equivalence, timing, factory procedure, CPU, and physical parity pass.

Independent input-pot validation: `validate_input_pot.py` directly tests the
original nodal circuit and the existing bounded candidate with input rotation
at 0, 25, 50, 69.0715, 75 and 100%, terminal input at -20, -10, 0, +10 and
+20 dBu, all five ratio switch states and a fixed output position. It
includes five attack/release combinations per fixed-level fixture, separately
matched 4 and 10 dB GR endpoint runs (within the tested terminal range), and
C1-connected harmonic/THD/audio transfer at 20, 100, 1000, 2000, 5000, 10000
and 20000 Hz, GR on and off. The 20 Hz tests use the slow release position.
Actual loaded terminal level is independently calibrated to within 0.02 dB;
source voltage and transformer-stage loading are retained in results.
Planned paired conditions: 750 fixed release, 120 matched release, 2100 C1-on
audio. Unreachable depths and failed nonlinear solves are not passes.
The sweep is a new representative direct validation dimension, not an
exhaustive 1% input-pot sweep or a claim of hardware parity.
