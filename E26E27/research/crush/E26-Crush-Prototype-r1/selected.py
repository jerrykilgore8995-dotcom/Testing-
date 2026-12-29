from dynamic import *
DRIVE=.14;FB=.46
def selected_net(f,amp,blend=1,signal=None):
 net=core_dynamic(f,amp,FB,2,DRIVE,signal)
 net=net.replace('BRECT rect 0 V=abs(V(band))','CSCHP band sc 82n\nRSCHP sc 0 10k\nBRECT rect 0 V=abs(V(sc))').replace('+0.14*max','+0.1425*max')
 net=net.replace('EOUT out 0 t 0 1.22','EOUT wet 0 t 0 1.22\nBOUT out 0 V=V(in)+'+str(blend)+'*(V(wet)-V(in))')
 return net
def measure(f,dbu,blend=1):
 amp=.775*np.sqrt(2)*10**(dbu/20);step=1/f/160;cycles=20;start=np.ceil(max(.25,15/f)*f)/f;end=start+(cycles+1)/f
 d=run(selected_net(f,amp,blend),f'tran {step:.12g} {end:.12g} {start-1/f:.12g} {step/2:.12g}\nwrdata $OUT v(in) v(out) v(d) v(drv) v(ctl) v(env)')
 t=start+np.arange(cycles*160)/160/f
 a=np.array([np.interp(t,d[:,0],d[:,k]) for k in range(1,7)])
 sp=np.abs(np.fft.rfft(a[1]-a[1].mean()));fund=sp[cycles];k=sp[2*cycles:21*cycles:cycles]/fund
 def mag(y):return abs(np.fft.rfft(y-y.mean())[cycles])
 row=dict(hz=f,dbu=dbu,blend=blend,gain_db=20*np.log10(fund/mag(a[0])),fet_gr_db=-20*np.log10(mag(a[2])/mag(a[3])),thd_20k_pct=100*np.linalg.norm(k[:max(0,min(19,int(20000/f)-1))]),gate_cv_min=a[4].min(),gate_cv_max=a[4].max(),envelope_mean=a[5].mean(),dry_null_peak=float(np.max(abs(a[1]-a[0]))) if blend==0 else '')
 for i,h in enumerate(k,2):row[f'K{i}_rel_dB']=20*np.log10(max(h,1e-20)) if i*f<=20000 else ''
 return row
def transient():
 # 1k sine from +4 to +12 dBu and back; phase continuous.
 a=.775*np.sqrt(2)*10**(4/20);b=.775*np.sqrt(2)*10**(12/20)
 net=selected_net(1000,a).replace(f'VIN in 0 SIN(0 {a} 1000)',f'BINPUT in 0 V=({a}+({b}-{a})*(u(time-.2)-u(time-.4)))*sin(2*pi*1000*time)')
 d=run(net,'tran 5u 0.8 0 2.5u\nwrdata $OUT v(in) v(out) v(d) v(drv) v(ctl) v(env)')
 # infer physical small-signal FET GR from measured gate voltage, using the specified device model.
 t=np.arange(0,.800,1e-4);gate=np.interp(t,d[:,0],d[:,5])
 # actual calibration via DC divider for each gate voltage
 z=run(f'''VIN drv 0 0
RSER drv d 1k
VCTRL ctl 0 -1.27
EGF gb 0 VALUE={{V(ctl)+{FB}*V(d)}}
RG gb g 10k
JF d g 0 J5457
''','dc VIN -.001 .001 .002 VCTRL -1.27 -.76 .0005\nwrdata $OUT v(ctl) v(d)')
 bs=z[0::2,1];gg=-20*np.log10((z[1::2,2]-z[0::2,2])/.002);gr=np.interp(gate,bs,gg)
 base=np.mean(gr[(t>.18)&(t<.199)]);hi=np.mean(gr[(t>.38)&(t<.399)])
 up=t[(t>=.2)&(gr>=base+.9*(hi-base))][0]-.2
 down=t[(t>=.4)&(gr<=base+.1*(hi-base))][0]-.4
 print('small-signal GR from control',base,hi,'attack90 ms',up*1000,'release90 ms',down*1000,flush=True)
 rows=[dict(time_ms=x*1000,gate_v=y,estimated_FET_GR_dB=v) for x,y,v in zip(t,gate,gr)]
 save(rows,'timing.csv')
if __name__=='__main__':
 jobs=list(itertools.product((50,100,200,500,1000,2000,5000,10000),(-8,4,12,18),(1,)))
 jobs += [(1000,4,0),(1000,4,.25),(1000,4,.5),(1000,4,.75),(5000,18,0),(5000,18,.5)]
 with ThreadPoolExecutor(max_workers=8) as pool:results=list(pool.map(lambda x:measure(*x),jobs))
 save(results,'selected.csv')
 transient()
