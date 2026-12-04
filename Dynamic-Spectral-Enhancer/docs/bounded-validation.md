# Bounded engine validation

The bounded engine uses offline captures of the ideal-rail Cat. 22. The input calibration uses −18 dBFS at +4 dBu. The Input Drive and post-circuit Output Trim use the handoff's linear-in-dB range of −24 to +24 dB. Integer positions 0–100 therefore correspond to 0.48 dB per step.

## Control grid

Each distinct effective source voltage and frequency needs one SPICE transient per mode. Input positions that produce identical effective drive share that transient. Output Trim applies an exact linear scale to the primary waveform after the transformer voltage ratio. Its magnitude does not change phase, THD, detector voltage or band current.

```sh
python3 scripts/measure-control-grid.py --mode encode --frequency 100 850 --level -48 -36 | gzip -1 > encode-grid.csv.gz
python3 scripts/compare-bounded-grid.py build/Cat22BoundedRender encode-grid.csv.gz --error-pct 10 > encode-errors.csv
```

The 100 Hz and 850 Hz sweep covers all 10,201 position combinations at −48 and −36 dBu in each mode. It uses 756 SPICE transients and yields 122,412 rows. The 50% Output Trim slice is archived with the validation results. Output settings other than 50% scale the voltages as described above, so their relative errors repeat.

In Stock, 376 of 404 source-level, frequency and Input Drive cases were within 10% of SPICE fundamental amplitude. Phase was within 5° in 378 cases. In-band THD was within the 10% tolerance or the 0.001 percentage-point floor in 54 cases. Seven Stock, 195 Vocal and 14 Boom cases met the combined amplitude, phase, THD and renderer timing limits. Across the output positions, that is 21,816 of the 122,412 control combinations.

The higher-frequency spot check covers five equally spaced Input Drive positions, all Output Trim positions, the same two source levels and 1, 5, 10, 15 and 20 kHz. It yields 15,150 rows across the three modes. All 150 independently compared settings met the 5° phase check. The combined criteria passed at 71 settings. The separate bounded alias capture uses the offline band-limited reference to measure products that fold into the host band.

At −20 dBu and 20 kHz, the Stock bounded renderer put a folded third harmonic at 15.9 kHz, measuring −61.8 dBFS with the fundamental normalized to 0 dBFS. The band-limited SPICE waveform measured −101.7 dBFS in the same bin.

New comparisons use 5% relative gain and THD, a 5° phase limit, and a 0.001 percentage-point absolute THD floor. The grid reports gain, phase and THD pass status independently. When there are no harmonics below Nyquist, the THD field is unassessed and the row needs a folded-spectrum test.

The wider SPICE sweep uses 101 Input Drive positions at 50, 200, 400, 2000, 3000, 7000 and 12000 Hz, in all three modes and at eight source levels from −60 to +22 dBu. The schedule spans the drive range first and fills in intermediate settings. A checkpoint avoids recomputing the same effective drive. The saved snapshot covers completed measurements only.

```sh
python3 scripts/measure-control-grid.py --frequency 50 200 400 2000 3000 7000 12000 --level -60 -48 -36 -24 -12 0 12 22 --output-position 50 --cache sweep-cache > expanded-grid.csv
```

```sh
python3 scripts/measure-native-bandwidth.py --bounded-renderer driven build-bounded/Cat22BoundedRender --frequency 15000 20000 --level -40 -20 > bounded-alias.csv
```

## Program validation

The AC extraction measures each branch's Norton drive at the physical mix port. It removes the current returning through the branch resistors before deriving the four contributions. The fit uses those measured transfers, per-band detector histories and gain/phase curves learned from measured SPICE branch currents. The program recorder can also capture the two attenuators' gate-to-source voltages, the timing capacitor and the bootstrap node.

```sh
python3 scripts/extract-bounded-linear.py > bounded-ac.csv
python3 scripts/capture-bounded-program.py captures --program bass-step vocal-step bright-step dense holdout percussive drive-bass drive-bright
python3 scripts/fit-bounded-bands.py bounded-ac.csv captures BoundedProfile.h --training-extra drive-bass drive-bright --balance-levels
cmake -S bounded -B build-bounded -DCMAKE_BUILD_TYPE=Release -DCAT22_BOUNDED_PROFILE="$PWD/BoundedProfile.h" -DCAT22_BOUNDED_AVX2=ON
cmake --build build-bounded
python3 scripts/compare-bounded-program.py build-bounded/Cat22BoundedRender captures
```

The drive cases cover seven amplitude plateaus across low and high frequency content. The model excludes the holdout and percussive cases from fitting. Their latency-aligned relative waveform RMS error was 14.25% and 18.17% in Stock, 8.14% and 6.61% in Vocal, and 21.37% and 29.70% in Boom.

The seeded, band-limited pink-noise burst was also held out. Stock measured 10.08% relative waveform RMS error and +0.24 dB RMS level error.

## Four-branch spectral-balance test

The flat stimulus uses nine equal-amplitude tones from 100 Hz to 10 kHz. The bright stimulus keeps the same amplitudes and phases through 7.5 kHz and raises only 10 kHz by 6 dB. The recorder captures quiet and driven versions in Stock, Vocal and Boom. The comparator reports the line voltage, each band's loaded current and the band contribution estimated after removing the return current from the shared mix node. The branch estimates use the small-signal port admittance. It also reports the actual SPICE control voltages and the line spectrum outside the nine input-tone bins.

