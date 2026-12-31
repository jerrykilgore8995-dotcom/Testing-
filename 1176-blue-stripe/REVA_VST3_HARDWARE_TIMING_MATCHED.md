# Archived Windows VST3 hardware timing comparison — 2026-12-30

No DSP parameter, component, trim, schematic or audio-processing source was changed by this comparison. The tested artifact is **1176-Blue-Stripe-experimental-Windows-x64**, successful build run [52858755117](https://github.com/jerrykilgore8995-dotcom/Testing-/actions/runs/52858755117), calibrated commit 9406f8b935c6983154b77343b5b5d35528ce67cc, artifact id 18285931160. The Windows runner loaded the 5,845,504-byte module inside the VST3 bundle through Pedalboard 0.9.26. Initial attempt at loading the outer bundle failed; the retry used the actual module path. The 11-case host run [52873478460](https://github.com/jerrykilgore8995-dotcom/Testing-/actions/runs/52873478460) and 12-case level sweep [52873716950](https://github.com/jerrykilgore8995-dotcom/Testing-/actions/runs/52873716950) both succeeded. Raw CSVs and output fundamental envelopes are workflow artifacts. The local independent native solver + identical oversampling/float path matches host release timings, confirming the measurements are from the actual binary, not only a meter proxy.

## Conditions and metric definitions
44.1 kHz, mono, 512-sample Windows offline host buffers, 2x default and 4x check. Reported 80/120 sample latency compensated by host. Plugin nominal calibration -18 dBFS = +4 dBu. Source dBu in CSV reflects that nominal calibration, not measured hardware terminal dBu. The original hardware sources do not publish absolute calibrated input or output voltages, actual input/output knob positions, or raw sample files, so exact operating-point equality cannot be established. We used the published ratios/A/R settings, reconstructed relative tone step and burst duration, and searched actual preburst-to-initial-recovery signal depth using input trim, not the uncalibrated GR meter. Output fraction fixed to .025, an assumed model test setting. This is a controlled approximation, not an exact voltage-matched hardware experiment.

1ms coherent least-squares fundamental envelopes, three consecutive crossing bins. Initial low amplitude estimated 1–4 ms post-step. Final amplitude is last 100ms of 8s (normal ratios) or 1s (All) tail. Preburst amplitude is last 100ms before high burst. Report separate 63.212% linear final amplitude, 63.212% linear preburst amplitude, and 63.212% excursion from initial to final/preburst; these are different definitions. Attack63 is peak-to-settled output-envelope excursion, **not a microsecond detector/RC attack time**. Hardware traces include slow onset/settling and converter effects.

## Parzer 2006: two physical Rev G 1176LNs
[Thesis](https://www.floxbox.net/data/bachelorarbeit_florianparzer.pdf), printed pp. 23, 25, 30–31, 43, 45; Fig 4.8, 4.9 and table 4.5. 3/10 kHz test tones; nominal 7 VU GR with RMS-matched output levels. Fig 4.8 reconstructed approximately 1s burst, 12dB source step and 9.5dB preburst recovery depth; Fig 4.9 approximately 185ms burst, 13dB step and 8.8dB preburst recovery depth. The A3/R3 and A5/R5 waveform depths and durations themselves were not independently published; reused Fig 4.8 and 4.9 conditions respectively (estimate, not a verified exact match). Measured hardware table values are reported individually. Text describes 63% restoration of original signal; preburst-amplitude metric is used first, with alternative excursion timing for clarity.

| Ratio | A/R | Hardware 7368 ms | Hardware 7386 ms | VST3 preburst 63% amplitude ms | VST3 63% excursion to preburst ms | Actual depth preburst dB | Output-envelope attack63 ms |
|---|---|---:|---:|---:|---:|---:|---:|
| 8:1 | 1/1 | 2430 | 1590 | 1177.5 | 1819.5 | 9.524 | 76.5 |
| 8:1 | 3/3 | 2050 | 1250 | 869.5 | 1343.5 | 9.507 | 79.5 |
| All | 1/1 | 156 | 131 | 144.5 | 209.5 | 8.839 | 10.5 |
| All | 5/5 | 48 | 36 | 6.5 | 12.5 | 8.814 | 1.5 |

At 8:1 A1/R1, +2 dBu nominal instead of +8 dBu after matching depth gives 1181.5ms preburst 63% amplitude and 1820.5ms excursion; 10 kHz at +8 gives 1149.5ms and 1757.5ms. At 4x, A1/R1 8:1 gives 1177.5ms and 1818.5ms; All A1/R1 gives 144.5ms and 210.5ms. Thus the measured differences do not arise from the oversampling setting. 8:1 is faster than the quoted hardware using the absolute preburst amplitude criterion (-26% to -52% at 1/1 and -30% to -58% at 3/3); its excursion timings are within or close to the two-unit range but are a different definition. All 1/1 falls between measured hardware units by the amplitude criterion. All 5/5 has considerably faster early recovery, but 95% excursion still takes 128.5ms.

## Cox 2016: physical Rev D 1176LN, all ratios
[Study 5](https://zacharycoxaudio.wordpress.com/2016/02/04/compression-study-5-urei-1176ln-revd-gr-curve-part-1/). A7/R7, 1 kHz, ~140 ms high burst. Graph-derived relative source steps 27/27/26/30/29 dB and graph-derived recovery depths/t63 are approximate. The author's quoted 10dB compression differs from the relative recovery depth inferred from the waveform; these are not the same metric. Tested nominal +8/+14/+20 dBu source high at each ratio and recalibrated input control. Model achieved depths fall short of graph target in all five modes, so no valid exactly depth-matched error percent is claimed. T63 below refers to 63% **linear excursion** to the preburst amplitude.

| Ratio | Hardware graph depth dB (approx) | Model achieved preburst depth dB (range over three input levels) | Hardware t63 approx ms | Model t63 excursion ms | Model t95 excursion ms |
|---|---:|---:|---:|---:|---:|
| 4 | 17.4 | 15.1–15.1 | 97 | 366.5–373.5 | 590.5–602.5 |
| 8 | 19.8 | 18.6–18.6 | 166 | 467.5–470.5 | 728.5–736.5 |
| 12 | 20.2 | 19.0–19.0 | 198 | 484.5–487.5 | 769.5–779.5 |
| 20 | 24.3 | 23.0–23.1 | 209 | 587.5–589.5 | 906.5–907.5 |
| All | 22.7 | 15.5–15.6 | 66 | 84.5–89.5 | 237.5–246.5 |

Fast normal-ratio release is significantly slower even under the nearest tested recovery depths, whereas the All mode is closer in its initial recovery but misses compression depth by ~7dB. The hardware's absolute input/output voltage was not reported. No accurate "95% match" claim is defensible and the Rev A circuit should not be silently tuned to match later LN revisions. Moore's 2017 program-dependence study gives qualitative and nominal meter conditions without calibrated absolute operating level and actual GR; Eichas' 2019 effective attack parameter surface is not the directly measured T63 definition. Neither is used as a microsecond timing calibration target.

## All 23 actual VST3 timing measurements
Ratio 0 means all buttons. 'preburst' and 'final' columns are different recovery references.
```csv
os,ratio,attack,release,frequency,nominal_high_dbu,nominal_low_dbu,burst_s,target_graph_depth_db,input_fraction,final_recovery_depth_db,preburst_recovery_depth_db,attack63_envelope_ms,release63_excursion_ms,release63_final_ms,release95_excursion_ms,release63_preburst_ms,release63_preburst_excursion_ms
2,0,1,1,3000.0,8.0,-5.0,0.185,8.8,0.6875,8.795003334157862,8.839284722292657,10.5,208.5,142.5,372.5,144.5,209.5
2,0,5,5,3000.0,8.0,-5.0,0.185,8.8,0.43125,8.75501910058825,8.813703006675649,1.5,11.5,6.5,128.5,6.5,12.5
2,0,7,7,1000.0,8.0,-21.0,0.14,22.7,0.8265625,15.567315826873179,15.606810112292717,13.5,83.5,38.5,237.5,38.5,84.5
2,12,7,7,1000.0,8.0,-18.0,0.14,20.2,0.6453125000000001,18.774575706697423,19.037089936849448,41.5,471.5,439.5,778.5,454.5,487.5
2,20,7,7,1000.0,8.0,-22.0,0.14,24.3,0.759375,22.59899145062377,23.029042072888195,45.5,563.5,542.5,906.5,567.5,589.5
2,4,7,7,1000.0,8.0,-19.0,0.14,17.4,0.5750000000000001,14.576641503127426,15.051750194223828,43.5,347.5,301.5,602.5,325.5,373.5
2,8,1,1,3000.0,8.0,-4.0,1.0,9.5,0.41093750000000007,8.873307991254533,9.523922368633546,76.5,1555.5,978.5,3423.5,1177.5,1819.5
2,8,3,3,3000.0,8.0,-4.0,1.0,9.5,0.41250000000000003,8.895064581830788,9.50703871285741,79.5,1160.5,728.5,2522.5,869.5,1343.5
2,8,7,7,1000.0,8.0,-19.0,0.14,19.8,0.6453125000000001,18.267089951159754,18.557489340218577,42.5,453.5,420.5,735.5,436.5,470.5
4,0,1,1,3000.0,8.0,-5.0,0.185,8.8,0.6875,8.796291147066812,8.840979616344352,10.5,208.5,142.5,372.5,144.5,210.5
4,8,1,1,3000.0,8.0,-4.0,1.0,9.5,0.41093750000000007,8.873459759617967,9.52410966688143,75.5,1555.5,978.5,3419.5,1177.5,1818.5
2,0,7,7,1000.0,14.0,-15.0,0.14,22.7,0.6546875000000001,15.57135050184118,15.61235465990282,17.5,85.5,38.5,240.5,39.5,85.5
2,0,7,7,1000.0,20.0,-9.0,0.14,22.7,0.546875,15.453876933041288,15.499525109198792,36.5,88.5,75.5,246.5,76.5,89.5
2,12,7,7,1000.0,14.0,-12.0,0.14,20.2,0.55625,18.772422268262282,19.037094187960733,41.5,471.5,439.5,779.5,454.5,487.5
2,12,7,7,1000.0,20.0,-6.0,0.14,20.2,0.48125,18.798078583946,19.040526854017777,41.5,470.5,438.5,769.5,451.5,484.5
2,20,7,7,1000.0,14.0,-16.0,0.14,24.3,0.63125,22.61246047833024,23.03817843763907,45.5,563.5,542.5,906.5,567.5,589.5
2,20,7,7,1000.0,20.0,-10.0,0.14,24.3,0.546875,22.68080794887183,23.06216672907999,47.5,564.5,543.5,907.5,565.5,587.5
2,4,7,7,1000.0,14.0,-13.0,0.14,17.4,0.5,14.593644218282261,15.053111656836599,43.5,345.5,299.5,594.5,321.5,368.5
2,4,7,7,1000.0,20.0,-7.0,0.14,17.4,0.42812500000000003,14.600873647818426,15.05226238199162,43.5,343.5,297.5,590.5,320.5,366.5
2,8,1,1,10000.0,8.0,-4.0,1.0,9.5,0.415625,8.93441673771738,9.496150793071102,2.5,1542.5,980.5,3190.5,1149.5,1757.5
2,8,1,1,3000.0,2.0,-10.0,1.0,9.5,0.484375,8.896825693320125,9.546753151873911,76.5,1557.5,982.5,3424.5,1181.5,1820.5
2,8,7,7,1000.0,14.0,-13.0,0.14,19.8,0.55625,18.26663485984887,18.55808917872372,42.5,453.5,420.5,736.5,436.5,470.5
2,8,7,7,1000.0,20.0,-7.0,0.14,19.8,0.48125,18.2756583621231,18.555684274754462,42.5,451.5,418.5,728.5,433.5,467.5
```

## Actual 3 kHz half-cycle attack probe
Both [Windows attack jobs](https://github.com/jerrykilgore8995-dotcom/Testing-/actions/runs/52873918994) succeeded. Each used the archived VST3, 185ms burst, nominal +8/-5 dBu, all-buttons engaged, knob positions 5/5 and 7/7, 2x/4x. Parzer Fig 4.21 and p.43 describe an early passing half-wave at the fastest setting and subsequent attenuation; at 3kHz one half-wave lasts 166.7us. No numerical calibrated hardware microsecond trace or absolute input voltage is published. The VST3 probe measures sampled half-wave peaks vs GR-off, normalized by low-state gain. In A5/R5 measured postburst depth is near 8.8dB and first/second half-wave relative peak attenuation is ~7.2/7.8dB in 2x and 4x. A7/R7 did not reach the target (3.29dB near the best of nine tested input trims); early relative peak values were negative, likely biased by the nonlinear GR-off reference and changed all-buttons operating state. These are not validated instantaneous GR measurements or an exact matched A7 hardware attack comparison. In Fig 4.9, slow all-buttons hardware peak-to-settled attack is graphically of order tens of ms; VST3 A1/R1 envelope t63 of 10.5ms is a rough comparison only. Microsecond attack time remains unverified against actual hardware. Raw waveforms/half-cycle data are workflow artifacts. Log rows: oversampling, A, R, input trim, measured recovery depth, first twelve relative half-wave peak attenuations (dB).
```text
2 5 5 0.45 8.781094 7.192,7.828,9.846,8.242,10.021,8.485,10.158,8.573,10.278,8.377,10.143,8.367
2 7 7 0.7 3.2879446 -7.294,-5.897,-4.753,-5.710,-4.683,-5.385,-5.196,-4.728,-4.624,-6.131,-4.853,-5.596
4 5 5 0.45 8.781327 7.265,7.814,9.835,8.257,10.016,8.448,10.163,8.579,10.285,8.366,10.142,8.355
4 7 7 0.7 3.287709 -7.240,-5.769,-4.632,-5.770,-4.706,-5.406,-5.232,-4.935,-4.527,-5.748,-4.623,-5.310
```

## Conclusion
The archived VST3 binary was exercised in 23 release scenarios plus four 3kHz half-cycle attack configurations. Comparisons are timing-only; no model parameters changed. The hardware studies do not disclose every operating level or actual GR target. Do not assign an overall accuracy percentage or treat unmatched depth cases as exact hardware matches. Compare to equivalent original-revision data before changing the physical Rev A/AB values to emulate later revisions.
