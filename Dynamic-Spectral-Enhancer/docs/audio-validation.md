# Audio verification

The audio verification uses the ideal-rail fixture. The working rail values are 18.0, 10.0, 9.1, 3.8 and 3.2 V. The existing full-card deck retains the regulator and tone circuitry for separate bench work. The ideal audio fixture omits the non-audio tone and meter circuits. It includes the line stage, loading network, and ideal transformer ratio.

## Dolby Cat. 35 checks

| Check | Ideal-rail result | Published window |
| --- | --- | --- |
| 12 individual band gain/law points | All AC and DC readings pass | Gain 16–18 mV, Law 1 55–63 mV, Law 2 67–77 mV, DC 6–8 V |
| Pin 4 encode, 3 mV source | 16.102 mV RMS | 15–17 mV |
| Pin 4 direct, 3 mV source | 5.019 mV RMS | 4.8–5.2 mV |
| Pin 4 decode, 3 mV source | 1.636 mV RMS | 1.5–1.7 mV |

The separate line test gives 1.986 V RMS and 8.480 V DC from 300 mV at 850 Hz. Full-card measurements including the discrete rail are recorded in [the component reference](reference.md). The host transformer model uses turns ratio and the nominal reflected load. Its frequency-dependent magnetics have yet to be characterized.

