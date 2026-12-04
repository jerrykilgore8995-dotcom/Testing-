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

## Stock, Vocal and Boom

The small-signal sweep covers 20 Hz to 40 kHz and retains unwrapped phase and group delay. Separate settled tone runs measure gain, phase and K2–K20 at 50 Hz, 850 Hz, 5 kHz, 10 kHz and 20 kHz at −60 and −20 dBu at the module source. Encode, direct and decode are in the SPICE results alongside both modifications.

Orchid documents lifting R109 and R209 for Vocal. Boom applies the same open circuit to R309 and R409. In the measured burst cases, the simulated AC leakage from each lifted branch stays below 0.3 femtoamp RMS. The 1 PΩ resistance is a numerical representation of an open circuit in SPICE. The C++ circuit sets the corresponding mixing conductances to zero. Enabled branch currents are recorded at the mix node. A branch can contribute phase cancellation as well as reinforcement.

[Orchid Electronics Vocal modification](https://www.atomheartstudio.com/gears/Dolby%20Cat%2022%20mod_2.pdf)

## Native renderer

The flattened SPICE deck defines the resistor and capacitor network, transistor terminals, model coefficients, and mode-dependent connections. The renderer loads each mode's SPICE operating point as a seed and runs a native DC Newton solve before the first sample. In transient it stamps the semiconductor currents and charges and the trapezoidal capacitor companions into the same nodal system. A symbolic degree ordering limits sparse LU fill. Each Newton iteration updates the Jacobian. A rejected timestep gets one retry as two half steps. The benchmark records any rejected samples that remain.

The native device equations cover bipolar transport, Early and high-injection effects, junction leakage and charge, fixed terminal resistances, and nonlinear JFET channel and diode currents. Remaining model differences include fixed base spreading resistance where the SPICE card specifies current dependence, a linear approximation for the external share of split base–collector depletion capacitance, and incomplete model equivalence in extreme overload and reverse avalanche. The comparison tests apply the same source voltage, ideal rails and primary loading.

At 44.1 kHz and −40 dBu, the native line output agrees with SPICE within 0.008 dB at 850 Hz in all three modes. At 15 kHz the unwarped phase error reaches about 87°. Testing at an internal rate of 176.4 kHz with prewarp at 15.5 kHz brings line output within 0.152 dB and 2.68° of SPICE across the measured 850 Hz, 10 kHz, 15 kHz and 20 kHz points in all three modes. Each of those renders completes without rejected samples. Prewarping changes the circuit's effective timestep slightly at low frequencies, so dynamic matching still needs verification.

The standalone one-channel engine is over the host's 11.61 ms budget on the Linux runner. Raw capture-block timings omit plugin and resampler overhead. At 176.4 kHz, one 512-frame host block requires four 512-step circuit blocks. Target Windows performance, a complete burst and multitone equivalence suite, host resampling/alias checks, and production VST3 validation are still open.
