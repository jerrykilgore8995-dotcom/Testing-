from pathlib import Path
import urllib.request,zipfile,io,re,subprocess,json,math,concurrent.futures,hashlib
import numpy as np
root=Path.cwd(); out=root/'audit202c';out.mkdir(exist_ok=True)
def download(url):
    return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'202C bench'}),timeout=45).read()
def model(src,name,alias):
    m=re.search(r'(?im)^\s*\.model\s+'+re.escape(name)+r'\s+[^\r\n]+(?:\r?\n\s*\+[^\r\n]+)*',src)
    if not m:raise ValueError('missing model '+name)
    s=m.group().strip()
    s=re.sub(r'(?i)\b(?:mfg|Vceo|Icrating)\s*=\s*[^\s)]+','',s)
    return re.sub(r'(?i)(\.model\s+)'+re.escape(name)+r'\b',r'\g<1>'+alias,s,count=1)
bjt=download('https://raw.githubusercontent.com/kicad-spice-library/KiCad-Spice-Library/master/Models/Transistor/BJT/BJT.lib').decode('latin1')
archive=download('https://thatcorp.com/wp-content/uploads/2020/11/THATMacroModels-Rev05.zip')
with zipfile.ZipFile(io.BytesIO(archive)) as z: that=z.read('300 Series_Macro_01.lib').decode('latin1')
# Extract same archived source models as Vendor-models.md and prepare_models.py.
models='\n'.join([model(bjt,'BC550C','DBX142081'),model(bjt,'BC560C','DBX142091'),model(that,'QNPN_THAT_NS','DBX142151'),model(that,'QPNP_THAT_NS','DBX142161'),'.MODEL DBX142311 NJF(VTO=-691m BETA=787u LAMBDA=4.46m CGD=2.50p CGS=2.50p PB=11.3 IS=30.7f)','.MODEL DBX140031 D(Is=0.1p Rs=16 CJO=2p Tt=12n Bv=100 Ibv=0.1p)'])
(out/'models.local').write_text(models+'\n')
print('MODEL_SHA256',hashlib.sha256(models.encode()).hexdigest(),flush=True)
net=root/'E26E27/netlists/dbx202c.cir'
nettext=net.read_text()
assert len(re.findall(r'^QA[1-6][AB] ',nettext,re.M))==12
for line in re.findall(r'^QA[1-6][AB] .+$',nettext,re.M):assert len(line.split())==5
ref=(root/'E26E27/netlists/reference/e26.cir').read_text()
params={k:re.search(r'^XA'+str(i)+r' .*?DBX202C (.*)$',ref,re.M).group(1) for k,i in [('audio',1),('side',2)]}
def deck(kind,ec=0,amp=0,freq=1000,acport='input',rail=15,bias=0,source=None):
    sym='RSYM SYM 0 1.5meg\nXA IN OUT EC SYM VP VN 0 DBX202C ' if kind=='audio' else 'XA IN OUT EC 0 VP VN 0 DBX202C '
    ins=source or f'IIN 0 IN DC 0 AC {int(acport=="input")} SIN(0 {amp} {freq})'
    return f'''Matched dbx202C audit
.include "{net}"
.include "{out/'models.local'}"
.options reltol=1e-7 abstol=1e-14 vntol=1e-9 numdgt=15
.temp 27
VP VP 0 {rail}
VN VN 0 {-rail}
VEC EC 0 DC {ec} AC {int(acport=="control")}
VOUT OUT 0 DC {bias} AC {int(acport=="output")}
{ins}
{sym}{params[kind]}
HNOISE NO 0 VOUT 15000
'''
def run(tag,base,command,vec=None):
    p=out/(tag+'.cir');d=out/(tag+'.dat')
    p.write_text(base+'\n.control\nset wr_singlescale\nset wr_vecnames\nset numdgt=15\n'+command+('\nwrdata '+str(d)+' '+vec if vec else '')+'\nquit\n.endc\n.end\n')
    q=subprocess.run(['ngspice','-b',str(p)],capture_output=True,text=True,timeout=120)
    log=q.stdout+q.stderr;(out/(tag+'.log')).write_text(log)
    if vec:
        if not d.exists():raise RuntimeError(tag+' '+log[-1000:])
        a=np.loadtxt(d,skiprows=1);assert np.all(np.isfinite(a))
        return np.atleast_2d(a)
    return log