In direct mode the ideal-ratio line model stays within 0.226 dB of its 1 kHz gain from 30 Hz to 20 kHz. Set for +8 dBm into 600 Ω at 1 kHz, it measures 0.00252% THD at 1 kHz. With that source setting, 40 Hz to 20 kHz spot checks peak at 0.0141% THD. These model results are below the Model 361 limits of 0.1% at 1 kHz and 0.2% across the specified band. The comparison is for the ideal-rail direct fixture with reflected transformer loading. The complete hardware input network, transformer magnetics, and record/playback link need separate verification. [Dolby Model 361 specification](https://richardhess.com/manuals/Dolby/dolby_361.pdf#page=10)

## Stock, Vocal and Boom

The small-signal sweep covers 20 Hz to 40 kHz and retains unwrapped phase and group delay. Separate settled tone runs measure gain, phase and K2–K20 at 50 Hz, 850 Hz, 5 kHz, 10 kHz and 20 kHz at −60 and −20 dBu at the module source. Encode, direct and decode are in the SPICE results alongside both modifications.

Orchid documents lifting R109 and R209 for Vocal. Boom applies the same open circuit to R309 and R409. In the measured burst cases, the simulated AC leakage from each lifted branch stays below 0.3 femtoamp RMS. The 1 PΩ resistance is a numerical representation of an open circuit in SPICE. The C++ circuit sets the corresponding mixing conductances to zero. Enabled branch currents are recorded at the mix node. A branch can contribute phase cancellation as well as reinforcement.

[Orchid Electronics Vocal modification](https://www.atomheartstudio.com/gears/Dolby%20Cat%2022%20mod_2.pdf)

Raw data are in [the SPICE measurements directory](../measurements/spice). This includes AC sweeps, single tones, stepped bursts at 100 Hz, 1 kHz and 5 kHz, and 100 Hz + 5 kHz and 5 kHz + 10 kHz two-tone runs. The stepped tests capture detector control voltages and each physical mixing current alongside the loaded output. The remaining dynamic and IMD matrix still needs verification.

## Native renderer

The flattened SPICE deck defines the resistor and capacitor network, transistor terminals, model coefficients, and mode-dependent connections. The renderer loads each mode's SPICE operating point as a seed and runs a native DC Newton solve before the first sample. In transient it stamps the semiconductor currents and charges and the trapezoidal capacitor companions into the same nodal system. A symbolic degree ordering limits sparse LU fill. The solver predicts the next sample from the accepted voltages, residual, and capacitor current. It reuses the sparse Jacobian factorization while the residual contracts and refreshes it after large corrections or poor progress. Residual-only evaluations use the same device equations through a scalar path. The 2 nA convergence tolerance is unchanged. A rejected timestep is retried from the last accepted state using up to eight smaller steps. The benchmark records any rejected samples that remain.

The native device equations cover bipolar transport, Early and high-injection effects, junction leakage and charge, fixed terminal resistances, and nonlinear JFET channel and diode currents. Remaining model differences include fixed base spreading resistance where the SPICE card specifies current dependence, a linear approximation for the external share of split base–collector depletion capacitance, and incomplete model equivalence in extreme overload and reverse avalanche. The comparison tests apply the same source voltage, ideal rails and primary loading.

At 44.1 kHz and −40 dBu, the native line output agrees with SPICE within 0.008 dB at 850 Hz in all three modes. At 15 kHz the unwarped phase error reaches about 87°. Testing at an internal rate of 176.4 kHz with prewarp at 15.5 kHz brings line output within 0.152 dB and 2.68° of SPICE across the measured 850 Hz, 10 kHz, 15 kHz and 20 kHz points in all three modes. Each of those renders completes without rejected samples. Prewarping changes the circuit's effective timestep slightly at low frequencies, so dynamic matching still needs verification.

The 16-block stereo stress runs complete with zero rejected or nonfinite samples in each mode at all three tested internal rates after adding bounded timestep subdivision. The same stimulus produced rejected samples at 44.1 and 88.2 kHz with a two-substep fallback. At 176.4 kHz with prewarp, stereo median wall time is about 358–375 ms per 512 host frames on the Linux runner, compared with an 11.61 ms host budget. This short stress run exercises startup, stepped multitone levels, return to silence, and separate channel states. Raw capture-block timings omit plugin and resampler overhead. At 176.4 kHz, one 512-frame host block requires four 512-step circuit blocks. Target Windows performance, a complete burst and multitone equivalence suite, host resampling/alias checks, and production VST3 validation are still open.

## Factorization reuse benchmark

The generated ideal-rail deck has 379 voltage nodes, eight of them fixed. The earlier solver refactored the entire 371-unknown system for every Newton correction. The updated solver uses a cached sparse factorization for prediction and correction when the residual contracts and uses precomputed reciprocals in its triangular solves. ngspice runs offline to generate the reference and compile-time deck. The renderer and stress benchmark link the native circuit library.

In a sequential rerun of the stereo stress benchmark on Linux, the 176.4 kHz / 15.5 kHz prewarp baseline measured 382–389 ms median per 512 host frames. Factorization reuse reduced it to 284–287 ms, with no rejected or nonfinite samples in either run. The optimized 44.1 kHz medians were 120–124 ms. The timing files retain each mode separately. The 176.4 kHz solver's steady-state change versus the previous solver stayed below 0.00006 dB, 0.00002° and 0.00006 percentage points THD across the paired outputs and tested tones. Those figures measure the effect of optimization. SPICE-to-native differences are larger and are recorded in the comparison CSVs.

At 88.2 kHz with 14 kHz prewarp, the tested points reached 0.531 dB magnitude error and 17.58° phase error against SPICE. That configuration falls outside the 0.5 dB / 5° comparison limits. The 176.4 kHz result remains within those limits at the measured points and exceeds the 11.61 ms stereo timing budget. A Windows timing and VST3 host test remain pending.

## Partitioned solver benchmark

The compile-time matrix schedule partitions the 371 unknowns into 68 input and filter nodes, four 59-node compressor branches, 61 output nodes, and six retained ports. Each partition contributes its Schur complement to the same retained matrix. The retained voltages feed back into every partition in the same Newton step. Port loading, device equations, integration rate, and the 2 nA convergence criterion all remain in the native solve. AVX2 factors the four identical band layouts together and back-solves them across vector lanes. Passive R/C terms contribute directly to the Newton residual, with charge reassembled at each accepted step.

The packed solver keeps the measured 176.4 kHz / 15.5 kHz prewarp comparison within 0.152 dB and 2.68° of SPICE at the tested settings and frequencies through 20 kHz. Both engines finished the short stereo stress sequence with zero rejected or nonfinite samples. Across the 196,608 paired internal output samples, the two solvers differed by less than 4 nV peak. With the same AVX2 compiler settings on this Linux runner, per-mode stereo medians were 260–270 ms for the runtime schedule and 212–226 ms for the packed schedule. The packed deadline test returned 5 against the 11.6 ms limit. Its maximum observed block was 379 ms. This is an offline engine measurement without resampling, meters, or host overhead. Windows real-time acceptance remains open.