```sh
python3 scripts/capture-bounded-program.py comb --program comb-flat-quiet comb-bright-quiet comb-flat-driven comb-bright-driven
python3 scripts/compare-bounded-comb.py build-bounded/Cat22BoundedRender comb bounded-ac.csv > comb-validation.csv
```

For the driven Stock pair, the 10 kHz line output increases by 4.68 dB in SPICE and 4.85 dB in the bounded engine. At 3 kHz the input is unchanged and band 4's estimated line contribution drops by 3.71 dB in SPICE and 2.26 dB in the bounded engine. Band 4's SPICE control voltage rises by about 108 mV. The agreement at the line output can therefore hide a larger error within the compressor branch.

The AC waveform check removes only the independently reported DC offset from the same aligned analysis window. This avoids interpreting the mean of a short, active audio interval as circuit bias. On the driven Stock pairs, the current bounded engine measures 7.40% relative waveform error for the flat stimulus and 6.61% for the bright stimulus.

The fitted gain curves can also use a separate quiet SPICE interval as the bias reference. Fitting current around that circuit bias improved the held-out Stock and Boom multitone waveforms, while the driven Stock band's 3 kHz response still exceeded 5%. This calibration is available through `--bias-reference percussive`, which uses only the silent opening of that capture.

The `shape-steps` capture adds training signals with changes in both level and relative energy above 3 kHz. The paired comb signals are held out of that fit. In the shape-trained candidate, the measured band 4 change at 3 kHz improved from −2.26 to −3.73 dB against −3.71 dB in SPICE. At 10 kHz, the same band's change was +2.28 dB against +3.20 dB in SPICE. The driven bright line spectrum outside the nine input bins measured 0.49% in the candidate versus 1.56% in SPICE. These discrepancies keep the candidate outside the fidelity gate.

```sh
python3 scripts/capture-bounded-program.py captures --program shape-steps
python3 scripts/fit-bounded-bands.py bounded-ac.csv captures ShapeProfile.h --training-extra drive-bass drive-bright shape-steps --balance-levels
```

The band 4 spectral fit uses two 256-tap filters derived from the measured band 4 transfer. It fits the remaining upper-band Norton current using the ratio of rectified high- and low-band detector probes. The fitting tool limits the omitted impulse tail to 0.1% of the absolute tap sum. The correction tapers out of the 3 kHz region. Profiles generated without this fit produced sample-identical output in the compatibility check.

The 10 kHz comb pairs in all three modes calibrate this candidate. A new Stock pair with 11.5 kHz as the boosted tone stays outside calibration, along with the program holdouts.

| Driven Stock test | SPICE band 4 change | Shape fit | Spectral fit |
| --- | ---: | ---: | ---: |
| 10 kHz boost, measured at 3 kHz | −3.71 dB | −3.73 dB | −3.73 dB |
| 10 kHz boost, measured at 10 kHz | +3.20 dB | +2.28 dB | +2.87 dB |
| 11.5 kHz boost, measured at 3 kHz | −4.55 dB | −4.02 dB | −4.03 dB |
| 11.5 kHz boost, measured at 11.5 kHz | +2.52 dB | +1.99 dB | +2.60 dB |

The calibrated candidate passes band 4's gain, phase and response-change limits at 3 kHz and 10 kHz in the original pair. In the independent pair, it passes at 11.5 kHz and misses the relative response-change limit at 3 kHz with a 0.52 dB error. The driven 10 kHz bright line spectrum outside the input tones is 0.49% versus 1.56% in SPICE. The full fidelity gate remains open.

```sh
python3 scripts/capture-bounded-program.py captures --program comb-flat-quiet comb-bright-quiet comb-flat-driven comb-bright-driven
python3 scripts/capture-bounded-program.py captures --mode encode --program comb-flat-quiet-11500 comb-bright-quiet-11500 comb-flat-driven-11500 comb-bright-driven-11500
python3 scripts/fit-bounded-bands.py bounded-ac.csv captures Band4Profile.h --training-extra drive-bass drive-bright shape-steps --balance-levels --bias-reference percussive --band4-spectral-fit --band4-extra comb-flat-quiet comb-bright-quiet comb-flat-driven comb-bright-driven
python3 scripts/compare-bounded-comb.py build-bounded/Cat22BoundedRender captures bounded-ac.csv --mode encode --boost-frequency 11500 > band4-holdout.csv
```

The Linux VST3 built with this profile passed 47 SDK validator tests. Three 44.1 kHz stereo host runs at 512 frames per block peaked at 6.50 ms, 4.73 ms, and 7.91 ms. These measurements cover this Linux validation host.

## Host test

Passing `-DCAT22_VST3_SDK=/path/to/vst3sdk` enables the validation VST3 and its host stress executable. The Linux build passed 47 SDK validator tests. In four 44.1 kHz stereo runs of 192 blocks, each with 512 frames and all three modes, the largest measured block was 10.49 ms. Median block time ranged from 3.30 to 5.09 ms. The build reports 128 samples of filter delay. All mode detector histories run continuously and only audible modes compute their output convolutions.

The host timing run and the circuit match have separate acceptance criteria. The measured fidelity is outside the release tolerances. The higher-frequency measurements cover selected Input Drive positions. The broader 1% sweep and the Windows VST3 release remain pending.
