* ADC 441, zones L12-M10. The collector output also feeds the Band 2 control network.
.subckt cat22_band3_filter driver b3_test_in b3_filter_out rail18 rail10 earth
C380 driver hp_a 6800p
C381 hp_a hp_b 6800p
R380 rail10 hp_b 11k
R381 hp_b q380_base 1k
Q380 rail18 q380_base q380_emitter BC547C
R382 q380_emitter hp_a 5.62k
R383 q380_emitter b3_test_in 2.2k
R384 q380_emitter earth 6.8k
Q381 b3_filter_out b3_test_in earth BC557B
R385 rail18 b3_filter_out 6.8k
.ends cat22_band3_filter
