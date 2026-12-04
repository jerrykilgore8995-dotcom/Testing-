* 1S920 fit to Fairchild 1978 Diode Data Book, 3-86 and D1 (4-3).
* Forward voltage fit, 10 uA through 200 mA at 25 C.
* Cjo and grading fit the typical reverse capacitance curve.
* TT uses the stored-charge maximum (12 nC at 10 mA) as an upper bound.
.model 1S920 D(IS=4.70n N=2.034 RS=0.2747 CJO=1.65p VJ=0.8 M=0.13
+ BV=50 IBV=100n TT=1.2u TNOM=25)
