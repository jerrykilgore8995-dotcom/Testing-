# Native factory Q-bias calibration candidate — 2027-01-02

Baseline: 22235af78052cb0b07504f2c330c046f831cea84. Retains the full C1 model, nominal 5 MΩ release pot, original physical component values, and 600 Ω output termination. Only the Q-bias trim constant is changed on this candidate branch. The accepted baseline branch is untouched.

## Test setup and results
Native solver at 44.1 kHz host sample rate, 2x oversampling, same voltage conversion and float IO as the plugin. AC RMS (DC removed), deterministic tone (stochastic noise disabled), measured input terminal voltage. GR off, ratio 20:1, fast release. The load was the normal 600 Ω. Test-only adjustable-load copy uses identical conductance at 600 Ω. Settling convergence verified explicitly; a 0.55 s observation falsely indicated 1 dB at .25220384. Do not use that trim.

UREI production test, 2 kHz, -10 dBu measured input, input electrical position .8, output .17472932253121798; generator nominal -10.02323424 dBu.
- Cutoff trim 1.0, 6 s: 10.00047958 dBu AC RMS.
- Original trim .29208142088882771, 10 s: 10.00047518 dBu AC RMS (drop .00000440 dB).
- New trim .2695, 12 s: 8.999489479 dBu AC RMS (drop 1.000990101 dB).
- New trim gate -1.490860218 V at end; THD 3.29876429%; meter -3.210154935 dB before compression. Original THD .1053209966%; current meter -0.81298675 dB at the same low-signal fixture.
- 10 s bracket .2694/.2697, output RMS 8.986403354/9.030114504 dBu.
- Zero solver failures.

Hairball Rev A calibration, 1 kHz, 0 dBu measured input (input electrical position .675, an approximation of its 24 dB panel position), output .19585530640686002; nominal generator -0.0022958588 dBu.
- Cutoff trim 1.0, 10 s: 11.00064310 dBu RMS.
- New trim .2695, 12 s: 9.995883342 dBu RMS.
- Drop 1.004759758 dB. THD 3.179910251%, zero solver failures.

References: https://thehistoryofrecording.com/Manuals/UREI/Urei%201176LN%2001.pdf (production test #10); https://www.hairballaudio.com/blog/resources/build-guides/calibration (Q Bias).

## Status
Candidate only. This is an audio-output calibration, not a gate voltage target; it is not evidence that the GR-meter null/zero/tracking, ratio curves, THD, release or attack are now calibrated. The physical Q1 knee creates higher distortion at the new bias; this must be measured against hardware. The meter must be adjusted as in the factory procedure. A host-loaded VST3 build has not been measured, and a clean-start run with the new compile-time trim has not yet been verified. The prior generated DC seed is unchanged; the native solver solves DC on initialization.

Do not regenerate the realtime header from the older SPICE calibration JSON without reconciling the native factory fixture and the original retained 5 MΩ netlist. The historic SPICE result used input electrical position .9 and is not interchangeable with these measurements.
