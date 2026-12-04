* ADC 441 Dolby tone oscillator and associated switching.
* R817 is unvalued on the reference drawing. R816 is adjusted on test.
* Q801 calls the 2N4871 model adapter in E, B1, B2 order.
.subckt cat22_tone driver output2_summing tone_switch nr_override tone_test record_interlock rail18 rail91 earth
+ params: trim816=0 r817_value=0
R800 rail18 q800_base 4.7k
R801 q800_base tone_control 39k
R802 tone_control tone_switch 47k
R803 q800_collector earth 330k
R804 q800_collector q801_emitter 15.8k
R805 rail18 q801_b2 100
R806 q801_b1 earth 150
R807 frequency_coupling q802_base 1.5k
R808 q802_collector earth 3.3k
R809 q802_base oscillator_timing_bias 68.1k
R810 oscillator_timing_bias earth 5.23k
R812 q803_base oscillator_timing_bias 75k
R813 q803_collector oscillator_tap 2.2k
R814 oscillator_tap lpf_in 11k
R815 oscillator_tap earth 680
R816 oscillator_tap earth {trim816}
R817 rail91 lpf_in {r817_value}
R818 lpf_in lpf_a 10k
R819 lpf_a lpf_b 13k
R820 lpf_b q805_base 6.8k
R821 oscillator_out earth 680
R822 tone_test earth 10k
R823 rail18 q805_collector 1.5k
R824 oscillator_out switch_bootstrap 33k
R825 switch_bootstrap switch_out 150k
R826 q807_collector q808_control 10k
R827 q807_base record_interlock 47k
R828 record_interlock earth 10k
R829 q808_control tone_switch 10k
R830 rail18 tone_switch 10k
R831 rail18 oscillator_supply 2.2k
R831B q803_base d803_cathode 33k
C800 q801_emitter earth 33u
C801 q801_b2 frequency_coupling 22u
C802 q802_collector q803_base 10n
C803 q802_base q803_collector 10n
C804 oscillator_timing_bias earth 2.2u
C805 lpf_in earth 47n
C807 oscillator_out lpf_a 100n
C808 lpf_b earth 1500p
C809 oscillator_out tone_test 10u
C810 q805_collector oscillator_out 27p
C811 driver switch_bootstrap 10u
C812 output2_summing switch_out 10u
D800 nr_override tone_control 1N914
D801 q807_base rail18 1N914
D802 q808_base q808_control 1S920
D803 tone_switch d803_cathode 1N914
DZD800 earth oscillator_supply BZY88C6V8
Q800 q800_collector q800_base rail18 2N4058
XQ801 q801_emitter q801_b1 q801_b2 CAT22_2N4871
Q802 q802_collector q802_base oscillator_supply 2N4058
Q803 q803_collector q803_base oscillator_supply 2N4058
Q805 q805_collector q805_base oscillator_out BC169
Q806 oscillator_out q805_collector rail18 2N4058
Q807 q807_collector q807_base rail18 2N4058
Q808 switch_out q808_base oscillator_out 2N4058
.ends cat22_tone
