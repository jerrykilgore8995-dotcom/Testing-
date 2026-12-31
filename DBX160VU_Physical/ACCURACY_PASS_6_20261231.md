# dbx 160VU accuracy pass 6
Development-only continuation. Production plugin untouched. No change to dbx200 or original 202C work. This pass makes a genuine full reference-generator topology, establishes a physically coupled operating-state solution, improves the RMS crossover DC symmetry, and compares newly measured quantities with factory and period third-party hardware data. It is not a completed hardware-equivalence claim.

## 1. Full LM723 internal reference generator 
TI SNVS765C page 15: https://www.ti.com/lit/ds/symlink/lm723.pdf .
Transcribed all Q1–Q25 active devices (Q1 JFET, split-collector Q3 modeled with parallel devices), D1–D5 (D1/D2 avalanche), R1–R24 including printed extra series 1k, C1 10p and C2 5p. In the prior candidate the reference was an ideal 7.15V source and bias was imposed by ideal current generators. These are removed. D3 VZ pin is not used in dbx. All board parts retained. The schematic has two resistors labeled R7; names disambiguated.
Nominal geometry candidate uses Q19 area ratio ~3. No manufacturer's process or mask parameters available. A process-sensitivity fit (lm723_pass6_fit.py) varies Q19/Q23/Q24 area, NPN/PNP beta temperature exponents, common resistor temperature coefficient and NPN beta/Early voltage. Several fit parameters reached bounds; this is one plausible fit to DC/temperature, not unique or extracted. The preliminary fit used 2.3mA as a current objective; the actual datasheet nominal is 1.7mA, so standby current remains not matched to typical. The deliberately retained fitted version is the one used in coupled tests.

Independent 5V bench (12V supply, 1mA load, 25C, 100p compensation):
| LM723 metric | Datasheet | Pass 6 |
|---|---:|---:|
| Reference at 12V | 7.15V typical | 7.14467V |
| 5V output | nominal 5V | 4.99405V |
| 12–15V line regulation | 0.01% typical | 0.00975% |
| 12–40V line regulation | 0.02% typical (LM723), 0.1% LM723C | 0.0660% |
| 1–50mA load regulation | 0.03% typical | 0.02697% |
| 30V no-load standby | 1.7mA typical, 3.5mA max | 1.9675mA (fit bench, 27C) |
| ripple rejection, no Cref | 74dB typ | 75.32dB at 1k |
| ripple rejection, 5u Cref | 86dB typ | 75.31dB at 1k |
| integrated output noise, no Cref, 100–10k | 86uVrms | 146.26uVrms |
| integrated output noise, 5u Cref, 100–10k | 2.5uVrms | 132.35uVrms |

At 24V no-load fit bench, 0/27/70C reference 7.14455/7.15003/7.14733V. Independent 5V output bench at 24V 0/70C: 4.99190/4.99382V. Standalone cold-start from 0V, 24V at 10ms, unloaded, 5u reference cap: at 70–80ms reference 7.146876V, output 4.996010V. No ideal reference source. The bypassed noise and rejection discrepancy requires further work on monolithic transistor and junction noise/PSRR; no invented excess noise injection. Component models omit characterized avalanche excess and flicker data. Regulator fit only qualified for tested conditions.

## 2. Fully coupled stability
Previous board output amplifier rails collapsed and mute gate rose near zero. Implemented continuation using voltage-current reflection pairs to smoothly connect each rail to its actual regulator. At coupling coefficient k=1, terminal voltage is identical and the reflected terminal current equals load current, i.e. the equations are exactly equivalent to a connection, not an ideal separate supply. Initial state shunts are 0 at 15ms, k=1 at 85ms. A numerical residual <1e-9 is allowed; audio windows tested after these conditions. No shunts or continuation sources in actual candidate netlist. This qualifies the connected energized state, NOT unassisted physical power-up of the complete board.

Both variants pass +4dBu 1kHz with 600ohm load:
| | OA6 old macro | OA6 transistor die |
|---|---:|---:|
| positive regulated V interval | 14.99617–14.99634 | 14.98108–14.98616 |
| negative regulated V interval | -14.99426 to -14.99407 | -14.98407 to -14.97899 |
| OA6 + supply | 13.743–15.905 | 13.797–15.957 |
| OA6 - supply | -16.400 to -14.320 | -16.452 to -14.375 |
| mute gate | -25.611 to -23.943 | -25.610 to -23.943 |
| output dBu | 3.754707 | 3.754821 |
| THD % | .00249550 | .00309875 |
| K2 % | .00212938 | .00285749 |
| K3 % | .000342645 | .000066704 |

The updated OA6 circuit uses pass5 7-terminal LM301 physical die with original 10p compensation. Same die ran in separately connected output stage with full regulator for 1.5s; no startup assist in the subnet. OA1 negative tracker still uses LM301_BOARD macro. Full-board direct OP without continuation remains unreliable. One die attempt with no separate regulator initialization failed; a later attempt with physically selected rail seeds passed as above. Another trial at near limiting and new R36 did not qualify. Previous isolated output-stage and full connected settled-state failure are now distinguished from cold-start failure.

