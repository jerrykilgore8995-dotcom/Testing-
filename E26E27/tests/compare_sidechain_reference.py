"""Compare independently solved vendor reference with compiled runtime probe."""
import argparse,csv
import numpy as np
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--ref',type=Path,required=True);p.add_argument('--runtime',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
a.out.mkdir(exist_ok=True,parents=True)
data={}
for line in a.runtime.read_text().splitlines():
    k,*v=line.split(',');data.setdefault(k,[]).append([float(x) for x in v])
data={k:np.array(v) for k,v in data.items()}
def write(name,head,rows):
    with (a.out/(name+'_v11.csv')).open('w') as f:
        w=csv.writer(f);w.writerow(head);w.writerows(rows)
rows=[]
for r in range(4):
    for ra in (820,82000,270000):
        for cv in (0.,.5,1.5):
            d=np.loadtxt(a.ref/f'loaded_{r}_{ra}_{cv}.dat',skiprows=1)
            rt=data['DC'];rt=rt[(rt[:,0]==r)&(rt[:,1]==ra)&(rt[:,2]==cv)]
            ref=np.interp(rt[:,3],d[:,0],d[:,2]);err=rt[:,4]-ref;valid=(np.abs(ref)>50e-9)&(np.abs(rt[:,3])<=.8)
            if np.any(valid): p95=np.percentile(np.abs(err[valid]/ref[valid]),95)*100
            else:p95=float('nan')
            rows.append((r,ra,cv,float(p95),np.max(abs(err))*1e6))
write('sidechain_dc_comparison',['ratio_idx','attack_ohms','time_abs_V','p95_relative_error_pct_active_le_0p8V','max_abs_error_uA_full_grid'],rows)
rows=[]
for r,f,re,im,avg,peak in data['AC']:
    d=np.loadtxt(a.ref/f'tran_{r:.0f}_{f:.0f}.dat',skiprows=1)
    t=np.linspace(4/f,8/f,16385);y=-np.interp(t,d[:,0],d[:,4]);i=np.interp(t,d[:,0],d[:,6])
    h=2*np.trapezoid(y*np.exp(-4j*np.pi*f*t),t)/(t[-1]-t[0]);hr=re+1j*im
    refavg=np.trapezoid(i,t)/(t[-1]-t[0]);refpeak=max(i)
    rows.append((int(r),int(f),abs(h),abs(hr),np.angle(h,deg=True),np.angle(hr,deg=True),abs(hr/h-1)*100,refavg*1e6,avg*1e6,(avg/refavg-1)*100,refpeak*1e6,peak*1e6,(peak/refpeak-1)*100))
write('sidechain_transient_comparison',['ratio_idx','input_Hz','spice_2f_V','runtime_2f_V','spice_2f_phase_deg','runtime_2f_phase_deg','complex_error_pct','spice_mean_charge_uA','runtime_mean_charge_uA','mean_error_pct','spice_peak_uA','runtime_peak_uA','peak_error_pct'],rows)
rows=[]
for th in (-15.,0.,15.):
    for mk in (0.,7.5,15.):
        f=a.ref/f'control_dc_{th}_{mk}.dat'
        if not f.exists():rows.append((th,mk,'SPICE_NO_CONVERGENCE','','',''));continue
        d=np.loadtxt(f,skiprows=1);rt=data['CTRLDC'];rt=rt[(rt[:,0]==th)&(rt[:,1]==mk)]
        y=np.stack([np.interp(-rt[:,2],d[:,0],d[:,j]) for j in (1,3,5)],axis=1)
        err=np.max(abs(y-rt[:,3:]),axis=0)
        rows.append((th,mk,'OK',*(err*1000)))
write('control_dc_comparison',['threshold_dB','makeup_dB','reference_status','max_buffer_error_mV','max_main_error_mV','max_side_error_mV'],rows)
rows=[]
for f,*v in data['CTRLAC']:
    d=np.loadtxt(a.ref/'control_ac.dat',skiprows=1)
    m=np.array([np.interp(np.log(f),np.log(d[:,0]),d[:,j])+1j*np.interp(np.log(f),np.log(d[:,0]),d[:,j+1]) for j in (1,5,9)])
    h=-np.array(v[::2])-1j*np.array(v[1::2])
    for name,a1,b1 in zip(('buffer','main','side'),m,h):
        rows.append((f,name,abs(a1),abs(b1),np.angle(a1,deg=True),np.angle(b1,deg=True),100*abs(b1/a1-1)))
write('control_ac_comparison',['frequency_Hz','node','spice_gain','runtime_gain','spice_phase_deg','runtime_phase_deg','complex_error_pct'],rows)
rows=[]
for amp,f,re,im,avg,peak in data.get('EXTRA',[]):
    d=np.loadtxt(a.ref/f'extra_2_{f:.0f}_{amp}.dat',skiprows=1)
    t=np.linspace(4/f,8/f,16385);y=-np.interp(t,d[:,0],d[:,4]);i=np.interp(t,d[:,0],d[:,6])
    h=2*np.trapezoid(y*np.exp(-4j*np.pi*f*t),t)/(t[-1]-t[0]);hr=re+1j*im;refavg=np.trapezoid(i,t)/(t[-1]-t[0]);refpeak=max(i)
    rows.append((amp,int(f),'FIT' if amp in (.35,.5) else 'HOLDOUT',abs(hr/h-1)*100,refavg*1e6,avg*1e6,(avg/refavg-1)*100 if refavg>5e-8 else '',refpeak*1e6,peak*1e6,(peak/refpeak-1)*100 if refpeak>5e-8 else ''))
write('sidechain_ratio10_extra',['input_V_peak','input_Hz','fit_or_holdout','complex_error_pct','spice_mean_charge_uA','runtime_mean_charge_uA','mean_error_pct_if_conducting','spice_peak_uA','runtime_peak_uA','peak_error_pct_if_conducting'],rows)