def op(kind,ec,rail=15,bias=0):
    q=run(f'{kind}_op_{ec}_{rail}_{bias}',deck(kind,ec,rail=rail,bias=bias),'op','v(in) i(vout) i(vec) i(vp) i(vn)')
    return q[0,1:].tolist()
def ac(kind,ec,port='input',rail=15,bias=0):
    q=run(f'{kind}_ac_{ec}_{port}_{rail}_{bias}',deck(kind,ec,acport=port,rail=rail,bias=bias),'ac dec 30 20 20000','v(in) i(vout) i(vec)')
    z=q[:,1::2]+1j*q[:,2::2];return q[:,0],z
def interp(f,z,target):
    return complex(np.interp(np.log(target),np.log(f),z.real),np.interp(np.log(target),np.log(f),z.imag))
def noise(kind,ec):
    log=run(f'{kind}_noise_{ec}',deck(kind,ec),'noise v(no) IIN dec 40 20 20000\nprint onoise_total')
    m=re.search(r'onoise_total\s*=\s*([0-9.eE+-]+)',log);return float(m[1])/15000*1e12
def harmonic(kind,g,total,scale=1):
    p=total*1e-6*scale/(1+10**(g/20));ec=-g*.05
    tag=f'{kind}_thd_{g}_{total}_{scale}'
    a=run(tag,deck(kind,ec,p),'tran 0.5u 0.025 0.015 0.5u','i(vout)')
    assert a[-1,0]>.02499
    # Weighted least squares on adaptive SPICE timestamps. Integer cycles and actual fundamental.
    t=a[:,0];y=a[:,1];w=np.sqrt(np.gradient(t));x=2*np.pi*1000*t
    X=np.column_stack([np.ones(len(t))]+[z for k in range(1,21) for z in (np.cos(k*x),np.sin(k*x))]);b=np.linalg.lstsq(X*w[:,None],y*w,rcond=None)[0]
    h=np.hypot(b[1::2],b[2::2]);return {'gain_target':g,'sum_current_uA':total,'current_definition':'rms' if scale>1 else 'peak','gain_dB':20*np.log10(h[0]/p),'THD_pct':100*np.linalg.norm(h[1:])/h[0],'K2_K20_dBc':(20*np.log10(np.maximum(h[1:]/h[0],1e-30))).tolist()}
def imd(kind,g,total):
    p=total*1e-6/(1+10**(g/20));src=f'BINPUT 0 IN I={{{p}*(0.8*sin(2*pi*60*time)+0.2*sin(2*pi*7000*time))}}'
    a=run(f'{kind}_imd_{g}_{total}',deck(kind,-g*.05,source=src),'tran 0.5u 0.15 0.05 0.5u','i(vout)')
    t=a[:,0];y=a[:,1];w=np.sqrt(np.gradient(t))
    fs=[60,7000]+[7000+k*60 for k in [-4,-3,-2,-1,1,2,3,4]]
    X=np.column_stack([np.ones(len(t))]+[z for f in fs for z in (np.cos(2*np.pi*f*t),np.sin(2*np.pi*f*t))]);b=np.linalg.lstsq(X*w[:,None],y*w,rcond=None)[0];h=np.hypot(b[1::2],b[2::2])
    return {'gain_target':g,'sum_peak_uA':total,'SMPTE_sideband_rss_pct':100*np.linalg.norm(h[2:])/h[1]}
def guard(f,*a):
    try:return f(*a)
    except Exception as e:return {'error':str(e),'args':str(a)}
