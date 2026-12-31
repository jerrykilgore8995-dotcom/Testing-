# 1176 hardware timing evidence (any revision)

Search expanded per user request to all physical 1176 revisions and clones, including full control sweeps, multiple compression depths and different input operating levels. No plugin output is used as an independent hardware reference.

## 1. Felix Eichas (2019), Helmut-Schmidt University

https://openhsu.ub.hsu-hh.de/bitstream/10.24405/9132/1/openHSU_9132.pdf

Actual Rev D DIY unit on Arduino-driven servo test rig. Printed pp. 68–74, Fig. 6.18–6.21. Nine relative digital signal levels (-50 to 0 dB), multisine 50 Hz to 2 kHz, each level about 0.55 s. The timing controls' angular positions are numbered 1–9; Fig. 6.20 is a two-dimensional measured effective-attack surface. The graph was visually verified at PDF page 87: z-axis ticks 2.3–2.7 ms, surface roughly 2.2–2.7 ms. Figure 6.21, PDF page 88, overlays the fitted second-degree response. This is the study's effective attack quantity, not necessarily the factory 63% attack criterion or timing-cap RC tau; do not substitute it as a microsecond attack spec.

The authors model ratio changes with separate measured curves and treat input/output separately; they do not claim a full joint sweep of all five controls. Their example of ten subdivisions of two timing controls yields 100 optimisation runs; the figure itself shows a 1–9 angular grid. Absolute dBu, gain reduction depths per point, release-time matrix and raw data files not verified in public report.

Underlying 2016 master's thesis: Etienne Gerat, Virtual analog modeling of a UREI 1176LN analog dynamic range control system. Related AES paper https://aes.org/publications/elibrary-page/?id=19249 (9852, 2017). Live AES access did not advance past site verification; no paper or raw archive fetched.

## 2. Austin Moore (2017), University of Huddersfield

https://eprints.hud.ac.uk/id/eprint/34118/
https://eprints.hud.ac.uk/id/eprint/34118/1/FINAL%20THESIS%20-%20MOORE.pdf

Chapter 6: three physical units involved (vintage blackface and two UA reissues; unit varies by subtest).
- Section 6.3, figs 6-1 through 6-6: program-dependence trial; 10 ms transient, 500 ms low-level portion, 2 s sustained high-level portion, 2 s recovery. Levels differ by 8 dB. Nominal 10 dB meter GR, 1 kHz and 50 Hz; A3/R7 at 4:1 and A7/R7 at 20:1. The old blackface recovers faster than the tested reissues.
- Section 6.4: three input-drive settings, 50 Hz and 1 kHz; compressor disengaged, THD and clipping rather than timing. The prose inconsistently labels the middle drive value +21 and +24 dBu, so do not treat it as a verified absolute operating level without checking the captures.
- Section 6.6.1: IMD at 1, 3, 5, 7, 10 dB meter indicated GR plus pinned meter, at all ratio settings including all-buttons. Not timing results; all-buttons meter readings especially require caution.
- Section 6.6.2: all numbered attack and release positions, one control fixed fastest while the other sweeps, at 4:1 and all-buttons; THD and IMD (not timings). Figures 6-19 through 6-21.
- Section 6.14: 50 Hz signal, 100 ms overall with 20 ms initial transient, nominal 6 dB GR, 4:1, R7, A1..A7. Table 6-17 output-envelope MIRToolbox linear attack feature is 20, 21, 22, 22, 23, 24, 25 ms for positions 1..7 respectively. This feature measures the shaped test signal, not the 1176 sidechain time constant/T63. Do not calibrate to it as hardware attack in microseconds.
- 44.1 kHz, 24-bit, Prism converters. Author identifies a companion data drive carrying discrete audio files. Public repository lists thesis PDF only; source audio not verified accessible.

## 3. Zachary Cox (2016), actual Rev D

https://zacharycoxaudio.wordpress.com/2016/02/04/compression-study-4-urei-1176ln-revd-gr-curves/
https://zacharycoxaudio.wordpress.com/2016/02/04/compression-study-5-urei-1176ln-revd-gr-curve-part-1/

A7/R7, 4:1 across 20 Hz, 100 Hz, 1 kHz and 5 kHz; transient and sustained burst responses. Author reports about 200 ms transient and 1400 ms sustained recovery at 1 kHz, 100/850 ms at 5 kHz. Second study 1 kHz transient, A7/R7: approximately 140 ms at 4:1 after 10 dB reduction, 260 ms at 8:1, 330 ms at 12:1 and 72 ms all-buttons; 20:1 shown graphically. These are author-reported recovery durations, not necessarily 63% crossing; actual GR differs by ratio, so compare the waveform under identical excitation.

## 4. Florian Parzer (2006), two vintage Rev G units

https://www.floxbox.net/data/bachelorarbeit_florianparzer.pdf

Printed pp. 29–31: serial 7368 and 7386, maximum attack/release time at 8:1, measured 63% recovery 2.43 and 1.59 s respectively; all-buttons 156 and 131 ms. The table on p. 36 with multiple burst lengths is explicitly a UAD software test despite confusing caption, so exclude it from hardware-only quantitative calibration. Section 4.3.3.1 has additional comparative waveforms and two-stage attack observations.

## 5. Supplementary original hardware trace

https://www.kvraudio.com/forum/viewtopic.php?p=6432357
Warm Audio physical WA76 reported trace at 4:1, A50%, R75%, approx 18 dB GR, stepped 1 kHz 0/-12 dBFS; a single condition, not the full matrix.

## Evidence limitation and decision

A full, calibrated, freely available hardware dataset with every attack x release x ratio x input-control/operating-level x GR-depth combination was not verified. The two academic projects together provide the broadest documented test coverage; neither public PDF is a complete labeled timing CSV. Maintain existing Rev A/AB settings and do not fit a parameter to incomplete or mismatched data. If raw hardware test tone captures can be obtained from authors, extract separate attack/release linear-amplitude and dB excursion metrics and record input calibration, ratio, knob positions, steady GR and stimulus duration for every row.
