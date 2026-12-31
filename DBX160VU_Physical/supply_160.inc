* Original center-tapped secondary, full wave rectification, pass transistor regulators.
* Transformer 110083 secondary/winding R not characterized; 18Vrms / half, 2 ohm half placeholders.
* DC values establish energized operating point; transient uses phase-opposed 60Hz.
.param R16SEL=38.24k SECPEAK=25.456 SECR=2
VSEC1 S1 0 DC {SECPEAK} SIN(0 {SECPEAK} 60 0 0 90)
VSEC2 S2 0 DC {-SECPEAK} SIN(0 {SECPEAK} 60 0 0 270)
RS1 S1 SECA {SECR}
RS2 S2 SECB {SECR}
R1 SECB LAMPFEED 100
RLAMPS LAMPFEED SECA 600
D1 SECA VP24 DRECT
D2 SECB VP24 DRECT
D3 VN24 SECA DRECT
D4 VN24 SECB DRECT
XC2 VP24 0 CAP_PHYS C=470u ESR={CAP_ESR_ELEC}
XC3 0 VN24 CAP_PHYS C=470u ESR={CAP_ESR_ELEC}
* Positive 723 regulator with original external pass pair.
R12 VP24 PBASE 1k
R13 VP24 E5 22
R17 VP24 E6 22
Q5 VP PBASE E5 BC361
Q6 VP PBASE E6 BC361
R14 VP FB723 4.99k
R16 VP FB723 {R16SEL}
R15 FB723 0 4.02k
* LM723 internal reference, finite error amplifier and current-sink output candidate.
* Period regulator die parameters and 1N3608 reference diode unknown; not full vendor macro.
V723REF REF723 0 7.15
R9 REF723 REF723F 2.2k
XC5 REF723F 0 CAP_PHYS C=22u ESR={CAP_ESR_TANT}
G723 0 ERR723 REF723F FB723 .001
R723 ERR723 0 10meg
C723 ERR723 0 100n
C6 ERR723 FB723 560p
BCL723 ERR723 0 I={.01*(max(0,v(ERR723)-2)+min(0,v(ERR723)))}
BSINK PBASE 0 I={max(0,min(.03,.015*v(ERR723)))}
IQ723 VP24 0 2.3m
* Negative tracking regulator: LM301 + Q3 selected reverse junction level shifter,
* two PNP pass devices and Q4 current limiting. R7 is the current sense resistor.
R4 VN24 NBASE 3.3k
XQ3 OA1DRV NBASE AVALANCHE BVSEL=6.8
Q1 VN24 NBASE E1 BC361
Q2 VN24 NBASE E2 BC361
R2 E1 NPRE 22
R3 E2 NPRE 22
R5 VN24 LIMB 39k
R6 LIMB NPRE 470
Q4 NBASE LIMB VN B263
R7 NPRE VN 4.7
R8 0 OA1P 1k
R18 VP TRACKREF 10k
R19 TRACKREF VN 10k
XOA1 OA1P TRACKREF VP VN OA1DRV OA1C1 OA1C8 LM301_BOARD
C4 OA1C1 OA1C8 33p
D5 VN 0 DRECT
XC7 VP 0 CAP_PHYS C=22u ESR={CAP_ESR_TANT}
XC8 0 VN CAP_PHYS C=22u ESR={CAP_ESR_TANT}
