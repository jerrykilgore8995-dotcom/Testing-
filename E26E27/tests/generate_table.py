from vca_reference import *
import time
nI=65;nC=76;imax=.0012; cMin=-.75; cMax=3.
ii=np.linspace(-imax,imax,nI);cc=np.linspace(cMin,cMax,nC)
tab=np.zeros((nC,nI,2))
start=time.monotonic()
x=solve(initial())
for j,ec in sorted(enumerate(cc),key=lambda p:abs(p[1])):
    x=solve(x,ec)
    for direction in [1,-1]:
        y=x
        for k in range(nI//2,nI if direction==1 else -1,direction):
            y=solve(y,ec,ii[k]);v,cur=op(y,ec,ii[k],report=True)
            tab[j,k]=[v['IN'],cur['OUT']]
    if j%10==0:print('row',j,'elapsed',round(time.monotonic()-start,2),flush=True)
out=Path(__file__).resolve().parents[1]/'src'/'vca_table.hpp'
with out.open('w') as f:
    f.write('// GENERATED FROM PROVISIONAL 202C DC MNA, NOT HARDWARE.\n#pragma once\nnamespace e26e27 {\n')
    f.write(f'inline constexpr int ni={nI}, nc={nC};\ninline constexpr double imax={imax}, cmin={cMin}, cmax={cMax};\n')
    f.write('inline constexpr float vcaTable[nc][ni][2]={\n')
    for row in tab:
        f.write(' {'+', '.join('{%.9ef,%.9ef}'%tuple(a) for a in row)+'},\n')
    f.write('};\n}\n')
np.savez(Path(__file__).resolve().parents[1]/'documentation'/'provisional_dc_table.npz',i=ii,ec=cc,values=tab)
print('generated in',time.monotonic()-start,flush=True)
