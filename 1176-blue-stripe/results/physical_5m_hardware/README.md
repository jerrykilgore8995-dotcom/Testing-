# Restored 5 MΩ physical Rev A — hardware comparison

Circuit under test: 01a6a32c2aa3173cb80e66c8519c508b400c7ae9. Original full C1, selected physical C22 (198 nF realized, nominal 220 nF), all other physical component values restored from baseline 96bcd3537cb014e1f2fbd160ac3b46b1dfda4eb9; R56 track alone changed to nominal 5 MΩ. No circuit tuning performed in this comparison.

## Release and historical reference
- Native 44.1kHz/2x release bench reproduced 70.75 ms and 1155.25 ms at the 63% final low-state output amplitude crossing, 20:1, 2 kHz, 1 second loud state, 20 dB drop. Local actual high terminal level approximately -10.14 dBu. Slow electrical GR 10.062 dB. Fast off-reference initialization failed locally; the prior isolated 5 MΩ Windows CI measured 10.047 dB GR with identical timing. User explicitly accepts both. See https://github.com/jerrykilgore8995-dotcom/Testing-/actions/runs/53237789917.
- July 1967 UA launch newsletter, page 1, specifies 50–2000 ms; no measurement definition provided: https://studioelectronics.biz/wp-content/themes/studioelectronic/newsletters/67july.pdf#page=1 .
- Later LN manufacturer's catalog specifies 50–1100 ms at 63% recovery: https://www.steampoweredradio.com/pdf/urei/catalogs/UREI%20%201176LN%20Limiting%20Amplifier%20Catalog.pdf#page=2 . The two specifications are not interchangeable and neither is a measured full vintage-unit curve.

## Hardware manufacturer test-point comparisons
Hairball FET/RACK troubleshooting guide, same circuit family as the modeled v1.14: https://help.hairballaudio.com/hc/en-us/articles/360045942974-FET-RACK-Troubleshooting-Guide .
Schematic voltage chart: https://www.hairballaudio.com/uploads/pdf/fet_rack_a_v1.14_voltages.pdf . These are published typical hardware reference readings (not statistical measurements of vintage UREI serial numbers). The DC chart already informed the earlier model selection, so it is not wholly independent validation.

AC conditions: 1kHz, measured XLR RMS approx 0.7733 versus target 0.775 V, TP1 at input-transformer secondary BEFORE R5 approx 0.1000 V, TP17 0.2000 V where required. Direct 88.2kHz solver, noise disabled; RMS excludes DC. Output-pot electrical midpoint estimated (0.08) for sidechain test because mechanical taper unknown. Calibrated bias retained for primary comparison; most-negative Q-bias also separately tested for GR-off because the guide instructs setting it during troubleshooting. Original fixed 600-ohm termination run and separate 10 MΩ measurement-only load run (DMM load not specified; high impedance is reasonable approximation). No production changes.
- High-Z calibrated across 26 reference labels (excluding setpoints) 16 within 5%, median absolute relative error 2.28%. Loaded 600 Ω 13/26, median 5.27%; not comparable to an un-terminated DMM measurement.
- 33 DC labels, 26 within 5%, median 1.72% and mean 3.71%; shared nodes repeated across chart transistor labels are not independent and chart knob/ratio settings are unspecified. No claim of overall 95% hardware fidelity.
- At high impedance, XLR output 3.05716 versus 3.05 Vrms (+0.23%); Q5/Q6 base readings 0.17644/0.17543 versus 0.173 V (+1.99/+1.40%). At 600 Ω Q5/Q6 readings differ by ~100%, XLR output 2.699 V. The load explains those AC differences. Do not change production termination on this basis.
- Detector rectifier CR3 AC errors at 4/8/12/20 ratios are -0.327%, +0.240%, +0.964%, +0.764%. TP22 control amplifier input remains higher by 75.9/37.0/27.9/10.3%; threshold TP21 magnitude higher by 12.8/8.0/5.6/2.6%. Q3 base AC differs substantially even at matched TP1; preamp output agrees at calibrated bias to -1.34%. Under cutoff bias preamp reference differs more, showing why physical Q-bias condition matters.
- 7.04% modeled K2-K10 THD at 1kHz, 3.057 V output in high-Z calibrated fixture, no independent matched hardware THD measurement in this guide; flagged, not calibrated or claimed correct. At 600 Ω 7.05%. The guide is a voltage test, warns of ordinary tolerance, and is not a 5% accuracy specification. Do not confuse matching RMS with matching harmonics.

## Physical vintage Blue Stripe comparative transient
https://audiouniversityonline.com/what-is-the-analog-sound/ (release image showing vintage UREI; serial/revision and absolute gain levels unknown). From previously digitized approximate image: 19 dB step, 1.76 s loud state, approximately 12–13 dB recovery depth, 160–225 ms T63 linear excursion and 80–110 ms T63 dB excursion. This is not a calibrated hardware dataset. 28 solver conditions: four ratios, input-control positions .60/.70/.80/.90, and refinement .65/.66/.67/.68 for 4/8/12. 1 kHz assumed, +8/-11 dBu terminal approximately, A7/R7, 600 Ω, 0.6 s low precondition and 3 s recovery. Zero hard solver failures across all 28 conditions. At similar depth: 4:1 12.36 dB / 251.5 ms linear / 166.5 ms dB; 8:1 12.58 dB / 266.5 ms /176.5 ms; 12:1 12.55 dB / 266.5 ms /176.5 ms; 20:1 12.63 dB /271.5 ms /177.5 ms. Model recovers slower than approximate trace in these assumed conditions. Actual ratio, attack/release, drive and source frequency unknown, so not a defensible percentage error at matched conditions. The 28 rows are simulated settings, not 28 measured vintage units.

No public 1000-point original Rev A hardware dataset with known test setups was verified. Other revisions, clones and plugin outputs are not substituted as exact vintage Rev A references. These tests identify areas for further verification without changing accepted physical values.

## Reproduce
From `1176-blue-stripe`, compile benches in `realtime` with g++ -O3 -march=native -DNDEBUG -std=c++17 -DREVA_HAIRBALL_V114. Executables use the same committed native solver and netlist. For high impedance testing only, copy the source and headers to a temporary directory and change exactly `{Kind::R,{94,0},{600,0}}` to `{Kind::R,{94,0},{10000000,0}}`; do not commit the modified netlist.
- hardware_bench: arguments ratio, GR enabled (0/1), cutoff bias (0/1). Use 20 0 0 and 20 0 1, and each 4/8/12/20 1 0.
- dc_chart: no arguments.
- bluestripe_envelope: ratio, input electrical rotation, frequency (default 1000), nominal high source dBu (default 8), attack fraction (default 1), release fraction (default 0).

Raw CSVs below are direct outputs; signed percentage errors depend on magnitude and sign. Report includes no fabricated measurements.
