* ADC 441, zones I13-K5. The four mixing resistors are part of each
* compressor. Pin 8 is routed externally to pin 7 or pin 9.
.subckt cat22_nr_addition mix record_play_send tone_switch nr_override rail18 earth
C530 mix earth 1500p
C532 mix ac_pair 10u
C531 ac_pair clamp_in 10u
Q530 rail18 mix q530_emitter BC168
D530 clamp_in nr_override 1N914
D531 clamp_in clamp_return 1N914
D532 clamp_return clamp_in 1N914
R537 clamp_in clamp_return 47k
R530 rail18 clamp_return 3.3k
C533 q530_emitter ac_out 33u
R531 q530_emitter q531_base 10k
R532 clamp_return q531_base 15k
R533 q531_base earth 909
Q531 clamp_return q531_base earth BC168
R534 ac_out earth 47k
R535 ac_out record_play_send 100
C534 nr_override earth 10u
R536 nr_override tone_switch 4.7k
.ends cat22_nr_addition

.subckt cat22_output2 driver record q541_base output2 rail18 rail10 earth
R540 rail10 q540_base 47k
R545 q540_base earth 10k
Q540 q541_base q540_base q540_emitter BC169C
R541 driver q541_base 10k
R543 q540_emitter earth 12k
R542 q540_emitter record_cap 6.49k
C540 record_cap record 33u
R544 record earth 47k
Q541 q541_collector q541_base q541_emitter BC169
R546 rail18 q541_collector 6.8k
Q542 q542_collector q541_collector rail18 2N4058
R548 q542_collector q541_emitter 2.21k
R547 q541_emitter earth 3.24k
C541 q542_collector output2 10u
R549 output2 earth 47k
.ends cat22_output2
