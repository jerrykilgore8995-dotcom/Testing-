import sys,inspect,os,json,multiprocessing as mp
from pathlib import Path
sys.path.insert(0,os.getcwd())
import factory125_timing as ft
from factory125_candidate_profile import prepare,candidate_netlist
from build_closed_loop import P
prepare()
b=next(r['calibration_bias'] for r in json.loads((P/'results'/'factory125_discharge_sweep_selected.json').read_text()) if r.get('case')=='selected_5457_leak_3na')
ft.B=b;ft.netlist=candidate_netlist
src=inspect.getsource(ft.job).replace('lead=.6','lead=4.').replace('(.5*frequency)','((lead-.1)*frequency)').replace('(.6*frequency)','(lead*frequency)').replace('(t>.5)&(t<.6)','(t>lead-.1)&(t<lead)').replace('t>=.6','t>=lead').replace(']-.6',']-lead').replace('12 if release>=.5 else 3','4').replace('(t>=.598)&(t<=.612)','(t>=lead-.002)&(t<=lead+.025)')
src=src.replace("row['attack_cv63_us']=", """# 1kHz carrier-cycle envelope; rate explicitly insufficient for microsecond attack.
    ae=env[amask];at=t[amask]-lead
    ap=int(np.argmax(ae[:10]));a0=float(ae[ap]);af=highout
    at63=crossing(at[ap:]-at[ap],ae[ap:],a0+.6321205588*(af-a0),af>a0)
    row['aes_attack63_ms']=None if at63 is None else 1000*at63
    row['aes_attack_peak_ms']=float(at[ap]*1000)
    row['attack_cv63_us']=""")
exec(src,ft.__dict__)
def work(ratio):
    try:return ft.job((ratio,1/3,0,12,0,5.8,1000,True,4.))
    except Exception as e:return {'ratio':ratio,'error':repr(e)}
if __name__=='__main__':
    with mp.Pool(4,maxtasksperchild=1) as pool:
        rows=[]
        for r in pool.imap_unordered(work,[4,8,12,20]):
            rows.append(r);print(json.dumps(r),flush=True)
            (P/'results'/'factory125_candidate_Aes4s_validation.json').write_text(json.dumps(rows,indent=2))
