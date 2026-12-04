* ADC 441, zones C13-G9. The 10 V rail develops under card load through R609.
.subckt cat22_stabilizer host24 rail18 rail10 rail91 rail38 rail32 earth chassis
R600 host24 pass_collector 1.8
R601 host24 rail18 1.8k
Q600 pass_collector pass_base rail18 TIP31
D600 host24 limiter_diode 1S920
D601 limiter_diode limiter_base 1S920
D602 rail18 pass_collector 1N914
Q601 pass_base limiter_base pass_collector 2N3702
R602 pass_collector limiter_base 2.7k
R603 limiter_base error_collector 1k
Q602 error_collector error_base error_emitter BC167
R605 rail18 error_base 5.49k
R606 error_base thermal_diode 10k
C600 error_base thermal_diode 10u
D603 thermal_diode earth 1N4148
C601 rail18 error_emitter 10u
C602 rail18 earth 10u
R607 error_emitter zener_return 100
DZD600 zener_return rail18 BZY88C6V8_SELECTED
R608 zener_return earth 4.7k
R609 rail18 rail10 18k
C603 rail10 earth 10u
R610 rail18 rail91 1k
DZD601 earth rail91 BZY88C9V1
R611 rail91 rail32 3.3k
R612 rail91 rail38 1k
Q603 earth rail32 rail38 2N4058
R613 rail32 earth 1.8k
R614 earth chassis 470
.ends cat22_stabilizer
