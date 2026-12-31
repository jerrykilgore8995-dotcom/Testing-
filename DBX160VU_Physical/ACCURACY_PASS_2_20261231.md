# 160VU accuracy pass 2: LM301 die candidate and transient convergence
Development-only, not a release. Original files and original 200 transistor-level circuit retained. New 208 candidate uses a transistor topology based on onsemi LM301A Fig 3 (https://www.onsemi.com/pdf/datasheet/lm301a-d.pdf) with National input protection (https://web.mit.edu/6.301/www/LM101A.pdf). Monolithic process parameters are estimates, fitted to nominal small-signal bandwidth, input bias and positive slew (not extracted foundry models). National and onsemi diagrams differ; this is not verified as the specific die in a vintage unit. Two LM301 instances in the detector are replaced, plus R102 nominal 150k restored in new full-board deck. Board OA1/OA6 keep the previous engineering LM301 macro. R36, other selected components and factory trim settings remain unqualified. All external detector components retained.

## Standalone LM301: unity follower, +/-15V, 30pF compensation, 10k load
| Parameter | Nominal | Fresh candidate | Error |
|---|---:|---:|---:|
| Unity follower -3dB bandwidth (nominal approx.) | 1MHz | 1.031144MHz | +3.11% |
| Positive slew | 0.5 V/us | 0.532363 V/us | +6.47% |
| Input bias current | 70nA | 70.295nA | +0.42% |
| Supply current each rail | 1.8mA | 0.738mA | -59.0% |
The last is a major failing. Typical values are not guarantees or hardware measurements. Negative slew, output current, internal frequency response, overload/offset and noise not qualified. Input transistor BF=210, lateral PNP BF=3, bias JFET parameter 135u/4, Q21 area 30 are estimates. Do not accept this as 100% accurate.

## Full actual nonlinear SPICE transients
full_160_die_fit_seeded.cir: 100 ohm per input leg, 600 ohm output, explicit ideal +/-15 and +/-24 rail fixtures. Q7 and original output stage connected. Fresh operating point Q7 +7.499624V, local driver rails +15.761564/-15.744294V. Seeds only select starting bias; no forcing at runtime. All runs verify physical DC bias and completion before reporting. Actual harmonic fit uses native adaptive timestamps, K2–K20. Harmonic numerical-floor convergence not yet demonstrated, and 100Hz result may include residual settling.
| Hz | input dBu | threshold pot | ratio pot | output dBu | THD % | K2 % | K3 % |
|---:|---:|---:|---:|---:|---:|---:|---:|
|1000|-18|.999|.001|-18.245876|.001970|.000897|.001080|
|1000|+4|.999|.001|+3.753239|.002862|.002333|.000740|
|100|+4|.999|.001|+3.734848|.029411|.019107|.012540|
|1000|-18|.5|.75|-18.264023|.011518|.002765|.011098|
|1000|+4|.5|.75|-12.448283|.098193|.047476|.084897|
|1000|+8|.5|.75|-11.770481|.097636|.046323|.084879|
|1000|+12|.5|.75|-11.091452|.096638|.044227|.084833|
|1000|+18|.5|.75|-10.071007|.093705|.037692|.084679|
|1000|+4|.5|.63|-11.386569|.091685|.044386|.079231|
|1000|+12|.5|.63|-9.591555|.090181|.041290|.079148|
At ratio pot .75, +4 to +18 dBu input changes output by 2.3773dB => 5.889:1. At .63, +4 to +12 changes output by 1.795dB => 4.457:1. Estimated .57607 position for 4:1 subsequent attempts failed DC bias, not accepted. Detector mean between -18 and +4 dBu at 1k (no compression) changes 130.978mV / 22dB = 5.9535mV/dB (0.78% below 6mV/dB nominal). No claim of accurate timing or crossover. At -60dB, physical R36 trim near 8k–75k has not converged to symmetrical cap waveform; 8k and 15k were measured but asymmetric, DC sweep encountered nonphysical states. Timing step transient tests timed out. Level and makeup calibration attempted but invalid operating point rejected.

AC with original default controls: -0.10591dB gain at 1k, 30Hz rel -0.12177dB, 20k rel -0.12283dB, max deviation 30–20k .16075dB, relative phase -37.243deg, integrated output noise 83.34uVrms (-79.37dBu model only). Noise models incomplete. DC differential -11.747mV. Factory spec sheet https://www.technicalaudio.com/pdf/dbx/dbx_160.pdf lists 0.075% K2 with infinite compression at +4dBm output, 0.5% typical K3 (frequency dependent), input noise -78dBm, attack 15/5/3ms at 10/20/30dB steps, release 120dB/s. Harmonic measurements above do NOT match factory setup, no percent accuracy reported for them. Supply standalone prior pass remains valid; full coupled supply DC and homotopy fail. CR20/R10 regulator connection and actual period part geometry unqualified.

## Native solver
Updated compiler handles explicit BJT area factors (IS, ISE, ISC, IKF, IKR, CJE, CJC scale with area; series R inversely). Flattened candidate contains 503 unknowns, 73 bipolar and 15 JFET devices, 223 resistors, 60 capacitors, 36 diode devices. Fixed-pivot plan failed when nonlinear operating region changed. Dynamic scaled-partial-pivot dense reference fallback rebuilds original Jacobian, preserving the actual device laws rather than silently outputting stale samples. Fix source-continuation RHS refresh as well. 176.4kHz, 0.01 normalized peak 1k sine, 100 samples: 0 failures, 131 dynamic pivot solves, 4 subdivisions; 1764 samples (10ms input) 0 failures, 1163 pivot solves, 67 subdivisions, 3.97668s runtime on execution host. Offline diagnostic success; not remotely real-time yet. Device stamp equivalence and audio waveform accuracy versus SPICE not established. No production GUI mapping or VST3 release.
Run:
python lm301_die_bench.py
python test_full.py full_160_die_fit_seeded.cir
python full_160_die_bench.py 4 1000 .999 .001 .05
python full_160_die_bench.py 4 1000 .5 .75 .05
python native/compile_160.py full_160_die_fit_seeded.cir native/bias.raw native/Deck.hpp
g++ -O2 -std=c++20 native/probe_160.cpp -o probe160
./probe160 1764
