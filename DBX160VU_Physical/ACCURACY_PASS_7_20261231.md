# 160VU physical-model accuracy pass 7
Development branch only; no production VST3 modifications. Original dbx 200 VCA, RMS external resistors/capacitors, and board values retained.

## LM723 internal reference and correct datasheet bench
TI SNVS765C, figure 4 and tables pp. 2–4: https://www.ti.com/lit/ds/symlink/lm723.pdf . The prior test placed the bypass capacitor at REF; the manufacturer places it on the divider midpoint P. Corrected R1=2.15k, R2=4.99k, R3=R1||R2=1.50259k, 100p compensation, +12V, 1mA load, 25C. Physical reference circuit retained; fitted only unknown transistor geometry/process estimates, with 6.2V and 5.7V printed breakdowns held fixed. Some fit parameters reach bounds (e.g. NPN BF=450/VAF=500, split PNP fraction .15); models therefore remain estimates, not foundry extraction. No artificial noise source or ideal reference.

| quantity | factory typical | pass6 corrected fixture | refined pass7 |
|---|---:|---:|---:|
| reference | 7.15 V | 7.142404 V | 7.151973 V |
| 5V output | 5 V | 4.990980 | 4.997705 |
| no-bypass noise, 100 Hz–10 kHz | 86 uV | 146.135 | 100.729 |
| 5u bypass noise, same BW | 2.5 uV | 3.14239 | 2.22760 |
| no-bypass rejection, 121 Hz | 74 dB | 74.8908 | 73.7746 |
| 5u bypass rejection, 121 Hz | 86 dB | 87.6579 | 88.1311 |
| no-bypass worst 50Hz–10k | 74 dB typical | 73.1007 | 72.8679 |
| 5u bypass worst 50Hz–10k | 86 dB typical | 82.5330 | 81.7899 |
| input 12→15V line regulation | .01% typ/.1% max | not repeated | .01193% |
| input 12→40V line regulation | .02% typ/.2% max | not repeated | .09015% |
| load 1→50mA regulation | .03% typ/.15% max | not repeated | .01759% |
| 30V standby | 1.7mA typ | previous fit ~2.3mA | 1.7475mA |

The last four refined rows use the fit measurement conditions, not separate independent qualification. The independently repeated noise, ripple and DC points are from lm723_pass7_datasheet.py. 100.729uV is 17.13% high; 2.2276uV is 10.90% low (noise amplitude). Worst bypass rejection remains 4.21dB below the typical; independent bandwidth test is reported rather than claiming 86dB across the band. R8/Q20/R14 contribute most to the unbypassed floor; no arbitrary changes to printed resistors. Model lacks characterized flicker and avalanche-excess noise data.

## Output and startup
Cold-start test switches original phase-opposed secondaries on at 0V zero crossing, UIC, all capacitors uncharged, no nodeset/continuation/shunt. The output stage and supply subnet includes transistor-level LM301 OA6 and original output mute FETs; other board loads represented by fixed current. At 1.48–1.50s, with new regulator:
VP 15.016982–15.017059V; VN -15.014973 to -15.014894V; mute gate -13.848 to -12.813V; differential DC output approximately 0.19–0.29mV. Factory supply limits +15V±50mV, -15V±200mV satisfied without changing R16. Old regulator also cold-starts in output subnet. Full board direct cold-start timed out at 90s without final data; no full-board startup pass claimed.
Separate output transient (physical PSU, fixed external loads, energized initial state):
| load | target | measured | THD |
|---|---:|---:|---:|
|600 ohm | +24 dBm | +24.00759 dBu, 12.29367Vrms | .0034465% |
|10k | +26 dBu | +25.99064 dBu, 15.44663Vrms | .00208965% |
With previous regulator +26.46758 dBu at 10k gives .74338% THD; do not label this additional headroom without specifying clipping/distortion criterion. The full audio path may have lower headroom. Direct cold-start full board, transformer winding details, powered-down behavior remain unqualified.