## 3. RMS detector low-current crossover 
Found prior DC diagnostic source name was case-sensitive: uppercase VIN in ngspice .dc command failed. Corrected to lowercase vin, and performed fresh DC sweeps around 100Hz factory low-level peak (component-level input approx 0.55mVrms, equivalent to -60dB relative to 1.228Vrms balanced connector). Actual factory calibration is https://adn.harmanpro.com/product_documents/documents/607_1324058678/160-161%20Calibration%20Procedure_original.pdf ; selected R36 normally 8–75k. Factory waveform is comp pin AC symmetry, not DC current at held capacitor voltage.
Fixed-cap DC diagnostic (-.22952388V) 41 points from +.778mV to -.778mV:
| R36 | odd/even current norm ratio | endpoint difference (uA) |
|---:|---:|---:|
| 8.13375k | 12.882 | -284.956 |
| 22k | 3.270 | -70.560 |
| 37.5k | .10518 | -2.101 |
| 38k | .03687 | -.750 |
| 38.1k | .02339 | -.484 |
| 38.3k | .003552 | +.04429 |
| 38.4k | .01674 | +.3076 |
| 40.5k | .28149 | +5.554 |
| 41k | .34050 | +6.732 |

38.3k gives 99.972% reduction in the odd/even current ratio relative to 8.13k, and peak difference approaches zero. It lies inside factory R36 range. Some sweeps at adjacent R36 values did not converge; this is a diagnostic provisional selected resistor. Actual capacitor 22u remains unchanged; AC carrier tests with 38/41k under gear/trap, alternate tolerance and Euler/gmin did not complete on time. Therefore the 38.3k setting is NOT accepted as the final factory trim and the original 8.13k retained in integrated deck. R34 second-stage factory distortion trim remains to be completed.

## 4. Hardware comparisons
Primary factory manual: https://www.technicalaudio.com/pdf/dbx/dbx_160.pdf (160 page 7, not 161, 160A, 160X). Independent original 160 tested by Hugh Ford in Studio Sound February 1976: https://vintageking.com/media/article-archives/pdf/dbx-160.pdf . CLX with original silver VCA user reported 0.03% no compression and 0.38% at 20dB GR (frequency/output/trim not reported): https://groupdiy.com/threads/clx-vu-build-thread-dbx-160vu-update-rev-3.43548/page-12 . Abe considered readings plausible. CLX offers original/discrete 200 or modern THAT2180, which are not interchangeable distortion references: https://collectivecases.com/?product=clx-vu-pcbs .

| Benchmark | Reference | Measurement | Qualification |
|---|---|---|---|
| Balanced input | factory 50k; Ford 43.9k parallel .86nF at 1592Hz | 44.243k parallel .9054nF at 1584.9Hz | 11.51% below factory nominal; +0.78% R and +5.28% C vs measured hardware |
| CMRR | Ford >60dB 50Hz and 1k | 92.07dB at each | nominal perfectly matched resistors; actual tolerances unqualified |
| Output impedance | factory 25ohm typical | 22.000ohm hot / 21.986ohm differential at 1k | -12.0%; actual 22ohm series resistor |
| Output 600ohm | +24dBm / 12.3Vrms | 12.294Vrms +24.008dBu, .00345% THD | output subnet can deliver target; no clipping threshold claimed |
| Bridging output | +26dBu/15.5Vrms | 12.48Vrms +24.14dBu at 8V driver | higher level test unqualified pending completion |
| Frequency response | Ford 20–20k within 0 to -.5dB at unity | full coupled 100Hz -0.01513dB relative 1k | two points only; separate section AC response available, not full FR or phase |
| K2 limiting at +4dBm | factory .075% | .008181% at +3.935dBu 100Hz | 89.1% below nominal; lower is not necessarily fidelity, original VCA variation and calibration |
| K3 limiting | factory .5% typical | .560788% at +3.935dBu 100Hz | +12.16%; factory frequency not explicit, so provisional |
| THD limiting | CLX .38% at 20dB GR | .561195% at ratio max, +14dBu input, 100Hz | conditions differ; not exact error |
| No-compression THD | CLX .03% | .00310% 1k, .00143% 100Hz macro | level and VCA variation unknown; not exact error |
| Attack 10/20/30dB | 15/5/3ms | 14.18/6.174/2.714ms (pass4 full board) | -5.47/+23.49/-9.53%; must retest pass6 |
| Release | 120dB/s | 119.10dB/s (30dB, pass4) | -0.75%; smaller step program dependence |
| 4:1 ratio | 4:1 | 4.028:1 (pass4 provisional calibration) | +0.71%, low endpoint not fully settled |
| Noise | -78dBm input shorted | no valid full-board noise result | not qualified |
| max input | +21dBu 8.7Vrms | not qualified | pending |
| threshold, max ratio, makeup, metering, turn-on/off, power | manual values | not fully qualified | pending |
| SMPTE IMD | Ford ~.1% low level no GR, 1.2% 4:1/10dB GR | not measured | pending |

The near-factory 100Hz high-ratio run used physical front-panel makeup pot ramp and then held .934, threshold .5, ratio .999, input +14dBu, load 600, old OA6 macro, actual coupled rails, no startup assistance in final window. +3.935dBu output; K2 .008181%, K3 .560788%, THD .561195%. The manual's K3 reference lacks exact test tone frequency, so no assertion that 12.16% is exact model error. Need match factory R27/R34 procedures, verify exact ratio/threshold stages and repeat using die OA6 with robust startup. No full hardware accuracy percentage or VST3 claim.

## Reproduction and remaining
See accuracy_pass6_measurements.json and included scripts. Main progress: real internal LM723 reference, successful coupled output-stage energized state with transistor OA6, near factory output-voltage headroom, original measured impedance, crossover DC null, near-factory limiter harmonic benchmark. Still open: true 100Hz crossover AC symmetry and factory R34 trim, LM723 bypassed noise/error rejection, full cold startup and rail transformer/parasitics, fully settled factory calibration, complete compression/phase/noise/IMD/headroom measurements and 44.1k real-time VST3. All changes isolated on development branch.
