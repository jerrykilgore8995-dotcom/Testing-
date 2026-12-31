# Matched-GR hardware timing re-test — 2026-12-30

## Verified Windows VST3, no DSP changes

Tested the actual archived calibrated Rev A/AB VST3 module from build [52858755117](https://github.com/jerrykilgore8995-dotcom/Testing-/actions/runs/52858755117), artifact 18285931160, calibrated commit 9406f8b935c6983154b77343b5b5d35528ce67cc. Windows pedalboard 0.9.26 host; 44.1 kHz mono / 512 sample blocks; 2× and 4×, latency compensated. The actual plugin is unchanged. These workflows only render test signals and examine output. All complete primary tests succeeded in [52876695956](https://github.com/jerrykilgore8995-dotcom/Testing-/actions/runs/52876695956).

## Improved hardware graph reconstruction

Source: [Zachary Cox, physical Rev D 1176LN tests](https://zacharycoxaudio.wordpress.com/2016/02/04/compression-study-5-urei-1176ln-revd-gr-curve-part-1/). The author specifies equal controls and 1 kHz transient; only ratio varied. Hardware absolute dBu and input/output knob angles were not published. Re-extracted blue waveform occupancy from PNGs using fractional pixel blue chroma, instead of hard blue threshold counts, which overestimated the tiny initial waveform thickness. For the 8:1 graph a 1000×391 version was available; others were 490×191. Plot x extent 0.98–1.50s (520 ms), high interval 1.00–1.14 s. Waveform peak-to-peak proportional to vertical occupancy. Preburst mean over 0.98–1.00s excluding edges, late high-burst mean before the step, first approximately 4 ms (excluding mixed step pixel), late visible low level just before 1.50s. The inferred step (high plateau divided by earliest fully low output) is ~28.35 to 28.72 dB across ratios; common 28.5 dB used. This is an estimate from processed output—not an independently captured source signal. Hardware incremental burst GR is calculated with the common step minus the output increase (late high plateau vs preburst low amplitude). Three-decimal targets are reproducibility, not claimed hardware measurement precision. The hardware source's 4:1 10dB reported reduction is separately tested as an actual 10dB gain change; the reported meter depth is not the same quantity as the reconstructed waveform depth.

| Ratio | Inferred step dB | Preburst/initial depth dB | Late visible/initial depth dB | T63 preburst excursion (ms) | T63 late visible excursion (ms) | Reconstructed burst GR target (dB) |
|---|---:|---:|---:|---:|---:|---:|
| 4:1 | 28.41 | 19.29 | 19.14 | 96.5 | 95.4 | 19.378 |
| 8:1 | 28.35 | 22.10 | 21.00 | 184.3 | 167.6 | 22.253 |
| 12:1 | 28.67 | 23.60 | 22.71 | 214.6 | 196.4 | 23.429 |
| 20:1 | 28.72 | 25.34 | 23.12 | 267.9 | 205.5 | 25.119 |
| All | 28.51 | 22.78 | 21.83 | 67.0 | 65.9 | 22.770 |

Subpixel extraction: for each RGB pixel blue occupancy = max(0,B-max(R,G))/255; sum each column. 490px graph x coordinates start=18, on=35, off=160, end=476; 1000px graph start=38, on=73, off=326, end=972. Preburst average [start+3,on-3), high mean [off-20*k,off-5*k), low mean [off,off+4*k), last visible [end-20*k,end-3*k), k=1 for 490px and 2 for 1000px. T63 using threshold initial+.6321205588*(preburst-initial) and first crossing after off, 520ms divided by (end-start). Results approximate (including some 1 ms pixel resolution; original recordings unavailable).

## Primary results: same relative input step, matched burst gain reduction on the actual VST3

Nominal high +8dBu / low -20.5dBu (plugin -18dBFS=+4dBu); physical absolute level is an assumption. 1kHz, 140ms burst A7/R7, same ratio, same tone step for all five. Input knob adjusted independently to match measured burst gain change; it is not held constant between ratios. Output fraction .025. Actual incremental gain change = input step dB minus 20log10(late high output fundamental/preburst low fundamental). Coherent 1ms fundamental bins. Only numerical target matches within 0.1dB accepted. Release T63 uses actual matched end-of-burst GR-derived starting amplitude and preburst low signal amplitude as endpoint, in linear amplitude. Hardware reference uses graphed initial and preburst amplitudes; because initial from the graph and inferred high GR agree within the step uncertainty, this uses the same reference. No GR-meter proxy. No sound source beyond synthetic tone.

| Ratio | Target GR dB | Actual GR dB | Error dB | Hardware T63 ms | VST3 T63 ms | VST3 time excess | Input fraction |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4:1 | 19.378 | 19.349 | -0.029 | 96.5 | 374.5 | 288.1% | 0.6000000 |
| 8:1 | 22.253 | 22.249 | -0.004 | 184.3 | 377.5 | 104.8% | 0.8000000 |
| 12:1 | 23.429 | 23.424 | -0.005 | 214.6 | 397.5 | 85.2% | 0.8849521 |
| 20:1 | 25.119 | 25.115 | -0.004 | 267.9 | 449.5 | 67.8% | 0.8294026 |
| All | 22.770 | 22.775 | 0.005 | 67.0 | 79.5 | 18.7% | 0.7603407 |

All five targets matched numerically within 0.03 dB on both 2× and 4×. The release T63 agrees to the 1ms measurement resolution between oversampling settings. The normal-ratio VST3 release is slower at the same reconstructed GR and same inferred step, even after properly matching the burst GR. All-buttons is closer but its early release phase differs. Hardware absolute voltage and precise source step not published, so this is not a calibrated 0.03dB hardware accuracy claim. The VST3 attack output-envelope crossing is quantized at .5ms in all these fixed-step tests (first 1ms bin); that is not a valid microsecond attack measurement.

## Secondary: original approximate recovery targets, distinct metric

The previous report used the post-step 1–4ms residual recovery depth, not the gain change during the high burst. The separate workflow [52876175533](https://github.com/jerrykilgore8995-dotcom/Testing-/actions/runs/52876175533) explicitly matched both metrics independently. Under the original fixed steps every burst-GR target matched. Matching the later post-step residual required lowering the low probe level, and therefore changing the step; this is diagnostic, not the same input waveform. High interval remained 140ms and +8dBu. 
| Ratio | Mode | Target | Actual burst GR | Actual early recovery depth | Relative step dB | T63 burst-start (ms) | T63 early-start (ms) | Target matched |
|---|---|---:|---:|---:|---:|---:|---:|---|
| 4 | burst-gr-fixed-step | 10 | 10.001 | 7.439 | 27 | 231.5 | 279.5 | yes |
| 4 | burst-gr-fixed-step | 17.4 | 17.413 | 13.949 | 27 | 236.5 | 247.5 | yes |
| 4 | recovery-depth-adjusted-step | 17.4 | 20.877 | 17.317 | 31 | 413.5 | 425.5 | yes |
| 8 | burst-gr-fixed-step | 19.8 | 19.800 | 16.430 | 27 | 435.5 | 452.5 | yes |
| 8 | recovery-depth-adjusted-step | 19.8 | 23.324 | 19.752 | 29 | 463.5 | 472.5 | yes |
| 12 | burst-gr-fixed-step | 20.2 | 20.238 | 16.860 | 26 | 444.5 | 459.5 | yes |
| 12 | recovery-depth-adjusted-step | 20.2 | 23.770 | 20.187 | 28 | 457.5 | 464.5 | yes |
| 20 | burst-gr-fixed-step | 24.3 | 24.295 | 20.554 | 30 | 538.5 | 549.5 | yes |
| 20 | recovery-depth-adjusted-step | 24.3 | 28.691 | 24.326 | 34 | 610.5 | 617.5 | yes |
| All | burst-gr-fixed-step | 22.7 | 22.689 | 15.590 | 29 | 80.5 | 87.5 | yes |

The first workflow's All-buttons depth search encountered a nonpositive fundamental in one candidate and stopped; its fixed-step 2×/4× burst GR measurements succeeded and are included. A separate robust All-buttons depth search [52876788234](https://github.com/jerrykilgore8995-dotcom/Testing-/actions/runs/52876788234) rejects invalid candidate envelopes rather than treating them as valid measurements.

At report publication, the additional all-buttons post-step-depth search is still running. The definitive fixed-waveform matched-burst GR and timing measurements for All buttons and all other ratios are already complete; the auxiliary job does not affect that comparison. Under the original fixed waveform, 22.689 dB burst GR produces 15.590 dB residual after the first 1–4 ms, which is not a match to the separate 22.7 dB residual-depth target.

## Complete measured rows available at publication

Blank values mean a threshold was not reached in the capture or was not defined. Ratio 0=All. Times in ms, amplitude levels in dB. Raw envelope files and pilot sweeps are also in the Actions artifacts.

```csv
test,ratio,os,mode,target_db,metric,matched,error_db,high_dbu,low_dbu,step_db,input_fraction,burst_gr_db,first_bin_recovery_depth_db,recovery_depth_db,baseline_residual_db,early_residual_db,attack63_db_envelope_ms,release63_burst_gr_excursion_ms,release63_early_excursion_ms,release63_first_bin_excursion_ms,release63_db_from_burst_ms,release95_early_excursion_ms,release99_early_excursion_ms
refined_common_step,20,2,burst-gr-fixed-step,25.119,burst_gr_db,true,-0.003706860398434486,8,-20.5,28.5,0.8294026,25.115293139601565,23.426247304608985,20.987122697252545,-38.530298094805076,-35.31487236928336,0.5,449.5,456.5,452.5,252.5,628.5,1251.5
refined_common_step,20,4,burst-gr-fixed-step,25.119,burst_gr_db,true,-0.001980531052637957,8,-20.5,28.5,0.8294026,25.117019468947362,23.42830143039905,20.98938357353399,-38.53457705146596,-35.317175893672264,0.5,449.5,456.5,452.5,252.5,628.5,1237.5
refined_common_step,8,2,burst-gr-fixed-step,22.253,burst_gr_db,true,-0.003554352434871788,8,-20.5,28.5,0.8,22.24944564756513,20.986074463396317,18.669058182008445,-40.85137074397679,-35.41546286626992,0.5,377.5,384.5,379.5,223.5,556.5,
refined_common_step,8,4,burst-gr-fixed-step,22.253,burst_gr_db,true,-0.0037180270095618084,8,-20.5,28.5,0.8,22.24928197299044,20.98637490063044,18.66865119127516,-40.863339023418334,-35.41622359322882,0.5,377.5,384.5,379.5,223.5,556.5,
refined_common_step,0,2,burst-gr-fixed-step,22.77,burst_gr_db,true,0.005410049169761066,8,-20.5,28.5,0.7603407,22.77541004916976,20.39299597737747,15.040981451871886,-18.74897921193427,-23.421410116529024,0.5,79.5,87.5,81.5,13.5,256.5,397.5
refined_common_step,0,4,burst-gr-fixed-step,22.77,burst_gr_db,true,0.005779771473623185,8,-20.5,28.5,0.7603407,22.775779771473623,20.393234129751477,15.040386013563548,-18.742830215650546,-23.421853091947323,0.5,79.5,87.5,81.5,13.5,256.5,397.5
refined_common_step,4,2,burst-gr-fixed-step,19.378,burst_gr_db,true,-0.029342119072069295,8,-20.5,28.5,0.6,19.34865788092793,18.0475717183312,15.909345089955153,-52.04026752420043,-33.970892687649695,0.5,374.5,388.5,379.5,210.5,824.5,
refined_common_step,4,4,burst-gr-fixed-step,19.378,burst_gr_db,true,-0.029186406491586325,8,-20.5,28.5,0.6,19.348813593508414,18.048203059404965,15.909345680855186,-52.075323634660236,-33.97147254274459,0.5,374.5,388.5,379.5,210.5,824.5,
refined_common_step,12,2,burst-gr-fixed-step,23.429,burst_gr_db,true,-0.00504572085239019,8,-20.5,28.5,0.8849521,23.42395427914761,22.127015011751826,19.802219595703964,-38.468140164290226,-35.26859047374923,0.5,397.5,403.5,399.5,236.5,548.5,710.5
refined_common_step,12,4,burst-gr-fixed-step,23.429,burst_gr_db,true,-0.00533871907169825,8,-20.5,28.5,0.8849521,23.4236612809283,22.127190584746614,19.801612398732072,-38.46956944564853,-35.269659977456854,0.5,397.5,403.5,399.5,236.5,548.5,709.5
original_depths,8,2,burst-gr-fixed-step,19.8,burst_gr_db,true,0.000375767556935358,8,-19,27,0.5831761,19.800375767556936,18.52923566869516,16.430376066690172,-44.54361466155896,-35.04385253802482,0.5,435.5,452.5,441.5,235.5,1099.5,
original_depths,8,4,burst-gr-fixed-step,19.8,burst_gr_db,true,0.00017428151670983993,8,-19,27,0.5831761,19.80017428151671,18.52899445622638,16.429770896266472,-44.56558111561,-35.04545919655009,0.5,435.5,452.5,441.5,235.5,1099.5,
original_depths,8,2,recovery-depth-adjusted-step,19.8,recovery_depth_db,true,-0.04769308584017651,8,-21,29,0.7043092,23.32435345094615,22.00892698964664,19.752306914159824,-46.2337258026594,-34.57520633220605,0.5,463.5,472.5,466.5,259.5,739.5,
original_depths,8,4,recovery-depth-adjusted-step,19.8,recovery_depth_db,true,-0.04835346877669977,8,-21,29,0.7043092,23.32400040818579,22.008933468986505,19.7516465312233,-46.27771947661583,-34.576293716625834,0.5,463.5,472.5,466.5,259.5,739.5,
original_depths,4,2,burst-gr-fixed-step,17.4,burst_gr_db,true,0.012647001306845596,8,-19,27,0.75,17.412647001306844,16.24799755753329,13.948992849913296,-42.81256088147376,-36.419880788412954,0.5,236.5,247.5,240.5,141.5,481.5,
original_depths,4,4,burst-gr-fixed-step,17.4,burst_gr_db,true,0.01254358263149058,8,-19,27,0.75,17.41254358263149,16.24848992336735,13.948845158392007,-42.80489278951897,-36.42005936510873,0.5,236.5,247.5,240.5,141.5,481.5,
original_depths,4,2,recovery-depth-adjusted-step,17.4,recovery_depth_db,true,-0.08294290946099636,8,-23,31,0.6353469,20.876542489890987,19.468436556973156,17.317057090539002,-52.385836939354824,-32.706503371346294,0.5,413.5,425.5,417.5,230.5,882.5,
original_depths,4,4,recovery-depth-adjusted-step,17.4,recovery_depth_db,true,-0.08300621163579436,8,-23,31,0.6353469,20.87658698566368,19.469325389779343,17.316993788364204,-52.48324242548961,-32.70691882531716,0.5,413.5,425.5,417.5,230.5,882.5,
original_depths,20,2,burst-gr-fixed-step,24.3,burst_gr_db,true,-0.005358658177694764,8,-22,30,0.6632109,24.294641341822306,22.618831078790524,20.554084080624918,-42.40380467932155,-33.12198543480244,0.5,538.5,549.5,542.5,288.5,1166.5,
original_depths,20,4,burst-gr-fixed-step,24.3,burst_gr_db,true,-0.006130896714761747,8,-22,30,0.6632109,24.29386910328524,22.61929893441752,20.553855030000015,-42.448208132374,-33.12109710101727,0.5,538.5,549.5,542.5,288.5,1166.5,
original_depths,20,2,recovery-depth-adjusted-step,24.3,recovery_depth_db,true,0.0255352652188634,8,-26,34,0.9006826,28.6911037163079,26.752699872965685,24.325535265218864,-39.35360561576505,-31.771088746951932,0.5,610.5,617.5,613.5,316.5,1210.5,
original_depths,20,4,recovery-depth-adjusted-step,24.3,recovery_depth_db,true,0.028203699258831705,8,-26,34,0.9006826,28.693188105113315,26.755695683788794,24.328203699258832,-39.35550709934227,-31.780660342036114,0.5,610.5,618.5,613.5,316.5,1210.5,
original_depths,4,2,burst-gr-fixed-step,10,burst_gr_db,true,0.0008787895761521725,8,-19,27,0.3899339,10.000878789576152,8.805009274785734,7.43916944377921,-71.82833096226435,-33.42672664380413,0.5,231.5,279.5,251.5,136.5,,
original_depths,4,4,burst-gr-fixed-step,10,burst_gr_db,true,0.001097811907456503,8,-19,27,0.3899339,10.001097811907457,8.805620974994817,7.439348012428393,-71.92950049957909,-33.42767272339858,0.5,231.5,279.5,251.5,136.5,,
original_depths,12,2,burst-gr-fixed-step,20.2,burst_gr_db,true,0.03849323651914105,8,-18,26,0.5903087,20.23849323651914,18.968404415732522,16.860282885383903,-43.06424551016398,-35.667991638156565,0.5,444.5,459.5,449.5,240.5,1088.5,
original_depths,12,4,burst-gr-fixed-step,20.2,burst_gr_db,true,0.03771466236775822,8,-18,26,0.5903087,20.237714662367758,18.967949698841103,16.859336736891827,-43.090149658699985,-35.66898328514767,0.5,444.5,459.5,449.5,240.5,1088.5,
original_depths,12,2,recovery-depth-adjusted-step,20.2,recovery_depth_db,true,-0.012774643703760802,8,-20,28,0.725955,23.77011547236799,22.45664238686158,20.18722535629624,-42.307611100707625,-34.99526604610384,0.5,457.5,464.5,459.5,260.5,672.5,911.5
original_depths,12,4,recovery-depth-adjusted-step,20.2,recovery_depth_db,true,-0.013557005804695876,8,-20,28,0.725955,23.769556520428694,22.456598506257166,20.186442994195303,-42.31973217164097,-34.99610099157024,0.5,457.5,464.5,459.5,260.5,672.5,909.5
original_depths,0,2,burst-gr-fixed-step,22.7,burst_gr_db,true,-0.010677380779426926,8,-21,29,0.7846695,22.689322619220572,20.62411898735869,15.589683851732648,-18.903493483850077,-23.505344808194444,0.5,80.5,87.5,82.5,13.5,254.5,378.5
original_depths,0,4,burst-gr-fixed-step,22.7,burst_gr_db,true,-0.010161748180109953,8,-21,29,0.7846695,22.68983825181989,20.624854385799697,15.589257617286126,-18.897414436329182,-23.505789348359368,0.5,80.5,87.5,82.5,13.5,254.5,378.5
```

## Conclusion
All five burst GR depths matched within 0.03 dB of the digitized targets on the unchanged Windows VST3 using a common reconstructed input step. The release discrepancies persist at matched GR. The separate residual-depth searches are not a fixed-step comparison. Do not use unmatched depths for timing accuracy scores, do not equate a 1 ms envelope bin to microsecond attack, and do not claim calibrated absolute hardware input equality where it wasn't published.
