from sweep import *
# The modified shelf uses a matched inverse for the FET residual.
# R1 adds ~6 dB HF pre-emphasis. At 6.8k, asymptote +7.86 dB.
configs=[
 dict(fb=.46,drive=.14),                # warmth/reference
 dict(fb=.48,drive=.26),                # blend of even and odd
 dict(fb=.49,drive=.26),                # mainly odd driven
 dict(fb=.50,drive=.26),                # symmetrical odd
 dict(fb=.48,drive=.20,preR=6800),      # lower mid drive, stronger treble
 dict(fb=.485,drive=.23,preR=6800),     # proposed aggressive EQ
]
jobs=[]
# 4, +12, +18 on highs; 50/100/200 to confirm bass preservation
for cfg in configs:
    for f,dbu in [(50,18),(100,18),(200,18),(500,4),(1000,4),(1000,12),(1000,18),(2000,4),(2000,18),(5000,4),(5000,12),(5000,18),(10000,18)]:
        jobs.append((cfg,f,dbu))
execute(jobs,'shortlist_tones.csv')
execute([(cfg,1000,4,True) for cfg in configs],'shortlist_imd.csv')
# Time-constant modulation experiment, separate from tuning.
# User asked for attack/release & dynamic effects: at equal gate CV mapping, 
# see how fast peak timing affects spectral balance.
timing=[dict(fb=.48,drive=.26,att=att,release=rel) for att,rel in [(3300,1e6),(2200,680e3),(680,470e3),(10000,1e6)]]
execute([(cfg,1000,dbu) for cfg,dbu in itertools.product(timing,[4,12,18])],'timing_sweep.csv')