## Input/phase/noise
Full signal/control/meter topology with *fixed ideal rails* and previous output macro (full_160_die_fit_seeded.cir), unity settings, linearized OP. NOT fully coupled dynamic measurements. Input/output small-signal level -0.24498dB at 1kHz. Relative gain/absolute phase:
20Hz -0.26357dB/+16.695deg; 100Hz -0.01521dB/+3.226deg; 1k 0dB/-1.278deg; 5k +0.08471dB/-8.430deg; 10k +0.16088dB/-18.151deg; 20k -0.11979dB/-38.424deg.
20–20k approximately ±0.27dB normalized 1k, reasonable vs Ford's 0 to -0.5dB original unit, but small HF rise and phase not independently matched. Noise 82.67uVrms output = -79.44dBu from 20–20k, input-referred 85.04uVrms = -79.19dBu after correction for -0.245dB gain; factory equivalent input typical -78dBm. Nominally 1.19dB lower, but lacks actual ripple and excess noise; not a full hardware noise pass.

## RMS crossover
Factory 209 calibration: https://adn.harmanpro.com/product_documents/documents/595_1324058194/160-161%20Calibration%20Procedure_original.pdf . 100Hz, 1.228Vrms reduced 60dB, variable R36 8–75k. 208 drawing is surrogate; actual 209 comp-pad assignment not confirmed. COMP1 internal LM301 node used as explicitly provisional diagnostic.
Previous DC null 38.3k does NOT translate to AC stability. 2ms accurate transient shows -224mV to +60.5mV input swing at nominal sub-mV stimulus and cap drift -0.226→-0.329V. Output excursions and time step ~24ns reveal high-frequency oscillation. Earlier model also oscillates. Feedforward bench inverting unity gain with datasheet 150p and add 15p interstage compensation stable for hybrid pass5 at resistive 10k feedback; not sufficient in nonlinear log application. Published National topology (https://web.mit.edu/6.301/www/LM101A.pdf p13) has 120Ω/650Ω/65Ω/7.5k and pin8 to bias node, different from onsemi representative topology (https://www.onsemi.com/pdf/datasheet/lm301a-d.pdf p2). Separate candidates tested but failed independent DC follower qualification, so not substituted. 20 internal compensation/capacitance variants did not eliminate oscillation. CA3083 substrate and die capacitance sensitivity including very large 10x junction capacitors temporarily stabilizes a 1ms test but is not physically supported by published model and unqualified at carrier crossover. Actual 20ms carrier test at original 8.134k and 12k runs normally; odd COMP1 component 36.58/53.38uVrms respectively, even 0.970/2.164uVrms; 18k–38.3k timed out or unstable. Retain 8.13k in board rather than accept DC null. Factory R34 trim not finished.

## Conclusions
Integrated pass7 candidate uses revised LM723 only. No VCA or production-code changes. Earlier pass6 connected energized full-board results, timing/ratio comparisons are not reclassified as newly measured pass7. Further physical work needed for complete full-board startup, accurate 209 low-current dynamics and R34, actual full-board phase/noise/IMD, factory timing and ratios, independent hardware references and real-time nodal VST3. No overall accuracy percentage claimed.

## Integrated energized-state retest
First new-regulator full-coupling attempt reached correct supply/output-stage rail voltages but mute remained active at 0.18s; result rejected. Retest initializes the mute capacitors/nodes to the known energized state using the same continuation scheme and releases all assistance by 15ms, physically couples supplies by 85ms. At +4dBu 1kHz, 600Ω, final 20ms: both residuals exactly zero, positive rail 15.013255–15.014420V, negative rail -15.012333 to -15.011158V, OA6 positive 13.798–15.958V, negative -16.451 to -14.375V, mute gate -25.608 to -23.942V. Output +3.754780dBu, THD .00309530%, K2 .00285339%, K3 .00006820%. This independently validates the revised regulator in the connected energized board and is not a full cold-start validation.
Same fully coupled steady-state conditions at 100Hz +4dBu: output +3.739043dBu, -0.015737dB relative to 1k, THD .00530068%, K2 .00367361%, K3 .00211263%. All continuation assists zero in final window. This differs from previous macro-based 100Hz distortion and is not claimed to be a hardware THD match without matching test conditions.
Fully coupled high-ratio 100Hz, +14dBu input, threshold .5, ratio .999, physical makeup .934 after ramp and all assists zero: +4.035623dBu output, THD .578763%, K2 .0545027%, K3 .572032%. Versus factory nominal K2 .075% (-27.33% relative) and K3 .5% (+14.41% relative). Factory tone frequency for nominal figures not explicitly stated; only approximate comparison. This is not the separate ratio-3 R27/R34 factory calibration.
Brownout sensitivity check with rail-aware clamps/bias currents in the existing TL082/4558/LM301_BOARD macros (not actual silicon models) did not complete a 30ms full cold-start within the 60s limit; not substituted.
