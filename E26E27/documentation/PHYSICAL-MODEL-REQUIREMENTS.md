# E26/E27 full electrical fidelity gates (not yet implemented in the VST3)
Target: user's original E-series bus master, not a channel-strip or GSSL clone.
No extra saturation or harmonic injection. User explicitly permits a cheaper
power supply equivalent if it retains real noise, ripple, finite output
impedance, rail sag and signal-dependent cross-coupling.

## Prioritized references and calibration
- dbx 202C factory drawing 340140-02 and dbx specification sheet (merged PDF,
  pages 12 and 6), plus application diagram page 4:
  https://proaudiodesignforum.com/images/pdf/dBx_200_202_202C_2001_2000T_202XT_Schematics_Merged.pdf
  At 1 kHz, -20 to +20 dB gain, 10 uA combined input+output current:
  0.01% typical THD; at 100 uA: 0.03% typical. 60 Hz/7 kHz 4:1 IMD:
  0.1% typical at +/-20 dB gain, 0.05% typical at 0 dB;
  max 0.15% and 0.1% respectively. Noise current 3e-10 A RMS; bandwidth
  unspecified in document, so do not infer density without additional data.
  FR +/-0.1 dB at unity and +/-0.3 dB at +/-20 dB gain through 20 kHz.
  650 ohm control input +/-5% in data sheet; NOTE rev 02 internal circuit
  lists a 750-ohm R15 and the provisional DC MNA computes 799.87 ohm
  incremental input. This is a real unresolved revision/calibration inconsistency.
  Do NOT quietly change drawn R15 to fit the older spec; measure/reference
  specific module revision and track source. The v0.2 runtime uses ~800 ohm
  provisional internal model result and is not an accepted hardware match.
- TI NE5534 SLOS070D, typical 1e5 open loop DC gain, nominal 10 MHz GBW,
  4 nV/sqrtHz ordinary NE5534 at 1kHz, 0.6pA/sqrtHz typical current noise,
  7 nV/sqrtHz and 2.5pA/sqrtHz at 30 Hz; 6 V/us SR with 22pF compensation.
  https://www.ti.com/lit/ds/symlink/ne5534.pdf
  Datasheet limits and curve extraction are required, not simplistic fixed THD.
  Period TL081, LF351, CA324 need verified exact models. No substitution
  with TL081H or a modern CMOS redesigned variant. NE5534 nonlinear
  output stage under each actual load to be simulated with finite input and
  output impedances, not nominal unity filters.
- TI capacitor distortion measurements, including improperly biased electrolytic,
  tantalum, film, X5R, 1 Vrms fixture: https://www.ti.com/lit/an/slyt796a/slyt796a.pdf
- Analog Devices experimental capacitor THD+N data and dielectric distinctions:
  https://www.analog.com/en/resources/technical-articles/do-passive-components-degrade-audio-quality-in-your-portable-device.html
- KYOCERA AVX tantalum application guidelines include measured loss/ESR,
  frequency/temperature dependence, leakage and DC/ripple conditions:
  https://kyocera-avx.com/docs/techinfo/TechSumAppGuide.pdf
  They do not identify exact original board parts or provide enough THD
  data to derive unique nonlinear charge coefficients for those parts.
- Cyril Bateman measured tantalum and aluminium electrolytic distortion:
  https://linearaudio.net/sites/linearaudio.net/files/Bateman%20EW%2001%202003%20mar2003%2010%20to%20100uF%20caps%20and%20100%20Hz%20measurements_0.pdf
- Douglas Self, electrolytic distortion measurements:
  https://audioxpress.com/article/selecting-electrolytic-capacitors-for-lowest-distortion
- Regulator references: TI LM337 datasheet, 78L/79L, 7815 etc. Model exact
  local 10-ohm/10-uF decoupling and actual regulator output impedance/noise.
  External 18V console supply ripple level not yet sourced.
- Original 4000 G operator manual documents threshold interaction and E-to-G
  electrical revisions. https://funkwerkes.com/web/wp-content/techdocs/MixedProAudio/SSL/SSL_console_manual_chapter_1-2.pdf
  GroupDIY GSSL clone measured ratio thread is a secondary comparison,
  not original 82E26 E hardware:
  https://groupdiy.com/threads/ssl-clone-compressor-ratio-measurements.944/
  Use G design as permitted proxy only after verifying actual measured curves
  and recording revision, setup, input level, threshold and timing.
  No original E master-bus full curve dataset obtained yet.

## Implementation work now in reference
1. stage_ac.py: complex MNA of both T2/T4 patch differential amplifiers;
   each 10uF AC coupling capacitor explicit, realistic loading and resistor/
   opamp noise sources. Open-loop output resistance (50 ohm) provisional,
   single-pole NE5534 reduction; no full finite slew/output distortion.
   At 1 kHz, modeled patch T2 input impedance 4.296k and T4 10.017k
   with the specified single-ended driving geometry. Not external XLR
   input specs. At 20 Hz, computed maximum voltage across an individual
   10uF cap about 0.026 V peak per V input peak; the voltage materially
   falls toward high frequencies. This is why cap harmonics must not be
   applied as a global waveshaper.
2. physical_components.hpp: implicit nonlinear differential charge capacitor,
   series ESR, leakage, dielectric absorption RC states; physical rail
   current/sag, Johnson noise, shot-noise densities and PSRR. Nonlinear
   capacitor coefficients deliberately default to zero until fitted.
   Sensitivity test separate from calibration. Do not interpret chosen
   0.001/0.01 1/V values as any manufacturer's model.
3. Stage noise and rail current are computed at physical nodes; the
   oscillator for supply ripple must be at 60/120 Hz for US mains, phase
   correlation by rail and common stereo supply. 50/100 Hz optional
   for overseas consoles. Do not mix in hum at an arbitrary dBFS.
4. Full component inventory includes C3-C6 and C11-C14 back-to-back
   10uF polarized coupling devices (verify as-built parts and orientation),
   C9 2.2uF, C18 6.8uF, E27 C1/C2 .47/6.8uF Auto and C3-C6 .47uF.
   Dielectric material is not specified by capacitance/voltage alone:
   inspect photos/service BOM for film/tantalum and small pF capacitors.
   C0G/NP0 and similar Class I small-value parts may have extremely low
   distortion, do not deliberately add a nonlinear coefficient without data.
   Sidechain timing cap distortion is control-signal modulation, not
   equivalent to inserting audio harmonics directly.
5. Need fit capacitor model on actual representative device fixtures
   with voltage, bias, load, multiple frequencies and harmonics, ensure
   positive differential capacitance. Then replace stage approximations
   in runtime and compare full transient reference. Model PSU separately
   for common/independent rails, dynamic load, thermal/shot/1/f, regulator
   noise and ripple transfer. Noise validation at zero input with gain,
   threshold and GR states, no gate.

## Acceptance criteria
90% must be defined over measured hardware metrics, not lookup RMS similarity.
Suggested gates: FR +/-0.5 dB and phase +/-5 degrees vs measured 20Hz-20kHz;
gain curves +/-0.5 dB above threshold with 2/4/10 ratios including first
10/second 10/third 10 dB GR; attack and release to defined settling criteria
within 10%; THD/harmonic orders and IMD compared separately, especially with
driven VCA at several amounts of GR; noise floor/hum level and spectral shape
with measurement bandwidth; impedances and output loading; stereo linking;
sample aliasing and clipping. Full-scale calibration +18 dBu unless hardware
measurement specifies otherwise. Zero lookahead, Windows 44.1 kHz deadline
5.805 ms/256 or 11.610 ms/512, worst-case check with other tracks active.
