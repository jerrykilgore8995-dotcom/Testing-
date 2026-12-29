from sweep import *
base=dict(fb=.48,drive=.26)
configs=[dict(base,sense=sense,slope=slope) for sense,slope in [(0,.1425),(.5,.167),(1.,.21)]]
execute([(cfg,f,dbu) for cfg,(f,dbu) in itertools.product(configs,[(1000,4),(1000,12),(1000,18),(5000,4),(5000,18),(100,18)])],'detector_feedback.csv')
# Overshoot and settling: step +4 -> +12 -> +4, same source sine.
# Infer instantaneous small signal gain from SPICE gate DC derivative.
def transient(cfg):
    f=1000; a=.775*np.sqrt(2)*10**(4/20);b=.775*np.sqrt(2)*10**(12/20)
    net=make_net(f,a,**cfg).replace(f'VIN in 0 SIN(0 {a} {f})',f'BINPUT in 0 V=({a}+({b}-{a})*(u(time-.2)-u(time-.4)))*sin(2*pi*1000*time)')
    d=run(net,'tran 5u 0.8 0 2.5u\nwrdata $OUT v(in) v(out) v(ctl) v(d) v(drv)')
    t=np.arange(0,.8,.0001);gate=np.interp(t,d[:,0],d[:,3]);fb=cfg['fb']
    z=run(f"""VIN drv 0 0
RSER drv d 1k
VCTRL ctl 0 -1.27
EGF gb 0 VALUE={{V(ctl)+{fb}*V(d)}}
RG gb g 10k
JF d g 0 J5457
""",'dc VIN -.001 .001 .002 VCTRL -1.27 -.76 .0005\nwrdata $OUT v(ctl) v(d)')
    bs=z[0::2,1];gg=-20*np.log10((z[1::2,2]-z[0::2,2])/.002);gr=np.interp(gate,bs,gg)
    lo=np.mean(gr[(t>.18)&(t<.199)]);hi=np.mean(gr[(t>.38)&(t<.399)])
    up=t[(t>=.2)&(t<.4)&(gr>=lo+.9*(hi-lo))][0]-.2
    down=t[(t>=.4)&(gr<=lo+.1*(hi-lo))][0]-.4
    return dict(fb=fb,drive=cfg['drive'],sense=cfg.get('sense',0),slope=cfg.get('slope',.1425),attack_R=cfg.get('att',3300),release_R=cfg.get('release',1e6),initial_gr=lo,sustained_gr=hi,attack90_ms=up*1000,release90_ms=down*1000)
extra=[dict(base,att=att,release=rel) for att,rel in [(2200,680e3),(680,470e3),(10000,1e6)]]
with ThreadPoolExecutor(max_workers=4) as pool:
    rows=list(pool.map(transient,configs+extra))
save('transient_steps.csv',rows)
