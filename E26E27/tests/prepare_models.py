"""Recreate the local, non-redistributed device library used for this reference.
Download original source material separately. Usage:
python prepare_models.py --that THATMacroModels-Rev05.zip --base national_devices.cir --out models.cir
The base library must contain manufacturer-source BC550C, BC560C, 1N4148
models associated with the DBX aliases (see documentation/Vendor-models.md).
"""
import argparse, zipfile, re
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--that',type=Path,required=True)
p.add_argument('--base',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
s=a.base.read_text()
z=zipfile.ZipFile(a.that).read('300 Series_Macro_01.lib').decode('latin1')
for alias,name in [('DBX142151','QNPN_THAT_NS'),('DBX142161','QPNP_THAT_NS')]:
    original=re.search(r'^\.MODEL '+name+r' [\s\S]*?\)',z,re.M).group()
    model=original.replace(name,alias)
    s=re.sub(r'^\.MODEL '+alias+r'[^\n]*(?:\n\+[^\n]*)*',lambda m:model,s,flags=re.M|re.I)
s=re.sub(r'^\.MODEL DBX142311[^\n]*(?:\n\+[^\n]*)*','.MODEL DBX142311 NJF(VTO=-691m BETA=787u LAMBDA=4.46m CGD=2.50p CGS=2.50p PB=11.3 IS=30.7f)',s,flags=re.M|re.I)
a.out.write_text(s)
