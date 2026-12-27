"""Alternative 1N5231B reverse model fitted to MCC figure 1, NOT compressor data.
MCC 1N5221B...1N5267B Rev B, 2012-08-23, page 3.
Approximate raster readings from the 5.1 V curve at 0.01...20mA.
"""
import numpy as np
from scipy.optimize import least_squares,brentq
I=np.array([1e-5,2e-5,5e-5,1e-4,2e-4,5e-4,1e-3,2e-3,5e-3,1e-2,2e-2])
# graph pixel x: 1V 191, 16V 1030
X=np.array([344,355,369,379,389,403,413,416,418,419,421])
V=1+(X-191)*15/(1030-191)
# Parallel breakdown mechanisms plus ohmic resistance; exponential branches
# written with reference 10uA and 1mA to avoid tiny saturation constants.
def iv(v,p):
 a,u,b,w,r=p
 return 1e-5*np.exp(np.clip((v-u)/a,-90,50))+1e-3*np.exp(np.clip((v-w)/b,-90,50))
def inverse(i,p):
 return brentq(lambda v:iv(v,p)-i,0,6)+p[4]*i
def residual(p):return (np.array([inverse(i,p) for i in I])-V)
p=least_squares(residual,[.27,3.74,.045,5.02,1.],bounds=([.05,3.,.01,4.7,0],[.6,4.5,.4,5.4,17])).x
print('model',p,'error V',np.sqrt(np.mean(residual(p)**2)))
print('current in uA, MCC curve V, fitted V, Diodes Inc V')
for i,v in zip(I,V): print(i*1e6,round(v,4),round(inverse(i,p),4),round(2.62+.025852*3*np.log1p(i/8.08e-15)+13.1*i,4))
