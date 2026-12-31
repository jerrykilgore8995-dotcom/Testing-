# 160VU accuracy pass 3 — actual load PSU replay, LM301 current, native numerical reference
Development-only. No production changes. The pass-2 converged board remains the reference; pass-3 LM301 and PSU iteration are not promoted as validated production circuits.

## LM301 detector amplifier: independent measured bench
The Q17B mirror area is an unidentified monolithic geometry, not a known period mask dimension. Changed estimated area .5 -> 5.05; retained every external RMS component and LM301 compensation capacitor. No artificial parallel supply current source. This parameter fits quiescent current at the expense of bandwidth/slew. It is a candidate, not a verified die extraction.

| 30pF compensation, ±15V, 10k load | nominal | pass 2 | pass 3 isolated |
|--|--:|--:|--:|
| rail current | 1.8mA | .738143mA | 1.799727mA |
| input bias magnitude | 70nA | 70.2953nA | 70.1629nA |
| follower -3dB, interpolated | approx. 1MHz | 1.012232MHz | .838683MHz |
| positive slew, 0->5V | .5V/us | .516237 | .613034 |
| negative slew, 5->0V | .5V/us magnitude | -.520692 | -.519582 |
| gain BW at gain 10 | approximate 1MHz | .838545MHz | .822979MHz |
| gain BW at gain 100 | approximate 1MHz | .824265MHz | .820225MHz |

Source: https://www.onsemi.com/pdf/datasheet/lm301a-d.pdf ; National LM101A/LM301A https://web.mit.edu/6.301/www/LM101A.pdf ; TI LM301A datasheet. Typical nominal values are not limits or actual part measurements. The revised die is not accepted into the board: +4dBu transient with no compression and compression setup failed bias/initial stepping checks on the actual board. In the -60dB factory detector trim fixture at 100Hz, odd/even cap harmonic magnitude ratio improved from 41 and 20 in previous test to 17.55 and 11.81 at 8k and 15k, respectively (different tolerances and startup phase, not a controlled A/B); 30k–75k timed out. Factory symmetry is not established.

## PSU to board replay
Measured reference board's quiescent load currents from individual fixture rail sources: +52.5496, -29.8295, +6.58910, -4.42772 mA (±15, ±24 nodes; signed current into board). Simulated existing separate regulator under these physical loads, transient rectified mains 60Hz 0.2s, retained transformer winding/ESR assumptions. Replayed 50ms rail waveforms on the *pass-2 detector board*, 100ohm per input leg, 600ohm output, 1kHz +4dBu input, threshold .999 and ratio .001. Guarded physical DC: Q7 7.499645V, local OA6 rails +15.366161/-15.673600.
| Rail | regulator DC (V) | settled mean (V) | ripple Vpp |
|--|--:|--:|--:|
| +15 |15.000738 |15.000734 |.00093865 |
| -15 |-14.998650 |-14.998644 |.00096240 |
| raw + |24.426302 |22.988974 |1.177818 |
| raw - |-24.523478 |-23.512137 |.697312 |

Full audio transient completed 50ms. Ideal rails THD .002861694%; ripple replay .002851866%; gain -0.246761dB vs -0.245649dB. K2 .002332724% vs .002302962%, K3 .000740133% vs .000548730%. Harmonics K2-K20 fit on native adaptive grid. THD not equivalent to THD+N, and sidebands/hum not included. Mean settled replay loads: +50.0567, -29.1625, +6.71190, -4.65544 mA. Second iteration regulator p-p ripple .853mV/.876mV; raw 1.14287V/.690959V; corresponding board fell into invalid Q7=.12094V / OA6 negative rail=.08353V DC state; rejected, do NOT use resulting output. One-way replay is not a simultaneous full regulator solve nor a convergence proof. Replay script now rejects invalid bias outright.

## Calibration and timing
Isolated actual component control circuit driven by the prior measured 100Hz +4dBu detector average (-31.456624mV) yields R63 level trimmer fraction .226827751 (11.341388k/38.658612k split), R79 level exactly -11mV per factory setup. This is an isolated candidate only, not calibrated on the full transient circuit. Ratio control fixture varying R43 shows inconsistent rectifier DC branches, so no R43 calibration accepted. Full board +20dB envelope test initialized physically but timed out; no timing reported. Factory manual: https://www.technicalaudio.com/pdf/dbx/dbx_160.pdf ; actual attack/release and symmetry remain acceptance blockers.

## Native numerical reference
Optional SuiteSparse UMFPACK backend, current 503-unknown pass-2 deck, unchanged stamps, dynamically pivoted sparse numeric factorization; cached symbolic pattern and sparse structural keys. Dense fallback retained. Linux diagnostic optional libumfpack.so.6, not a Windows dependency decision. At 176.4kHz, 1764 input samples, .01 peak normalized, 1kHz:
- Pass 2: 3.97668s, 0 failures, 1163 dynamic pivots, 67 refined samples.
- Pass 3: 1.64311s, 0 failures, 1163 dynamic pivots, 67 refined samples, RMS .00695506.
- 58.7% runtime reduction / 2.42x speedup, but 164x slower than real-time for this stimulus. Not an optimized release.
- Direct sample-by-sample comparison of old dense fallback and new sparse fallback at same 1764 samples: max absolute difference 2.4343e-10 normalized output units; RMS difference 1.9869e-11; relative RMS difference 2.8567e-9 (-170.88dB). This validates numerical equivalence on this stimulus, not hardware or ngspice waveform agreement. Native solver agreement with ngspice not yet established. Full audio and calibration tests above are SPICE.

## Reproduction
python lm301_pass3_extended.py lm301_die_candidate.lib
python lm301_pass3_extended.py lm301_die_pass3.lib
python supply_partition_pass3.py
python supply_partition_pass3.py .05005670243317664 -.029162531005900997 .006711898453067354 -.0046554387588525455  # intentionally rejected bias in measured second pass
python control_pass3_cal.py
timeout 70 python full_160_step_pass3.py 20 -18
g++ -O2 -std=c++20 native/probe_pass3.cpp -Wl,-l:libumfpack.so.6 -o probe_pass3
./probe_pass3 1764

Remaining: actual period transformer/723 data, selected trim parts, supply coupled-state stiffness, LM301 crossover, factory detector symmetry/attack/release, ratio and meter, device noise/ESR, measured hardware comparison and real-time Windows VST3. No model can be honestly claimed 100% based on these bench tests alone.
