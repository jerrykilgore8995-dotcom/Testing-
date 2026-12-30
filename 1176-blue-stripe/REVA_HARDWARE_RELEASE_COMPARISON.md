# Hardware release benchmarking — 2026-12-30

DSP under test: 9406f8b935c6983154b77343b5b5d35528ce67cc (original Rev A timing and ratio network; calibrated Q-bias). Native circuit solver at 176.4 kHz (4×44.1 kHz), 600 Ω output termination. The physical circuit was not modified. These are output fundamental envelope results, not C22 time constants, VU indications, or the earlier instantaneous gain-cell proxy.

## Independently recorded hardware

- Blue Stripe: [Audio University, program-dependent release demonstration](https://audiouniversityonline.com/what-is-the-analog-sound/), image in Attack, Release, & Ratio section. Extracting the original red hardware trace yields approximately 19 dB input step, 1.76 s high interval, 12–13 dB recovery depth (estimated under the assumption that the low input is below threshold), 160–225 ms for 63% linear recovery of the excursion, 80–110 ms for 63% dB recovery. Pixel resolution and anti-alias thresholds make this approximate. Absolute levels, knob positions, tone frequency and exact revision were not supplied. Model ran a 1 kHz tone, nominal +8/−11 dBu source step, fastest attack/release, each ratio. Actual terminal dBu are listed in raw data. At 8:1 model recovery depth 12.409 dB, t63 amplitude 383.628 ms, t63 dB 273.878 ms. At 20:1: 12.4213 dB, 384.626 ms, 275.873 ms. At 12:1: 12.8177 dB, 234.966 ms, 183.084 ms, with different input trim and terminal level. At 4:1 the depth target did not converge. Because hardware controls and absolute levels are unknown, none of these is a validated exact operating point or accuracy percentage.
- Zachary Cox 2016, [real 1176LN Rev D five ratio modes](https://zacharycoxaudio.wordpress.com/2016/02/04/compression-study-5-urei-1176ln-revd-gr-curve-part-1/). 1 kHz, attack/release 7, ~140 ms bursts. Reports 10 dB compression at 4:1; absolute dBu not provided. From graph pixel widths, estimated actual post-burst recovery (rather than indicated gain reduction) and t63 amplitude excursion: 4:1 17.4 dB / 97 ms; 8:1 19.8 dB / 166 ms; 12:1 20.2 dB / 198 ms; 20:1 24.3 dB / 209 ms; all 22.7 dB / 66 ms. These are rough estimates from low-amplitude portions spanning only a few pixels. Source reports broadly end-of-recovery timings of 140/260/330 ms (4/8/12), and 72 ms (All); 20:1 reported qualitatively. Model depth matching at nominal +8 dBu, corresponding graph-derived 26–30 dB input steps and 140 ms burst: depth targets not fully reached; actual values supplied below. It is not defensible to calculate match percentages from these unequal dB depths.
- Cox [two actual Rev D units](https://zacharycoxaudio.wordpress.com/2016/03/19/compression-study-6-original-1176-differences/): A7/R7, 4:1, 1 kHz; near-full recovery of short burst ~150 vs >300 ms, sustained burst ~950 vs >1500 ms.
- Austin Moore (2017), [PhD dissertation](https://eprints.hud.ac.uk/id/eprint/34118/1/FINAL%20THESIS%20-%20MOORE.pdf), Figure 6-2 and 6-3, pp. 157–161: original Rev D and modern UA reissue, 1 kHz, 8 dB input step, 10 ms and 2 s bursts, 10 dB meter indication. For 4:1 A3/R7 original steady output returned by ~1 s after sustained burst; reissue slower. Original also faster than reissue at 20:1 A7/R7. Author explicitly notes different actual attenuation despite matching meter. Our 4:1 A3/R7 model gave 376.6 ms to 99% amplitude after 2 s (actual high GR 10.24 dB, observed recovery range 4.89 dB; nominal source −4/−12 dBu, not known hardware absolutes). This is program-dependence evidence, not an exact match. 20:1 low-level recovery excursion was ~0 dB for those settings, so the model 20:1 results are not meaningful for timing calibration at that level.
- Florian Parzer (2006), [SAE research project, Figures 4.8 and 4.9, Table 4.5](https://www.floxbox.net/data/bachelorarbeit_florianparzer.pdf) real Rev G serial 7368 and 7386. Starting point ~7 VU indicated GR, actual RMS levels matched between hardware units; measured 8:1 A1/R1 2.43 and 1.59 s to 63% original signal. Figure 4.8 shows ~1 s loud burst, ~12 dB step, rough actual recovery depth ~9.5 dB. Tone tests used 3 and 10 kHz; absolute levels unavailable. Model A1/R1 8:1 recovery depth ~8.8 dB; 63% final amplitude 0.88–0.95 s; 63% excursion 1.44–1.53 s. 8:1 A3/R3 hardware 2.05 and 1.25 s; model 0.698 s to 63% final or 1.134 s to 63% excursion, 8.81 dB actual recovery. Hardware All Buttons In A1/R1 156/131 ms, A5/R5 48/36 ms. Later source unit variation is not an early Rev A calibration target. Note the 8–12 ms values in Parzer Table 4.1 relate to legacy UAD software, not hardware, and are not used as hardware measurements.

## Factory LN protocol check (not an independent hardware measurement)

[UREI/UA 1176LN manual, test 14](https://www.sowter.co.uk/schematics/1176manual.pdf#page=36). 2 kHz, ratio 20:1, A7, -10 dBu input, +10 dBu bypass reference output, 10 dB limiting, then -30 dBu input; 63% of final output amplitude. Actual terminal calibration of high/low levels (not inferred from open-circuit source). 2 s preconditioning high interval, 8 s recovery window; reference +9.993 dBu. Release 7 = 296.576 ms, actual 9.960 dB limiting; Release 1 = 1840.57 ms, actual 10.279 dB limiting. The LN minimum 50 ms fast passes as a lower bound, but slow exceeds the 1.1 s maximum by 67.3%. This is not an early Rev A factory acceptance test. Different release behavior is expected across revisions: [UA manual](https://help.uaudio.com/hc/en-us/articles/4419447352980-UA-1176-Classic-Limiter-Collection-Manual). Do not simply retune Rev A to later LN specification.

## Reproduction
```bash
g++ -O3 -DNDEBUG -std=c++17 1176-blue-stripe/realtime/reva_hardware_release_depth.cpp -o reva_depth
g++ -O3 -DNDEBUG -std=c++17 1176-blue-stripe/realtime/reva_hardware_release_depth_slow.cpp -o reva_depth_slow
g++ -O3 -DNDEBUG -std=c++17 1176-blue-stripe/realtime/reva_factory_release_exact.cpp -o reva_factory
# Depth fixture args: Hz, high source dBu, low source dBu, recovery depth target (pilot), ratio (0=all), attack, release, burst seconds.
./reva_depth 1000 8 -11 13 8 7 7 1.76
./reva_depth 1000 8 -11 13 20 7 7 1.76
./reva_depth 1000 8 -11 13 12 7 7 1.76
./reva_depth 1000 8 -19 17.4 4 7 7 .14
./reva_depth 1000 8 -19 19.8 8 7 7 .14
./reva_depth 1000 8 -18 20.2 12 7 7 .14
./reva_depth 1000 8 -22 24.3 20 7 7 .14
./reva_depth 1000 8 -21 22.7 0 7 7 .14
./reva_depth_slow 3000 8 -4 9.5 8 1 1 1
./reva_depth_slow 10000 8 -4 9.5 8 1 1 1
./reva_depth_slow 3000 2 -10 9.5 8 1 1 1
./reva_depth_slow 3000 8 -4 9.5 8 3 3 1
./reva_factory 0
./reva_factory 1
```

## Raw measurement data
The target is a pilot-calibration aim; final measured recovery depth is authoritative. All successful rows have zero hard solver failures. An earlier high-level run using uncompressed-output setpoint calibration failed at multiple very hot levels, so its invalid outputs are excluded. Nominal source levels differ slightly from the measured terminal levels due to impedance loading. The preliminary comparison rows used absolute gain drop with the compression circuit switched off, not the subsequent observed post-burst recovery depth; early instantaneous first-crossing estimates may be distorted by switching transients. Exact factory and depth fixtures use sustained crossings. No external music was used.
```csv
### factory
release,terminal_high_dbu,terminal_low_dbu,source_high_dbu,source_low_dbu,actualGR,offreference_dbu,initial_amp,final_amp,63final_ms,63excursion_ms,63db_ms,failures
0,-9.99826,-30.0004,-10.7803,-30.8069,9.96007,9.99295,0.136799,0.576815,296.576,375.397,261.655,0
release,terminal_high_dbu,terminal_low_dbu,source_high_dbu,source_low_dbu,actualGR,offreference_dbu,initial_amp,final_amp,63final_ms,63excursion_ms,63db_ms,failures
1,-9.99847,-30.0008,-10.7803,-30.8069,10.2793,9.99295,0.10769,0.56948,1840.57,2141.88,1493.85,0
### actualdepth
freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,solverfailures
1000,8,-18,20.2,12,7,7,0.14,0.75175,0.025,9.45741,-16.537,17.6757,0.0534957,0.409359,366.667,257.914,498.367,0
freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,solverfailures
1000,8,-19,17.4,4,7,7,0.14,0.75175,0.025,9.45749,-17.5389,13.2446,0.0549393,0.252415,237.959,178.095,399.592,0
freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,solverfailures
1000,8,-19,19.8,8,7,7,0.14,0.75175,0.025,9.45745,-17.537,17.1032,0.0511022,0.366101,353.696,249.932,495.374,0
freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,solverfailures
1000,8,-21,22.7,0,7,7,0.14,0.875375,0.025,9.29397,-19.7021,14.3711,0.0345207,0.180565,78.322,29.4331,215.011,0
freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,solverfailures
1000,8,-22,24.3,20,7,7,0.14,0.75175,0.025,9.45738,-20.5323,22.0126,0.0339953,0.428599,556.236,353.696,880.499,0
### blue
freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,solverfailures
1000,8,-11,12.4,12,7,7,1.76,0.499671,0.025,8.23556,-10.7638,11.7736,0.0686512,0.266273,371.655,267.891,746.803,0
freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,solverfailures
1000,8,-11,12.4,20,7,7,1.76,0.510295,0.025,8.26353,-10.7358,11.7796,0.0750633,0.291346,373.651,268.889,748.798,0
freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,solverfailures
1000,8,-11,12.4,4,7,7,1.76,0.5045,0.025,8.2478,-10.7516,10.8745,0.0574596,0.200951,267.891,204.036,491.383,0
freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,solverfailures
1000,8,-11,12.4,8,7,7,1.76,0.493876,0.025,8.22181,-10.7776,11.7862,0.065132,0.252991,372.653,267.891,749.796,0
### bluerefine
freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,solverfailures
1000,8,-11,13,12,7,7,1.76,0.75175,0.025,9.45739,-9.54028,12.8177,0.10021,0.438328,234.966,183.084,351.701,0
freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,solverfailures
1000,8,-11,13,20,7,7,1.76,0.519953,0.025,8.29222,-10.707,12.4213,0.0758207,0.31685,384.626,275.873,762.766,0
freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,solverfailures
1000,8,-11,13,8,7,7,1.76,0.5045,0.025,8.24781,-10.7515,12.4093,0.0666056,0.277957,383.628,273.878,761.769,0
freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,solverfailures
1000,8,-11,13.9,4,7,7,1.76,0.5045,0.025,8.2478,-10.7516,10.8745,0.0574596,0.200951,267.891,204.036,491.383,0
### sae
freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,t63final_ms,solverfailures
10000,8,-4,9.5,8,1,1,1,0.408884,0.025,8.11367,-3.88596,8.81933,0.0879367,0.242737,1438.93,1101.48,3036.48,881.48,0
freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,t63final_ms,solverfailures
3000,2,-10,9.5,8,1,1,1,0.482286,0.025,2.19771,-9.80196,8.82452,0.0903283,0.249488,1530.02,1161.1,3269.58,947.044,0
freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,t63final_ms,solverfailures
3000,8,-4,9.5,8,1,1,1,0.408884,0.025,8.11312,-3.8865,8.80051,0.090293,0.248702,1503.26,1159.43,3269.25,944.702,0
freq,source_high_dbu,source_low_dbu,target_recovery_db,ratio,attack,release,burst_s,inputrot,outputrot,terminal_high_dbu,terminal_low_dbu,final_depth_db,initial_amp,final_amp,t63amp_ms,t63db_ms,t95amp_ms,t63final_ms,solverfailures
3000,8,-4,9.5,8,3,3,1,0.40985,0.025,8.11364,-3.88598,8.80562,0.0914042,0.251911,1134.01,859.079,2386.59,698.2,0
### compare
freq,high,low,targetGR,ratio,att,rel,duration,inputrot,outputrot,reference_out_dbu,actualGR,release_depth_db,initial_peak,final_peak,release63_amplitude_ms,release63_db_ms,release_to_63pct_final_ms,release90_amp_ms,release95_amp_ms,release99_amp_ms,solverfailures
1000,-4,-12,10,20,7,7,0.01,0.998513,0.0541162,10.0511,9.33901,-0.302065,1.10447,1.06672,nan,nan,1.4966,5.48753,5.48753,5.48753,0
freq,high,low,targetGR,ratio,att,rel,duration,inputrot,outputrot,reference_out_dbu,actualGR,release_depth_db,initial_peak,final_peak,release63_amplitude_ms,release63_db_ms,release_to_63pct_final_ms,release90_amp_ms,release95_amp_ms,release99_amp_ms,solverfailures
1000,-4,-12,10,20,7,7,2,0.998513,0.0541162,10.0511,9.7919,0.144052,1.04836,1.06589,220.998,220,5.48753,361.678,373.651,382.63,0
freq,high,low,targetGR,ratio,att,rel,duration,inputrot,outputrot,reference_out_dbu,actualGR,release_depth_db,initial_peak,final_peak,release63_amplitude_ms,release63_db_ms,release_to_63pct_final_ms,release90_amp_ms,release95_amp_ms,release99_amp_ms,solverfailures
1000,-4,-12,10,4,3,7,0.01,0.564812,0.0862783,10.0028,9.49805,3.79896,0.509117,0.788434,2.49433,2.49433,0.498866,4.4898,4.4898,4.4898,0
freq,high,low,targetGR,ratio,att,rel,duration,inputrot,outputrot,reference_out_dbu,actualGR,release_depth_db,initial_peak,final_peak,release63_amplitude_ms,release63_db_ms,release_to_63pct_final_ms,release90_amp_ms,release95_amp_ms,release99_amp_ms,solverfailures
1000,-4,-12,10,4,3,7,2,0.557015,0.0911514,9.97993,10.2361,4.88686,0.464028,0.814493,68.3447,48.39,2.49433,197.052,259.909,376.644,0
freq,high,low,targetGR,ratio,att,rel,duration,inputrot,outputrot,reference_out_dbu,actualGR,release_depth_db,initial_peak,final_peak,release63_amplitude_ms,release63_db_ms,release_to_63pct_final_ms,release90_amp_ms,release95_amp_ms,release99_amp_ms,solverfailures
1000,-4,-23,12.4,12,7,7,1.76,0.998513,0.0541162,10.0512,9.77982,5.76687,0.450435,0.874934,379.637,360.68,281.859,450.476,490.385,588.163,0
freq,high,low,targetGR,ratio,att,rel,duration,inputrot,outputrot,reference_out_dbu,actualGR,release_depth_db,initial_peak,final_peak,release63_amplitude_ms,release63_db_ms,release_to_63pct_final_ms,release90_amp_ms,release95_amp_ms,release99_amp_ms,solverfailures
1000,-4,-23,12.4,20,7,7,1.76,0.998513,0.0541162,10.0511,9.78888,6.98395,0.449803,1.00512,428.526,397.596,332.744,524.308,545.261,621.088,0
freq,high,low,targetGR,ratio,att,rel,duration,inputrot,outputrot,reference_out_dbu,actualGR,release_depth_db,initial_peak,final_peak,release63_amplitude_ms,release63_db_ms,release_to_63pct_final_ms,release90_amp_ms,release95_amp_ms,release99_amp_ms,solverfailures
1000,-4,-23,12.4,4,7,7,1.76,0.998513,0.0541162,10.0511,10.0318,1.94741,0.437438,0.547378,318.776,311.791,147.166,418.549,463.447,570.204,0
freq,high,low,targetGR,ratio,att,rel,duration,inputrot,outputrot,reference_out_dbu,actualGR,release_depth_db,initial_peak,final_peak,release63_amplitude_ms,release63_db_ms,release_to_63pct_final_ms,release90_amp_ms,release95_amp_ms,release99_amp_ms,solverfailures
1000,-4,-23,12.4,8,7,7,1.76,0.998513,0.0541162,10.0511,9.70227,4.81207,0.454436,0.790816,347.71,334.739,245.941,422.54,468.435,577.188,0
freq,high,low,targetGR,ratio,att,rel,duration,inputrot,outputrot,reference_out_dbu,actualGR,release_depth_db,initial_peak,final_peak,release63_amplitude_ms,release63_db_ms,release_to_63pct_final_ms,release90_amp_ms,release95_amp_ms,release99_amp_ms,solverfailures
1000,-4,-24,10,0,7,7,0.14,0.501462,0.132085,9.98643,11.1498,7.09223,0.0959515,0.217102,0.498866,0.498866,0.498866,0.498866,0.498866,0.498866,0
freq,high,low,targetGR,ratio,att,rel,duration,inputrot,outputrot,reference_out_dbu,actualGR,release_depth_db,initial_peak,final_peak,release63_amplitude_ms,release63_db_ms,release_to_63pct_final_ms,release90_amp_ms,release95_amp_ms,release99_amp_ms,solverfailures
1000,-4,-24,10,12,7,7,0.14,0.650577,0.0599639,10.0561,9.89059,9.32988,0.169651,0.496651,293.832,220.998,189.07,496.372,568.209,642.041,0
freq,high,low,targetGR,ratio,att,rel,duration,inputrot,outputrot,reference_out_dbu,actualGR,release_depth_db,initial_peak,final_peak,release63_amplitude_ms,release63_db_ms,release_to_63pct_final_ms,release90_amp_ms,release95_amp_ms,release99_amp_ms,solverfailures
1000,-4,-24,10,20,7,7,0.14,0.998513,0.0541162,10.0511,9.54259,7.59851,0.416912,0.999929,407.574,370.658,313.787,517.324,541.27,593.152,0
freq,high,low,targetGR,ratio,att,rel,duration,inputrot,outputrot,reference_out_dbu,actualGR,release_depth_db,initial_peak,final_peak,release63_amplitude_ms,release63_db_ms,release_to_63pct_final_ms,release90_amp_ms,release95_amp_ms,release99_amp_ms,solverfailures
1000,-4,-24,10,4,7,7,0.14,0.559938,0.0892021,9.98184,9.90798,9.34282,0.126561,0.371058,214.014,145.17,113.243,421.542,488.39,567.211,0
freq,high,low,targetGR,ratio,att,rel,duration,inputrot,outputrot,reference_out_dbu,actualGR,release_depth_db,initial_peak,final_peak,release63_amplitude_ms,release63_db_ms,release_to_63pct_final_ms,release90_amp_ms,release95_amp_ms,release99_amp_ms,solverfailures
1000,-4,-24,10,8,7,7,0.14,0.626212,0.0648369,10.0574,9.80273,9.24856,0.157166,0.455812,268.889,198.05,164.127,471.429,544.263,618.095,0
freq,high,low,targetGR,ratio,att,rel,duration,inputrot,outputrot,reference_out_dbu,actualGR,release_depth_db,initial_peak,final_peak,release63_amplitude_ms,release63_db_ms,release_to_63pct_final_ms,release90_amp_ms,release95_amp_ms,release99_amp_ms,solverfailures
2000,-10,-30,10,20,7,1,2,0.998513,0.0560654,10.0322,10.3288,9.53577,0.206814,0.619968,2480.61,2075.03,1937.85,3805.1,4375.8,5595.03,0
freq,high,low,targetGR,ratio,att,rel,duration,inputrot,outputrot,reference_out_dbu,actualGR,release_depth_db,initial_peak,final_peak,release63_amplitude_ms,release63_db_ms,release_to_63pct_final_ms,release90_amp_ms,release95_amp_ms,release99_amp_ms,solverfailures
2000,-10,-30,10,20,7,7,2,0.998513,0.0560654,10.0322,9.99794,9.33784,0.214845,0.629532,430.272,352.449,316.032,690.181,808.912,983.016,0

```

## Conclusion
The actual output envelope confirms program dependence and much faster recovery in the all-buttons mode; several normal-ratio tests remain slower on the initial recovery curve than the available vintage hardware traces. Slow LN factory compliance is not met with this Rev A circuit under the documented test. No numerical 95%-accurate hardware-match claim is supported: a fully documented original Rev A / AB dataset with calibrated absolute input and output levels, measured GR, ratios, both knob positions and burst lengths is still needed. Do not tune component values solely from the nonmatching LN measurements.
