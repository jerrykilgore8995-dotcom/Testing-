from pathlib import Path
from ngspice_runner import Spice
import numpy as np,os
os.chdir(Path(__file__).parent);s=Spice();src=Path('supply_test.cir').read_text()
for ip,inn in [(5,30),(20,30),(40,30),(20,5),(20,40),(40,40)]:
 p=Path('supply_tmp.cir');p.write_text(src.replace('RPL VP 0 750',f'IPL VP 0 {ip}m').replace('RNL VN 0 750',f'INL 0 VN {inn}m'))
 q=s.run(p,'op',['v(vp)','v(vn)','v(vp24)','v(vn24)']);print(ip,inn,{k:float(v[0]) for k,v in q.items()},flush=True)
