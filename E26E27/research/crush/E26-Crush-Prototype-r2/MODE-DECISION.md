# Crush 1/2/3 — selected offline mode specification

Three modes change only the FET drain-to-gate AC compensation trim. The
2N5457 model, audio/detector high-pass, 0.26 drain-drive scale, 1k divider
resistor, pre/de-emphasis, timing constants and gate control law are shared.

- Crush 1: 46% — strongest K2, still develops odd harmonics on hot HF.
- Crush 2: 48% — selected provisional default (compromise).
- Crush 3: 49% — lowest K2 relative to odd harmonics, harder/leaner.
- Off: future production implementation must preserve compressor output.

Use `python crush_modes.py --mode 1/2/3` to emit the offline SPICE fixture;
omitting --mode emits Crush 2. `python crush_modes.py --test` runs all mode
comparisons, writing crush_modes.csv and crush_modes_imd.csv. The prototype
uses R1's InterFET model and idealized detector. No VST3/production changes.
Default is provisional: user mentioned both 48% and possibly 49%, and 48%
is the more moderate recommendation. Even/odd balance is level/frequency
dependent: the names describe the relative voicing, not fixed ratios.
FET drive and compression are intentionally matched; see actual GR values.
