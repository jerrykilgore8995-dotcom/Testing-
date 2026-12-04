* ADC 441, zones C17-K13, Cat. 22 serial 15000 and up.
* Module pin 10 = input, pin 9 = decode, pin 6 = output1.
* The transistor model names identify the documented substitutions used by this deck.
.subckt cat22_input_driver input decode output1 driver rail18 rail10 earth
R500 input earth 2.2Meg
C500 input q500_bias 47n
R501 rail10 q500_bias 1Meg
R502 q500_bias q500_base 22k
C501 q500_base earth 27p
Q500 q500_collector q500_base q500_emitter BC547C
R503 rail18 q500_collector 22k
Q501 buffer q500_collector rail18 BC557B
C502 q500_collector buffer 27p
R504 buffer q500_emitter 82
R505 q500_emitter earth 3.3k
R506 buffer lpf_a 2.74k
C503 lpf_a earth 1500p
R507 lpf_a lpf_b 12.1k
C504 lpf_b earth 220p
R508 lpf_b q502_base 100
Q502 earth q502_base lpf_inverting BC557B
R509 rail18 lpf_inverting 6.8k
R510 lpf_inverting lpf_c 4.75k
R511 lpf_c lpf_d 4.22k
R512 lpf_d q503_base 100
Q503 rail18 q503_base lpf_out BC547C
C505 lpf_c lpf_out 2700p
C506 lpf_d earth 390p
R513 lpf_out earth 5.6k
R520 lpf_out q521_base 4.75k
R521 rail10 q520_base 68k
R522 q520_base earth 10k
Q520 q521_base q520_base q520_emitter BC547C
R523 q520_emitter earth 3.40k
R524 decode earth 47k
C520 q520_base decode 10u
Q521 q521_collector q521_base driver BC547C
R525 rail18 q521_collector 6.8k
Q522 driver q521_collector rail18 BC557B
C521 q521_collector driver 27p
R526 driver earth 1k
C522 driver output1 10u
R527 output1 earth 47k
.ends cat22_input_driver
