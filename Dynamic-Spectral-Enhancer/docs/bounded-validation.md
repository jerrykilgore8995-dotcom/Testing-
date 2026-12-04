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

## Host test

Passing `-DCAT22_VST3_SDK=/path/to/vst3sdk` enables the validation VST3 and its host stress executable. The Linux build passed 47 SDK validator tests. In four 44.1 kHz stereo runs of 192 blocks, each with 512 frames and all three modes, the largest measured block was 10.49 ms. Median block time ranged from 3.30 to 5.09 ms. The build reports 128 samples of filter delay. All mode detector histories run continuously and only audible modes compute their output convolutions.

The host timing run and the circuit match have separate acceptance criteria. The measured fidelity is outside the release tolerances. The higher-frequency measurements cover selected Input Drive positions. The broader 1% sweep and the Windows VST3 release remain pending.
