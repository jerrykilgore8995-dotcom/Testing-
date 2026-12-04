* ADC 441, zones L4-M1 and L7-M5.
* The Band 1 JFET model is supplied externally so an uncharacterized
* replacement cannot silently enter a whole-card validation run.
.subckt cat22_band1_filter driver b1_test_in b1_filter_out rail18 earth
R180 driver lp_a 301k
R181 lp_a lp_b 274k
R182 lp_b q180_gate 1k
C181 lp_b earth 4700p
J180 q180_drain q180_gate lp_feedback SPF321
R183 rail18 q180_drain 6.8k
Q181 lp_feedback q180_drain rail18 BC557B
C180 lp_feedback lp_a 10n
R184 lp_feedback earth 10k
R185 lp_feedback b1_test_in 2.2k
Q182 rail18 b1_test_in b1_filter_out BC547C
R186 b1_filter_out earth 6.8k
.ends cat22_band1_filter

* Q282 receives the low- and high-band filter outputs. The Q280/Q281
* pair subtracts their AC contribution from the broadband input.
.subckt cat22_band2_filter driver b1_filter_out b3_filter_out b2_test_in b2_filter_out rail18 earth
R280 driver b2_test_in 2.21k
R281 rail18 q280_emitter 1k
Q280 b2_test_in q280_base q280_emitter BC557B
C280 rail18 q280_base 10u
R283 rail18 q280_base 82k
R284 q280_base q281_base 330k
Q281 b2_test_in q281_base q281_emitter BC547C
R282 q281_emitter earth 1.07k
R285 q281_base earth 82k
C281 q282_emitter q281_base 10u
Q282 rail18 q282_base q282_emitter BC547C
R286 q282_emitter earth 22k
R287 b3_filter_out q282_base 10k
R288 b1_filter_out q282_base 10k
Q283 rail18 b2_test_in b2_filter_out BC547C
R289 b2_filter_out earth 6.8k
.ends cat22_band2_filter
