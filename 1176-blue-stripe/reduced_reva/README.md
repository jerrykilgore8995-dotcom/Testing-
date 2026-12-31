# Original serial 125–216 Rev A: parallel reference collection

The measurement source is the original 158-unknown nominal-rail, ESR component
nodal circuit, snapshotted here. The new benchmark adds one series zero-volt
source for C1 reference measurements. Mode 0 = physical C1 connected; mode 1 =
C1 effectively open (1 fF, 1 PΩ); mode 2 = experimental controlled source
in series with C1, injecting CV−QBIAS so drain-to-gate AC feedback is retained
without forcing C1 to charge by the entire DC control excursion. Mode 2 is
not the unmodified schematic, nor a validated real-time implementation.

20 shards = 5 ratios (4/8/12/20/all) × 4 nonoverlapping contiguous ranges
of terminal level from −20.0 to +20.0 dBu. Each exhaustive shard has
1,020,100 or 1,030,301 distinct C1-open timing conditions, at 1% knob
increment. Total exactly 20,453,005. Default CI uses 75 measured grid anchors
and eight withheld conditions per shard, both C1-open and compensated (3,320
direct timing tests total, not counting the factory test). The separate
prediction arrays contain the full grid with NaNs where the anchors cannot
support interpolation; these are NOT additional SPICE measurements or proof
of a 5% hardware match. The coverage JSON reports holdout errors individually.
Full direct measurement is available with --exhaustive --start-offset N
--max-cases K, with incremental JSONL checkpoint/resume. Do not launch
20 million long nonlinear simulations on hosted CI by default.

The baseline is same source, same knob positions and GR off; reported GR is
relative to that baseline. Record high and low terminal dBu, output dBu,
gate/CV/detector/attack/release wiper voltages, absolute/recovery/dB release
criteria and high-resolution attack burst. No meaningful GR step is flagged.
Factory 20:1 endpoints are a separate test at −10 dBu physical input, 10 dB
matched compression, −30 dBu final signal, 2 kHz release and 20 kHz factory
attack scope at the same source peak; the first-crest-to-minimum measurement
and half-cycle GR measurement are explicitly separate. Do not report an
attack time at a capture-boundary minimum as a verified endpoint.

C1-connected and compensated nonlinear audio sweeps include 20 Hz through
20 kHz, GR bypass and active, stage amplitude and phase, available harmonics
up to K20 and two-tone IMD. At 20 Hz release is fully CCW (slow). Physical
ngspice reference separately adds advanced component dielectric models,
transformer loss, explicit supply and semiconductor noise estimates; it
reports source/output impedance using 600/1200Ω loads, Q-bias calibration,
noise PSD and rails. This advanced source and the nominal-rail nodal source
are not interchangeable; parity must be established before treating their
results as the same model. Phase and harmonics are logged relative to actual
input, and high harmonics outside sample bandwidth are omitted.

The requested factory audible timing differs from a capacitor or gate time
constant. No VST3 is built or released by this workflow. Subsequent bounded
real-time model must be tested against original mode 0 audio, mode 1 timing,
factory matched-depth tests, and the 11.6ms / 512-sample / 44.1kHz CPU gate.
Physical device data and actual hardware measurements are distinct from
simulations and may not exist at every requested combination.
