# Real-time investigation

The release requirement is a complete stereo plug-in within 11.6 ms per 512-frame host block at 44.1 kHz, with the stated SPICE accuracy limits. This investigation measures the circuit engine. Plug-in, resampling and meter costs are additional.

## Where the sample time goes

The initial Cat. 22 deck has 371 unknown voltages per channel. It has 399 resistor stamps including the device series resistances, 76 capacitors, 58 BJTs, 14 JFETs and 42 diodes. At 4×, a stereo 512-frame host block needs 4,096 nominal internal steps.

In the 16-block stereo stress run, stock mode required 187,978 full residual evaluations and 69,885 Jacobian factorizations. That is approximately 11,749 residual evaluations and 4,368 factorizations per host block. Only one internal sample entered subdivision, and no samples were rejected. The repeated whole-circuit work on ordinary steps dominates the block expense.

The optional bipolar lookup evaluates the selected physical models with cubic Hermite interpolation of junction current, depletion charge, and their slopes. It uses the analytic law outside the table's voltage range. The fitted transistor parameters and circuit connections remain the same. A sampled grid spanning the selected models found a maximum relative terminal-current discrepancy of approximately 1.3 parts per million above the 10 nA normalization floor. The checked 4× SPICE comparisons remain within 0.152 dB and 2.68° at the selected frequencies. The stereo lookup stress medians were about 157 ms on the Linux runner. The largest block was 193 ms.

## Comparison with the existing engines

[176 Live](../../plugin/176-live/README.md) precomputes its linear transition. Its nonlinear equations solve for device currents at the host rate. Its source reconstruction targets individual circuit ports, which lets it evaluate the physical devices at the corrected voltages. The Cat. 22 currently keeps the full transient nodal system in the Newton loop at its internal rate.

The [609 implementation](https://github.com/jerrykilgore8995-dotcom/609/tree/08b2bc0196a05d3ff11bde6e7112d2ef0ba84a73/native) uses a 466-unknown stereo deck, BDF2, generated sparse kernels, and waveform-based starting estimates. It can finish a Newton step with a linearized charge update when the junction correction is small. Its one-second transient probes on this Linux runner measured 17.346 ms mean in mode 0 and 37.567 ms in mode 5. The user's Windows hardware results are a separate measurement. A scratch port of the 609 structure to the Cat. 22 stock parts measured 52.872 ms stereo median and 102.396 ms maximum at 44.1 kHz with zero rejected samples. This port has not passed the Cat. 22 accuracy gates.

## Native-rate experiments

The experiment based on the 176 source reconstruction starts from the Cat. 22's own linearized conductance, capacitance and source vector at each operating point. The correction is the circuit current residual `(s_discrete - s) C V`, applied before the nonlinear solve at the capacitor nodes. The benchmark exports the actual device-law Jacobians so the correction can be reproduced:

```sh
build/Cat22LinearReference 0 stock.bin
build/Cat22LinearReference 1 vocal.bin
build/Cat22LinearReference 2 boom.bin
python3 scripts/fit-native-defect.py NativeDefect.h stock.bin vocal.bin boom.bin
```

The optional `-DCAT22_EXPERIMENTAL_DEFECT=/path/to/NativeDefect.h` uses the generated trapezoidal profile at its fitted rate with prewarp set to zero. The input is delayed by 80 samples. The exported binary header contains the unknown count and the input, pin 4, and line-primary node indices as four little-endian 32-bit integers. The row-major conductance and charge-derivative matrices and source vector follow as 64-bit floats.

At −40 dBu, the 44.1 kHz trapezoidal prototype with this correction measured within 0.013 dB and 0.26° at 850 Hz, 10 kHz, 15 kHz, and 20 kHz in all three modes. The measured Boom-mode 10 kHz in-band THD was 0.0212% versus 0.0809% in SPICE, and the table-accelerated 44.1 kHz prototype still took about 71–72 ms median per stereo block. BDF2 changed that harmonic result to about 0.0484% and did not close the timing gap. A held-current modal transition also failed the harmonic and timing checks. None of the native-rate prototypes pass the release gate.

## Exact series reduction and section testing

Nine capacitors' series junctions connect only to the two capacitors in their respective pair. Eliminating those junctions with the series-capacitance formula removes the artificial leakage paths from the nodal model and leaves 362 unknown voltages and 67 capacitor stamps. The physical SPICE reference retains both capacitors. The generated 4× baseline measured maximum gain and phase errors of 0.152 dB and 2.672° in 24 comparisons with zero rejected samples.

The offline `partition-small-signal.py` diagnostic retains the circuit section boundaries and computes the linearized response from section modes. In Stock, retaining 71 internal dynamic modes at the 200 kHz cutoff measured peak errors of 0.0061 dB and 0.0036° versus the unreduced DC-linearized system, across 30 Hz–20 kHz. This measures linear behavior at one operating point. Large-signal tests require a solver that keeps the device residuals and stage loading.

## Band-limited offline comparison

[The Stock-mode audit](../measurements/comparisons/native-bandwidth-encode.csv) compares a native 44.1 kHz trapezoidal source-correction build and an 88.2 kHz prototype to offline ngspice. The reference runs at 705.6 kHz and is low-passed before decimation to 44.1 kHz. The audit measures the fundamental separately from the bins where harmonics above Nyquist would fold.

At −40 dBu and 20 kHz, corrected 1× measured +0.037 dB and +1.59° of line-output error. Its 4.1 kHz folded second harmonic was −64.6 dBFS with the fundamental normalized to 0 dBFS. The filtered reference was −131.1 dBFS at that bin. The 2× prototype brought that bin below −190 dBFS in the same test.

At −20 dBu, the corrected 1× 20 kHz render diverged by 13.65 dB and rejected 24 samples. The 2× prototype finished with zero rejected samples, but its fundamental still differed by 1.20 dB and 16.0°. These measurements establish a driven high-frequency error and show how 2× affects it. The release rate remains undecided.

The 1× deadline test returned exit code 5. It measured about 76–82 ms median and 111 ms maximum per stereo 512-frame block on this runner, with zero rejected samples in the stepped multitone. The 4× physical solver remains a comparison baseline. The 11.6 ms requirement remains open.
