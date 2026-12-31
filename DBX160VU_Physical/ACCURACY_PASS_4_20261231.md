# dbx 160VU — accuracy pass 4
Development-only. Previous model retained. No production plugin modified. New model includes 5 previously omitted common-substrate isolation diodes on the CA3083, and further fits the LM301 die's unknown process/area estimates with the documented 500-ohm internal resistor and the actual external compensation intact. All existing external detector/board components retained; factory-selected R63/R43 are investigated as trimmer settings, not guessed substitutions.

## LM301 independent retest (30pF, ±15V, 10k load)
The published onsemi schematic has a 500-ohm resistor; this value was retained despite an earlier exploratory fit that tried changing it. Final fit parameters are estimates (not proprietary mask geometry), and do not imply identification of an original 1970s die. Re-run with lm301_pass3_extended.py lm301_die_pass4.lib.

| Spec | Typical | Pass 3 | Pass 4 independent | Error vs typical |
|--|--:|--:|--:|--:|
| supply current |1.8mA|1.799727mA|1.791919mA|-0.45%|
| input bias |70nA|70.1629nA|70.1938nA|+0.28%|
| unity follower -3dB (approx benchmark)|1MHz|.838683MHz|1.008090MHz|+0.81%|
| positive slew |.5V/us|.613034|.502170|+0.43%|
| negative slew magnitude|.5V/us|.519582|.521937|+4.39%|
| GB product at gain 10|approx 1MHz|.822979MHz|.959380MHz|-4.06%|
| GB product at gain 100|approx 1MHz|.820225MHz|.953228MHz|-4.68%|

The fit did NOT qualify large-signal gain. Additional loaded DC sweep: 10k load +14.1954/-12.9919V swing, Avol 82.653k; 2k load +13.9759/-12.9501V swing, Avol 72.099k vs typical 160k, minimum 25k; typical gain remains 55% low although above min. Old model 2k sweep had a nonmonotonic branch jump; pass 4 did not. Input offset 0.136mV (selected nominal estimate, rather than measured original part; datasheet typical 2mV). Additional noise, common-mode, temperature and current limiting not qualified. Reference: onsemi LM301A https://www.onsemi.com/pdf/datasheet/lm301a-d.pdf ; Signetics 1981 data manual https://bitsavers.trailing-edge.com/components/signetics/_dataBooks/1981_Signetics_Analog_Data_Manual.pdf ; National https://web.mit.edu/6.301/www/LM101A.pdf .

## CA3083 substrate
Intersil FN481 states collector-substrate isolation diode per transistor and common pin 5. The previous three-terminal BJT model omitted the physical diode paths leaving R8/C5 attached to an otherwise unloaded substrate. Added five explicit junctions (BV 60V typical, IS=10f and CJO=2p sensitivity assumptions, not extracted parameters). See https://datasheet.octopart.com/CA3083-Intersil-datasheet-50321.pdf . At 100Hz -60dB relative, R36=8.1k, physical carrier peak startup yielded odd/even cap harmonic sum ratio 6.64; at 41k in a continuous-trim fixture with old die and substrate paths 1.18, but output drift and short duration mean this is not qualified factory symmetry. Long 37k and 41k runs with new die timed out. No selected R36 change accepted. The isolated peak-start 1k nominal detector transient completed; virtual-ground input errors transiently reached 52mV, another unqualified area. The substrate-only board rerun retained pass-2 +4dBu THD .0028614%.

## Full-board startup and audio
Plain OP still reaches nonphysical rail collapse; seeding all prior nodes and UIC failed. Temporary test-fixture shunt conductances start from a prior physically valid board OP, fade to exactly zero at 15ms, and audio begins at 20ms. Only post-zero-conductance waveforms with Q7 7.4–7.6V and OA6 rail sign/magnitude validated are measured. This is a legitimate assisted initial-state solve, NOT proof of unassisted physical power-up. The board candidate contains no shunts. All audio results in this section use ideal regulated/raw rail test fixtures, 100ohms per input leg and 600ohms load.

| Input dBu | Hz | TH pot | ratio pot | Output dBu | THD % | K2 % | K3 % |
|--:|--:|--:|--:|--:|--:|--:|--:|
|4|1000|.999|.001|3.753362|.00234078|.00172022|.00078436|
|4|1000|.5|.75|-12.579761|.0907210|.0409358|.0801953|
|12|1000|.5|.75|-11.222593|.0892256|.0376019|.0801467|
|4|1000|.5|.575|-10.997373|.0818160|.0369838|.0722926|
|12|1000|.5|.575|-8.992908|.0804096|.0339038|.0722174|
|4|100|.999|.001|3.738300|.00132116|.00128948|.00017466|

First five are 80ms diagnostics; not necessarily completely settled. Last is 500ms, R63=.2001; RMSOUT drift only -.0000994mV between half-windows. Short 180ms 100Hz measurement overstated THD at .01975% due settling, and level calibration was premature. Long run establishes much lower settled THD at 100Hz, not THD+N. Harmonics not yet tested under factory infinite-ratio/+4dBm output condition. Local slope .575 gives 8/(2.0044655)=3.9911:1; .75 gives 5.8946:1.

