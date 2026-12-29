"""Reproduce v0.19's 4x local FET rate conversion coefficients.
These are DSP interpolation/anti-image filters, not electronic component
fits. The actual physical cell is evaluated at every interpolated substep.
Python 3, numpy/scipy. Interpolation design uses 24 kHz passband and a
ridge penalty to constrain out-of-band gain. DC gain constrained exactly.
"""
import numpy as np
from scipy.signal import remez, minimum_phase, freqz
fs = 176400
os = 4
n = 21
h = remez(n, [0, 25000, 145000, fs*os/2], [1, 0], weight=[1,20], fs=fs*os)
h = minimum_phase(h, half=False)
h /= h.sum()
w = np.linspace(0, np.pi, 2049)
wp = w[w <= 2*np.pi*24000/fs]
nt = 8
A = np.exp(-1j*wp[:,None]*np.arange(nt))
AA = np.concatenate([A.real,A.imag])
q = AA.T@AA+1e-5*np.eye(nt)
v = np.linalg.solve(q,np.ones(nt))
interp = []
for i in range(1,os+1):
    frac = (os-i)/os
    if frac == 0:
        u = np.zeros(nt); u[0] = 1
    else:
        desired = np.exp(-1j*wp*frac)
        dd = np.concatenate([desired.real,desired.imag])
        u = np.linalg.solve(q, AA.T@dd)
        u += v*(1-u.sum())/v.sum()
    interp.append(u)
fmt = lambda x: ','.join(format(z,'.17g') for z in x)
print('fir = { '+fmt(h)+' }')
print('interp = { '+','.join('{'+fmt(a)+'}' for a in interp)+' }')
f,g=freqz(h,worN=8192,fs=fs*os)
s=20*np.log10(np.maximum(1e-15,np.abs(g)))
print('passband ripple dB:',np.ptp(s[f<20000]))
print('stopband above 155k dB:',max(s[f>155000]))
print('linear DC delay (4x core samples):',np.dot(h,np.arange(n))/os)
