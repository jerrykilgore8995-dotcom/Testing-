* ADC 441 line output and meter amplifiers. Module pins 11 and 14 are
* supplied by the host wiring, normally from output selection and pin 13.
.subckt cat22_line_amp line_input line_output rail14 earth
R700 rail14 input_bias 39.2k
R701 line_input earth 330k
R702 d700_cathode earth 3.24k
R703 input_bias q700_base 270k
R704 q702_base q700_collector 22k
R705 q700_emitter earth 1.21k
R706 line_output q700_emitter 6.81k
R707 q701_collector earth 2.2k
R708 rail14 q702_base 2.2k
R709 upper_bias q707_base 6.81k
R710 q707_base lower_bias 2.74k
R711 d701_anode upper_bias 560
R712 q704_emitter line_output 6.8
R713 line_output q703_emitter 6.8
C700 line_input q700_base 100n
C701 input_bias earth 10u
C702 q700_base earth 27p
C703 upper_bias q700_collector 10p
C704 rail14 earth 1u
D700 input_bias d700_cathode D1N914
D701 d701_anode q704_base D1N4148
D702 q703_base lower_bias D1N4148
Q700 q700_collector q700_base q700_emitter BC547C
Q701 q701_collector q700_collector q702_base BC557B
Q702 upper_bias q702_base rail14 BC557B
Q703 earth q703_base q703_emitter BFR80
Q704 rail14 q704_base q704_emitter BFR40
Q705 q704_base q704_emitter line_output BC547C
Q706 q703_base q703_emitter line_output BC557B
Q707 upper_bias q707_base lower_bias BC547C
J708 lower_bias earth earth SPF321
.ends cat22_line_amp

.subckt cat22_meter_amp driver meter rail18 rail10 earth params: trim583=0
C580 driver meter_bias 10u
R580 rail10 meter_bias 68k
R581 meter_bias q580_base 4.7k
R582 meter_bias earth 22k
R583 meter_feedback earth {trim583}
R584 rail18 q580_collector 6.8k
R585 q581_collector meter_feedback 1.5k
R586 meter_feedback earth 287
R587 meter earth 100k
C581 q581_collector meter 22u
C582 q580_collector q581_collector 27p
Q580 q580_collector q580_base meter_feedback BC547C
Q581 q581_collector q580_collector rail18 BC557B
.ends cat22_meter_amp
