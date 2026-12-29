from probe import *
from collections import defaultdict
def core_dynamic(f=1000,amp=1.737,fb=.4,hp=2,drive=.06,signal=None,cv=False):
    net=circuit(f,amp,drive,fb,-1.27,1000,hp,True,signal)
    control='''BRECT rect 0 V=abs(V(band))
SPEAK rect ra rect env SPEAKMOD
RATT ra env 3.3k
CENV env 0 100n
RREL env 0 1meg
.model SPEAKMOD SW(RON=10 ROFF=1e12 VT=0 VH=1e-5)
BCTRL ctl 0 V=min(-0.771515613,max(-1.27,-1.27+0.14*max(V(env)-0.1,0)))
'''
    return net.replace('VCTRL ctl 0 -1.27\n',control)
def dynamic_tone(f,dbu,fb=.4,hp=2,drive=.06):
 amp=.775*np.sqrt(2)*10**(dbu/20)
 step=1/f/128;start=max(.25,15/f);cycles=20
 start=np.ceil(start*f)/f;end=start+(cycles+1)/f
 d=run(core_dynamic(f,amp,fb,hp,drive),f'tran {step:.12g} {end:.12g} {start-1/f:.12g} {step/2:.12g}\nwrdata $OUT v(in) v(out) v(d) v(drv) v(ctl) v(env)')
 t=start+np.arange(cycles*128)/128/f
 dat=np.array([np.interp(t,d[:,0],d[:,k]) for k in range(1,7)])
 sp=np.abs(np.fft.rfft(dat[1]-dat[1].mean()));fund=sp[cycles];k=sp[2*cycles:21*cycles:cycles]/fund
 def mag(y):return abs(np.fft.rfft(y-y.mean())[cycles])
 return dict(hz=f,dbu=dbu,feedback=fb,hp=hp,drive=drive,gain_db=20*np.log10(fund/mag(dat[0])),fet_gr_db=-20*np.log10(mag(dat[2])/mag(dat[3])),thd_pct=100*np.linalg.norm(k[:max(0,min(19,int(20000/f)-1))]),k2_db=20*np.log10(max(k[0],1e-20)),k3_db=20*np.log10(max(k[1],1e-20)),gate_cv_min=dat[4].min(),gate_cv_max=dat[4].max(),envelope_mean=dat[5].mean())
def imd(hp,fb,gr):
 b=calib(1000,.06,fb)[1 if gr==3 else 2]
 a1=.775*np.sqrt(2)*10**(12/20);a2=.775*np.sqrt(2)*10**(4/20)
 sig=f'0\nBINPUT sig 0 V={a1}*sin(2*pi*60*time)+{a2}*sin(2*pi*1000*time)'
 # replace base input with actual sum to in. 
 net=circuit(1000,a2,.06,fb,b,1000,hp,True).replace(f'VIN in 0 SIN(0 {a2} 1000)',f'BINPUT in 0 V={a1}*sin(2*pi*60*time)+{a2}*sin(2*pi*1000*time)')
 fs=128000.;dur=.1;start=.05
 d=run(net,f'tran {1/fs} {start+dur+.001} {start-.001} {1/fs/2}\nwrdata $OUT v(in) v(out) v(d) v(drv)')
 t=start+np.arange(int(fs*dur))/fs
 x=np.interp(t,d[:,0],d[:,1]);y=np.interp(t,d[:,0],d[:,2])
 a=np.abs(np.fft.rfft(x-x.mean()));s=np.abs(np.fft.rfft(y-y.mean()))
 mag=lambda hz:s[round(hz*dur)]
 return dict(hp=hp,feedback=fb,gr_target=gr,bass_gain_db=20*np.log10(mag(60)/a[6]),mid_gain_db=20*np.log10(mag(1000)/a[100]),imd_60_sidebands_pct=100*np.hypot(mag(940),mag(1060))/mag(1000),imd_120_sidebands_pct=100*np.hypot(mag(880),mag(1120))/mag(1000),bass_k2_pct=100*mag(120)/mag(60),bass_k3_pct=100*mag(180)/mag(60))
if __name__=='__main__':
 jobs=list(itertools.product((50,100,200,500,1000,2000,5000,10000),(-8,4,12,18),(.4,), (2,)))
 with ThreadPoolExecutor(max_workers=8) as pool:results=list(pool.map(lambda x:dynamic_tone(*x),jobs))
 save(results,'dynamic.csv')
 jobs=list(itertools.product((1,2),(.35,.4),(3,6)))
 with ThreadPoolExecutor(max_workers=8) as pool:results=list(pool.map(lambda x:imd(*x),jobs))
 save(results,'imd.csv')
