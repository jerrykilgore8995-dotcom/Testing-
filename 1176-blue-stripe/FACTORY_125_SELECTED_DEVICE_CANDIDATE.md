# Rev A 125–216 release investigation — selected-device experimental candidate

## Result and limitation
This candidate retains the exact factory 125–216 C1/R6/R7/C22/C6, user-specified C27/R54/attack pot and release network. These are simulated results, not independent new hardware measurements. The original profile stays the default. The optional Windows VST3 uses a different plug-in ID/name to avoid replacing the previous build. Do not claim 95% hardware match.

**Important:** The FD333 reverse current is independently modeled from its forward I–V fit. The 3 nA per diode candidate is an upper-bound, constant reverse-current approximation; Fairchild's documented max is at 125 V and 25 C, not the actual several-volt reverse bias in the 1176. It is not proof either original diode leaked 3 nA. Physical low-voltage leakage and original FET transfer measurements would establish the correct nominal device profile. The default remains unchanged pending that comparison.

## Causal isolation
- Correct blue-stripe Q1 network is C1 .15uF in series with R6 2.2M from drain to gate and R7 2.2M || C6 6.8pF from gate to CV, C22 .22uF from CV to grounded source. Hairball Rev A/B confirms this topology (https://library.hairballaudio.com/docs/fet_rack_a_doc_v1.12.pdf#page=3).
- Independent static gain-vs-gate fixture predicts full-circuit 63% final output release 527.98ms vs 541.25ms fast and 3110.22ms vs 3146.25ms slow. RMS output prediction error 0.05–0.06dB. No evidence output transformer or line amp is the cause.
- Later LN gate/source circuitry is different (https://medias.audiofanzine.com/files/urei-1176ln-manual-473204.pdf#page=12); service comparison is a useful engineering check, not a serial-specific historical measurement.
- FD333 Fairchild 1973 datasheet: 3nA maximum reverse leakage at 125V/25C https://bitsavers.trailing-edge.com/components/fairchild/_dataBooks/1973_Fairchild_Discrete_Products_Databook.pdf#page=165 . Original forward-model IS=5.4pA does not establish actual reverse leakage. At R56 max two 3nA reverse currents can shift CV by ≈30mV, versus ≈1.54mV at fast R56. The resulting Q1 cutoff changes audible release without artificially shrinking C1 charge storage.
- 2N5457 data https://www.mouser.com/datasheet/2/308/2N5457-D-33159.pdf#page=2 : IDSS 1–5mA, yfs 1–5mS at VDS=15V/zero gate, yos <=50uS. First BETA=1.25m diagnostic fails full datasheet limits (IDSS=6.10mA, yfs=6.08mS, yos=74.97uS) and is rejected. Candidate BETA=.001071428571, LAMBDA=.008, VTO=-2, same operating Ciss card yields IDSS=4.777mA, yfs=4.765mS, yos=33.96uS. This is a permissible selected part, not a measured U2244.
- All cases calibrated separately to one-dB drop at terminal 0dBu, 1kHz, GR off.

## Timing
20:1, attack fastest, 2kHz, measured loaded input -10/-30dBu, 600-ohm load. Absolute high GR and incremental GR are retained separately. UREI later LN procedure: https://thehistoryofrecording.com/Manuals/UREI/Urei%201176LN%2001.pdf#page=36 . For the nominal 1-second hold at slow release measured 10.031dB absolute high GR, 10.0005dB incremental, t63 final amplitude 1010.75ms; baseline 3146.25ms at 10.011dB absolute (11.351dB incremental). Candidate slow with 0/0.3/1/3nA additional leakage: 2408.25/2102.75/1621.75/1010.75ms. The 100Meg C1 leakage stress-test only reached 8.02dB high GR; it is excluded from matched comparison.
- Exact incremental 10dB: fast, 10ms hold 52.75ms (9.984dB), 100ms hold 64.75ms (10.005dB), 1s hold 193.75ms (10.021dB); baseline 10ms 77.25ms, 1s 413.75ms. This is program dependence, not a fixed time constant.
- Absolute high GR 10.007dB (11.392dB incremental), fast 1s hold 301.75ms. Direct 2x/44.1k native core 301.25ms; slow 1015.25ms vs SPICE 1010.75ms. 0 solver failures; four retries each. Native/SPICE model parity <0.45%, not hardware parity.
- 20kHz output-envelope attack at matched ~10dB, fastest already exceeds 63% uncompressed gain reduction in first 25us half-cycle (reported center 12.5us is not exact resolution); slowest 262.5us for 63% gain reduction. This is not the UREI peak-to-minimum criterion, which is not established by this half-cycle fixture.
- Static, matched 10dB Q1 gain-cell THD 2kHz/-10dBu: candidate 1.119% with C1, 12.128% without; baseline .531% with C1, 5.623% without. Full-output 1.133% candidate vs .545% baseline with C1. C1 cancellation is still active; candidate has higher simulated distortion and requires actual vintage hardware comparison. No arbitrary gain or timing coefficient added.

## Reproduction
`python circuit/factory125_discharge_sweep.py selected` / `python circuit/factory125_candidate_device_limits.py` / `python circuit/factory125_candidate_validate.py` / `python circuit/factory125_candidate_distortion.py`.
Generate separate native header: `python circuit/stage10_export_native.py factory_125 4 runtime esr no-reference selected-fd333-upper`.
Direct native: `g++ -std=c++17 -O3 -DNDEBUG -DREVA_FACTORY125_SELECTED_FD333 realtime/factory125_native_timing.cpp -o native`; `python circuit/factory125_candidate_native_parity.py ./native`.
Windows VST3: CMake `-DBUILD_EXPERIMENTAL_VST3=ON -DBUILD_FACTORY125_SELECTED_CANDIDATE=ON`. Baseline stays macro-off. All timings deliberately no host plugin CPU validation yet. Full-grid CI explicitly flags unmatched rows, and grid timing/attack measurements are simulations.
