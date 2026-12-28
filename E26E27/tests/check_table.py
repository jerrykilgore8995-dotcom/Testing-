from vca_reference import *
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import map_coordinates
rng=np.random.default_rng(123)
p=Path(__file__).resolve().parents[1]/'documentation'
data=np.load(p/'provisional_dc_table.npz')
ii,cc,t=data['i'],data['ec'],data['values']
lin=RegularGridInterpolator((cc,ii),t[:,:,1])
def cb(a,b,c,d,f):return b+.5*f*(c-a+f*(2*a-5*b+4*c-d+f*(3*(b-c)+d-a)))
def cub(ec,i):
    x=(i-ii[0])/(ii[1]-ii[0]);y=(ec-cc[0])/(cc[1]-cc[0])
    a,b=int(x),int(y);u,v=x-a,y-b
    def get(j,k):return t[np.clip(j,0,len(cc)-1),np.clip(k,0,len(ii)-1),1]
    def row(j):return cb(*(get(j,k) for k in range(a-1,a+3)),u)
    return cb(*(row(j) for j in range(b-1,b+3)),v)
x=solve(initial());out=[]
for _ in range(100):
    # normal range, below saturation; absolute current error plus relative normalized
    ec=rng.uniform(-.45,1.5);i=rng.uniform(-.0006,.0006)
    x=solve(x,ec,i);ref=op(x,ec,i,report=True)[1]['OUT']
    out.append([ec,i,ref,cub(ec,i),float(lin([[ec,i]])[0]),i*10**(-ec)])
a=np.array(out)
with (p/'table_validation.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['ec_V','input_A','exact_provisional_DC_A','bicubic_A','bilinear_A','ideal_reduced_A']);w.writerows(out)
for col,name in [(3,'bicubic'),(4,'bilinear'),(5,'ideal reduced')]:
    e=a[:,col]-a[:,2]
    print(name,'normalized RMS error %',100*np.linalg.norm(e)/np.linalg.norm(a[:,2]),'max absolute uA',1e6*max(abs(e)))
