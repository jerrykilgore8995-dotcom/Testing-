import numpy as np
from pathlib import Path
from scipy.optimize import least_squares
from scipy.signal import lfilter
from scipy.special import lambertw
import argparse
p=argparse.ArgumentParser();p.add_argument('--ref',required=True,type=Path);r=p.parse_args().ref;dc=np.loadtxt(r/'rect_dc_2.dat',skiprows=1)
dt=1/352800.;n=7056;t=np.arange(n)*dt
cases=[]
for f in (1000,5000,10000,20000):
 for a in (.25,.35,.5):
  d=np.loadtxt(r/(f'tran_2_{f}.dat' if a==.25 else f'extra_2_{f}_{a}.dat'),skiprows=1)
  ts=(7+(t*f%1))/f;y=-np.interp(ts,d[:,0],d[:,4]);i=np.interp(ts,d[:,0],d[:,6])
  x=a*np.sin(2*np.pi*f*t);x[1::2]=(5*np.roll(x,-1)[1::2]+15*np.roll(x,1)[1::2]-5*np.roll(x,3)[1::2]+np.roll(x,5)[1::2])/16
  cases.append((f,a,x,y,i))
def low(x,tau):
 e=np.exp(-dt/tau);b=1-e;r=1-tau*b/dt
 return lfilter([r,b-r],[1,-e],x)
def filt(x,t1,t2,z):
 # exact FOH cascade: update second state from first state and piecewise linear input
 e1=np.exp(-dt/t1);e2=np.exp(-dt/t2)
 if abs(t1-t2)<1e-3*max(t1,t2):
  t=.5*(t1+t2);e1=e2=np.exp(-dt/t);c12=dt/t*e1;r2=1-2*t*(1-e1)/dt+e1
 else:
  c12=t1/(t1-t2)*(e1-e2);r2=1-(t1*t1*(1-e1)-t2*t2*(1-e2))/((t1-t2)*dt)
 b2=1-e2-c12;y1=low(x,t1)
 y2=lfilter([1],[1,-e2],r2*x+np.roll((b2-r2)*x+c12*y1,1))
 return y2+z/t2*(y1-y2)
def calc(p,x):
 p=p*1e-6
 # two-pole prefilter with numerator zero, followed by exact nonlinear transfer.
 u=filt(x,p[0],p[1],p[2])
 y=-np.interp(u,dc[:,0],dc[:,4]);return filt(y,p[3],p[4],p[5])
def residual(p):
 out=[]
 for f,a,x,y,i in cases:
  yp=calc(p,x);q=slice(n//2,None,4)
  err=(yp[q]-y[q])/max(.25,np.ptp(y));out.extend(err[::8])
  vv=.04531535;R=82000.568;Is=2.52e-9
  calcI=vv/R*lambertw(R*Is/vv*np.exp(np.clip((yp[q]-.535+R*Is)/vv,-700,700))).real-Is
  if np.mean(i[q])>2e-7:
   out.append((6 if f==20000 and a==.25 else 2)*(np.mean(calcI)/np.mean(i[q])-1));out.append((2 if f==20000 and a==.25 else 1)*(np.max(calcI)/np.max(i[q])-1))
  out.append(3*(np.mean(yp[q])-np.mean(y[q]))/max(.25,np.ptp(y)))
 return out
p=least_squares(residual,[2.2,1.3,.2,.7,11.9,8.6],bounds=([.01,.01,0,.01,.01,0],[30,30,30,30,30,30]),max_nfev=100).x
print(p)
for f,a,x,y,i in cases:
 yp=calc(p,x);q=slice(n//2,None);vv=.04531535;R=82000.568;Is=2.52e-9
 ci=vv/R*lambertw(R*Is/vv*np.exp(np.clip((yp[q]-.535+R*Is)/vv,-700,700))).real-Is
 hh=np.mean(yp[q]*np.exp(-4j*np.pi*f*t[q]));h=np.mean(y[q]*np.exp(-4j*np.pi*f*t[q]))
 print(f,a,'Ierr',round((np.mean(ci)/np.mean(i[q])-1)*100,2),'peak',round((np.max(ci)/np.max(i[q])-1)*100,2),'complexerr',round(abs(hh/h-1)*100,2),'rmse',round(np.sqrt(np.mean((yp[q]-y[q])**2))/np.ptp(y)*100,2))
