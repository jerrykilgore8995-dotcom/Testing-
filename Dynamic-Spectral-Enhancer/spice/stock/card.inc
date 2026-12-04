* ADC 441 card transcription, with host-accessible pins exposed. All four compressors
* use the same schematic topology with the fixed component values below.
.include "input-and-driver.inc"
.include "bands.inc"
.include "summing-and-output2.inc"
.include "line-and-meter.inc"
.include "power-stabilizer.inc"
.include "tone.inc"

.subckt cat22_stock input decode record send output1 output2
+ line_input line_output meter rec_interlock tone_on nr_override tone_test
+ host24 rail18 rail14 earth chassis
+ b1_in b2_in b3_in b4_in b1_out b2_out b3_out b4_out
* The AOT trim symbols are supplied by the test setup.
Xstabilizer host24 rail18 rail10 rail91 rail38 rail32 earth chassis cat22_stabilizer
Xinput input decode output1 driver rail18 rail10 earth cat22_input_driver
Xbands driver mix rail18 rail10 rail91 rail38 rail32 earth
+ b1_in b2_in b3_in b4_in b1_out b2_out b3_out b4_out cat22_bands
Xsum mix send tone_on nr_override rail18 earth cat22_nr_addition
Xoutput driver record output2_summing output2 rail18 rail10 earth cat22_output2
Xline line_input line_output rail14 earth cat22_line_amp
Xmeter driver meter rail18 rail10 earth cat22_meter_amp trim583={r583}
Xtone driver output2_summing tone_on nr_override tone_test rec_interlock rail18 rail91 earth cat22_tone
+ trim816={r816} r817_value={r817}
.ends cat22_stock
