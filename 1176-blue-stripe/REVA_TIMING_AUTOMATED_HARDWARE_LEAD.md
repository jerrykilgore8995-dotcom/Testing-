# Further hardware timing research

## Detailed automated measurement project (secondary reference, not Rev A)

Felix Eichas, *System Identification of Nonlinear Audio Circuits*, Helmut-Schmidt University, Hamburg, 2019.
https://openhsu.ub.hsu-hh.de/bitstream/10.24405/9132/1/openHSU_9132.pdf

Chapter 6, especially pp. 68–74 (printed pagination):
- Section 6.5.1 describes a multisine stimulus (50 Hz–2 kHz), nine randomly chosen relative digital levels from -50 to 0 dB, with roughly 0.55 s per level.
- Section 6.5.4 documents the Arduino/servo-controlled physical 1176LN Rev D DIY unit (Fig. 6.18). A grid of both timing knobs was measured; Fig. 6.20 labels knob angular position from 1 to 9 and shows effective measured attack vs both controls. Fig. 6.21 fits a second-degree mapping.
- Confirms release-control position changes effective attack.
- The source's modeled time constants are not automatically the same as 63% linear gain excursion or 63% dB excursion. The example excitation's 0.55 s dwell cannot demonstrate fully settled slow release at all settings; absolute analog dBu alignment and per-depth timing rows are not established.
- The underlying measurement source is citation [173], Etienne Gerat, *Virtual analog modeling of a UREI 1176LN analog dynamic range control system*, master's thesis, Helmut-Schmidt University, 2016. No public raw capture archive was verified. Related AES paper: https://aes2.org/publications/elibrary-page/?id=19249 (2017).
- Figure screenshots could not be retrieved in the search tool; no numerical values were guessed or digitized.

## Actual Blue Stripe reference and alternative leads

- Audio University, https://audiouniversityonline.com/what-is-the-analog-sound/ : physical original Blue Stripe trace, already discussed in the prior comparison. Unknown precise knobs, ratio, input dBu, and revision/serial. Not complete matrix.
- Original production lab: https://studioelectronics.biz/wp-content/themes/studioelectronic/newsletters/67july.pdf documents personnel logging final 1176 measurements in July 1967, but no multi-level raw timing matrix.
- Universal Audio 2012 modeling announcement explicitly highlights refinements to timing fits and circuit models: https://www.uaudio.com/blogs/press/0404_1176 . Manufacturer may hold characterization data; announcement is not the raw measurement data.
- mix:analog built a physical Rev A clone with reissue transformers and a custom control circuit, formerly remote-accessible: https://blog.mixanalog.com/hardware-1176-blue-stripe-for-free . The service ceased January 31, 2025 (https://mixanalog.com/). Not an original unit nor a presently usable measurement route.
- Physical 6176 limiter ML dataset: https://zenodo.org/records/3562442 . This is not a Rev A and is unsuitable as a direct Rev A timing target.
- Black Lion Bluey models a specially modified vintage Blue Stripe, not the stock original network: https://blacklionaudio.com/en/products/bluey .

## Engineering decision

Retain the calibrated physical Rev A/AB network and existing timing-sweep results. Do not fit to Rev D, plug-in outputs, or manufacturer headline specifications as if those were same-revision, same-level hardware time-domain traces. No original Rev A/AB multi-depth, multi-ratio, multi-knob raw timing dataset was verified publicly in this search. For correlation, require a verified serial/revision and matched analog level, ratio, actual GR, knob settings, load, stimulus duration and timing definition.
