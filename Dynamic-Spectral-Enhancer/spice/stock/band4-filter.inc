* ADC 441, zones L17-M13. This is the discrete filter, ahead of compression.
.subckt cat22_band4_filter driver b4_test_in b4_filter_out rail18 rail10 earth
C480 driver hp_a 2200p
C481 hp_a hp_b 2200p
R480 rail10 hp_b 12k
R481 hp_b q480_base 1k
Q480 rail18 q480_base q480_emitter BC547C
R482 q480_emitter hp_a 4.75k
R483 q480_emitter b4_test_in 2.2k
R484 q480_emitter earth 6.8k
Q481 b4_filter_out b4_test_in earth BC557B
R485 rail18 b4_filter_out 6.8k
.ends cat22_band4_filter