def bench(kind):
    # Reproduce archived nominal SPICE table coordinates first.
    s=(root/'E26E27/src'/('vca_table.hpp' if kind=='audio' else 'vca_side_table.hpp')).read_text()
    old=np.array([float(x) for x in re.findall(r'([+-]?\d+\.\d+e[+-]\d+)f',s)]).reshape(76,129,2)
    a=run(kind+'_fingerprint',deck(kind,bias=-.00022736 if kind=='audio' else 0),'dc IIN -37.5u 37.5u 18.75u','v(in) i(vout)')
    fingerprint={'max_vin_error_V':float(np.max(np.abs(a[:,1]-old[15,62:67,0]))),'max_iout_error_A':float(np.max(np.abs(a[:,2]-old[15,62:67,1]))),'archived':old[15,62:67,:].tolist(),'fresh':a[:,1:].tolist()}
    print('FINGERPRINT',kind,json.dumps(fingerprint),flush=True)
    outj={'kind':kind,'params':params[kind],'fingerprint':fingerprint}
    f,z=ac(kind,0);f0=interp(f,z[:,1],1000)
    outj['unity']={'gain_dB':20*np.log10(abs(f0)),'op':op(kind,0),'dc_control_impedance_ohm':abs(.02/(op(kind,.01)[2]-op(kind,-.01)[2]))}
    print('UNITY',kind,json.dumps(outj['unity']),flush=True)
    def gain(g):
        ec=-g*.05;f,z=ac(kind,ec);h=interp(f,z[:,1],1000);response=20*np.log10(np.abs(z[:,1])/abs(h))
        return {'target':g,'gain_dB':20*np.log10(abs(h)),'relative_20k_dB':float(response[-1]),'max_abs_20_20k_dB':float(np.max(abs(response))),'phase20k_rel1k_deg':float(np.angle(z[-1,1]/h,deg=True)),'inputZ1k_ohm':abs(interp(f,z[:,0],1000))}
    outj['gain']=[guard(gain,g) for g in [40,30,20,10,0,-10,-20,-40,-60,-80,-100]]
    print('GAIN',kind,json.dumps(outj['gain']),flush=True)
    outj['noise']=[{'gain':g,'noise_pA':guard(noise,kind,-g*.05)} for g in [20,0,-20,-40,-60]]
    print('NOISE',kind,json.dumps(outj['noise']),flush=True)
    def port():
        f,z=ac(kind,0,'output');o=interp(f,z[:,1],1000)
        f,z=ac(kind,0,'control');c=interp(f,z[:,2],1000);cf=interp(f,z[:,1],1000)
        return {'outputZ1k_ohm':1/abs(o),'controlZ1k_ohm':1/abs(c),'control_feedthrough_A_per_V_1k':abs(cf),'control_feedthrough_equiv_V_per_V_50k':abs(cf)*50000}
    outj['ports']=guard(port)
    outj['rails']=[{'rail_V':r,'op':guard(op,kind,0,r),'gain_dB':guard(lambda r:20*np.log10(abs(interp(*[ac(kind,0,rail=r)[0],ac(kind,0,rail=r)[1][:,1]],1000))),r)} for r in [14.25,15.75]]
    print('PORTS_RAILS',kind,json.dumps([outj['ports'],outj['rails']]),flush=True)
    outj['thd']=[guard(harmonic,kind,g,total,scale) for scale in [1,math.sqrt(2)] for g in [-20,0,20] for total in [10,100]]
    print('THD',kind,json.dumps(outj['thd']),flush=True)
    outj['imd']=[guard(imd,kind,g,100) for g in [-20,0,20]]
    print('IMD',kind,json.dumps(outj['imd']),flush=True)
    (out/(kind+'_summary.json')).write_text(json.dumps(outj,indent=2))
    return outj
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
    results=list(ex.map(bench,['audio','side']))
print('AUDIT_DONE',flush=True)
