* ADC 441 common Band 1-4 compressor topology. Element suffixes are
* the last two digits of the drawing designator (e.g. R09 is R109 in B1).
* Every caller must provide the five AOT resistors and band-specific fixed
* values. SPF321 and SPF321_AMP identify the two separately selected
* JFET roles. SFD108 is the original diode identifier.
.subckt cat22_compressor filter_out band_out mix v18 v91 v38 v32 earth
+ cv_buffer_base cv_buffer_out
+ params: trim01=0 trim02=0 trim11=0 trim12=0 trim17=0
+ r08_value=10k r09_value=11k c02_value=22u c06_value=2.2u c07_value=22u
+ r35_value=560k r36_value=20k r37_value=20k

* Input buffer and dual shunt gain-control section.
C00 filter_out input_cap_pair 10u
R00 v91 q00_base 15k
R01 q00_base earth {trim01}
R02 q00_base earth {trim02}
Q00 v18 q00_base fet_reference BC168
R03 fet_reference earth 5.6k
C01 input_cap_pair attenuator_in 10u
R05 attenuator_in fet_reference 33k
R06 attenuator_in first_tap 10k
R07 first_tap j01_drain 3.3k
J01 j01_drain j01_gate fet_reference SPF321
R04 j01_gate gate_bootstrap 330k
R08 first_tap second_tap {r08_value}
J02 second_tap j02_gate fet_reference SPF321
R13 j02_gate j02_bias 330k
R10 j02_bias earth 2.7Meg
R11 j02_bias gate_bootstrap {trim11}
R12 j02_bias gate_bootstrap {trim12}

* Amplifier, clipper and feed-forward injection.
J03 j03_drain second_tap j03_source SPF321_AMP
R14 v18 j03_drain 15k
Q04 q04_collector j03_drain v18 2N4058
C03 q04_collector j03_source 330p
R15 q04_collector j03_source 18.2k
C02 j03_source amplifier_bias {c02_value}
R16 q04_collector amplifier_bias 10k
R17 amplifier_bias earth {trim17}
R18 amplifier_bias earth 681
R20 q04_collector q05_base 10k
R21 v18 q05_collector 470
Q05 q05_collector q05_base band_out BC168
C05 q05_base clip_pair 10u
C04 clip_node clip_pair 10u
D00 earth clip_node 1N914
D01 clip_node earth 1N914
R19 clip_node earth 47.5k
R09 band_out mix {r09_value}
R22 band_out q06_base 39k
R23 q06_base earth 2.2k
R24 band_out q06_emitter 5.6k
Q06 earth q06_base q06_emitter 2N4058
C06 gate_bootstrap q06_emitter {c06_value}
R25 band_out detector_in 4.3k
R26 detector_in filter_out 10k

* Balanced rectifier and gain-control feedback.
C07 detector_in q07_base {c07_value}
R27 q07_base earth 6.8k
R28 q07_base q08_base 39k
R29 v18 q08_base 10k
Q07 q08_base q07_base earth BC169
R30 q08_base earth 18k
Q08 q08_collector q08_base q08_emitter BC168
R31 q08_emitter earth 1k
R32 v18 q08_collector 1k
C08 q08_collector detector_upper 10u
C09 detector_lower q08_emitter 10u
R33 detector_upper v38 6.8k
R34 detector_lower v38 6.8k
D02 detector_upper rectifier 1N914
D03 detector_lower rectifier 1N914
D04 rectifier diode_pair 1N914
D05 diode_pair cv_buffer_base 1N914
R35 v32 rectifier {r35_value}
R36 rectifier cv_buffer_base {r36_value}
R37 cv_buffer_base timing_cap {r37_value}
C10 timing_cap earth 100n
R38 cv_buffer_out earth 47k
R39 v91 cv_buffer_out 150k
D06 cv_buffer_out cv_diode_pair 1N914
D07 cv_diode_pair gate_bootstrap SFD108
R40 cv_buffer_out gate_bootstrap 47k
D08 gate_bootstrap cv_buffer_out 1N914
.ends cat22_compressor
