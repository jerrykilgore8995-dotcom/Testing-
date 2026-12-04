# Bounded engine validation

The bounded engine uses offline captures of the ideal-rail Cat. 22. The input calibration uses −18 dBFS at +4 dBu. The Input Drive and post-circuit Output Trim use the handoff's linear-in-dB range of −24 to +24 dB. Integer positions 0–100 therefore correspond to 0.48 dB per step.

## Control grid

Each distinct effective source voltage and frequency needs one SPICE transient per mode. Input positions that produce identical effective drive share that transient. Output Trim applies an exact linear scale to the primary waveform after the transformer voltage ratio. Its magnitude does not change phase, THD, detector voltage or band current.

```sh
python3 scripts/measure-control-grid.py --mode encode --frequency 100 850 --level -48 -36 | gzip -1 > encode-grid.csv.gz
python3 scripts/compare-bounded-grid.py build/Cat22BoundedRender encode-grid.csv.gz --error-pct 10 > encode-errors.csv
```

This slice covers all 10,201 position combinations at each of two source levels and two frequencies. It uses 252 SPICE transients and yields 40,804 rows. The 50% Output Trim slice is archived with the validation results. Output settings other than 50% scale the voltages as described above, so their relative errors repeat.

In the driven fit, 376 of 404 source-level, frequency and Input Drive cases were within 10% of SPICE fundamental amplitude. Phase was within 5° in 378 cases. In-band THD was within the 10% tolerance or the 0.001 percentage-point floor in 54 cases. Seven cases met the combined amplitude, phase, THD and renderer timing limits, equivalent to 707 of the 40,804 control combinations.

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

## Host test

Passing `-DCAT22_VST3_SDK=/path/to/vst3sdk` enables the validation VST3 and its host stress executable. The Linux build passed 47 SDK validator tests. The 44.1 kHz stereo run processed 192 blocks of 512 frames through all three modes, including mode changes, with 5.09 ms median, 8.65 ms p99 and 8.65 ms maximum. The build reports 128 samples of filter delay. All mode detector histories run continuously while inactive mode output filters speed up processing.

The host timing run and the circuit match have separate acceptance criteria. The measured fidelity is outside the release tolerances. The Windows VST3 release and the broader 1% sweep across the audio band remain pending.