## Factory calibration
Factory service target -11mV at level/test point with 1.228Vrms 100Hz input. At R63=.2213 the 180ms sample looked correct but the 500ms time-weighted mean was -12.59383mV. Recalibrated R63 fraction .2001, 10.005k and 39.995k segments; actual 500ms time-weighted mean -10.963666mV, 0.33% error. Fixed trimmer only, no artificial correction.

Wide factory ratio calibration: threshold minimum, input -26/+14dBu (40dB delta relative 1.228Vrms), physical pot travel assumed .575 for 4:1 marking pending actual taper. At .7 R43, .22 R63, 80ms output delta 11.097815dB, ratio 3.6043; at R43=.24 (12k), R63=.2213 output delta 10.150105dB, ratio 3.94085; at R43=.20 (10k), output delta 9.933403dB, ratio 4.02682. At .2123 (10.615k), R63=.2213, 140ms, output -37.750640 and -27.820857dBu => 4.02828:1, 0.71% high. Both still drift .30–.33mV between final half windows. The 300ms high endpoint with final calibrated R63=.2001 completed (-27.755181dBu, RMS drift -.00309mV), but low endpoint timed out even at relaxed tolerance. Therefore R43 remains provisional: no claim of fully settled factory calibration or production setting. R63 and R43 are independent physical trimmers.

## Actual full compressor timing
1000Hz, input base -16dBu, TH pot .5, ratio .999, original C15 22uF, actual gain change extracted by synchronous local cycle analysis. Measure 63% of observed gain change. 480ms full-board nonlinear transient in every case; initial assist electrically zero. Input close to threshold (base gain -.788dB); not exactly calibrated limiter threshold. Factory values from https://www.technicalaudio.com/pdf/dbx/dbx_160.pdf .

| input step | GR change | attack | factory attack | error | release central 20–70% |
|--:|--:|--:|--:|--:|--:|
|10dB|9.8299dB|14.17993ms|15ms|-5.47%|81.401dB/s|
|20dB|19.6343dB|6.17447ms|5ms|+23.49%|110.149dB/s|
|30dB|29.4593dB|2.71396ms|3ms|-9.53%|119.100dB/s|

The factory release nominal 120dB/s and documented program dependence: 30dB step within .75%, the smaller step results are finite-drop central slopes rather than asserted constant release specs. Isolated detector using pass-2 LM301 with substrate: 15.1468, 6.4847, 2.7682ms for 10/20/30; corresponding central release 86.102, 112.611, 121.025dB/s. New LM301 isolated 20dB step 6.4922ms and 112.745dB/s. No timing capacitor modification to force a fit.

## Coupled PSU
Previous standalone supply replay only partly represented loading. Full simultaneous regulator and audio board ran 180ms with temporary initial-state assistance and it opened at 15ms; +15V rail subsequently varied between 14.27549 and 15.59904V, outside physical acceptance 14.8–15.2V. Result rejected; no audio THD from this run accepted. LM723 estimated internal macro and stability remain major blockers, as do period transformer winding/core and regulator reference diode models. TI LM723 internal topology and typical regulation: https://www.ti.com/lit/ds/symlink/lm723.pdf .

## Native port
Flattened updated deck into 503 unknowns, 73 BJTs, 41 diodes (5 new substrate diodes), 15 JFETs, 223 resistors, 60 capacitors. Pass-3 optional UMFPACK solver and old physically valid SPICE bias used as diagnostic initialization, not optimized standalone startup. 1764 samples at 176.4kHz, input .01 normalized peak, zero failed samples, 1162 dynamic pivots, 78 refinements, normalized RMS .006955, 3.5343s runtime. Native remains too slow and was not waveform-compared against SPICE after model changes. Unsupported q model parameters: XTI XTB XCJC NK EG ITF VTF XTF. Not production-ready.
Reproduction:
    mkdir -p native_pass4
    python full_160_pass4_seed.py  # generates pass4_old_bias.raw before rejecting new unassisted OP
    python native/compile_160.py full_160_die_pass4_seeded.cir pass4_old_bias.raw native_pass4/Deck.hpp
    cp native/Circuit_pass3.hpp native/Sparse_pass3.hpp native/probe_pass3.cpp native_pass4/
    g++ -O2 -std=c++20 native_pass4/probe_pass3.cpp -Wl,-l:libumfpack.so.6 -o probe4
    ./probe4 1764

## Acceptance
Use accuracy_pass4_measurements.json for raw numerical summaries. Main improvements today: component-level array substrate topology, LM301 six nominal small-signal/supply/slew benchmarks within 5%, real full compressor timing and physical level calibration, candidate ratio calibration, passing native offline sample test. Remaining: large signal gain/negative swing and actual LM301 process data, true low-current crossover symmetry, fully settled ratio calibration/threshold/meter tracking, regulator stability, passives and noise characterization, factory THD/phase/impedance/max level comparisons, native equivalence and real-time Windows build. 100% hardware accuracy not claimed.
