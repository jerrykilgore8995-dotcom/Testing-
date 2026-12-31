"""Scope analysis without the previous 15 us refractory period.
Report the first lobe's compressed crest and the global minimum carrier
crest separately. Neither method is substituted silently for the other."""
from pathlib import Path
import numpy as np,json
from scipy.signal import find_peaks
P=Path(__file__).resolve().parents[1]
D=P/'results'/'hairball_vst_selected_spice'
for setting in (0,1):
    p=D/f'attack_{setting}_trace.csv'
    a=np.loadtxt(p,delimiter=',',skiprows=1)
    t=np.arange(0,1000,.25)
    wave=np.interp(t,a[:,0]*1e6,a[:,1])
    ab=np.abs(wave)
    # 1mV prominence rejects numerical jitter, not close real waveform extrema.
    k,_=find_peaks(ab,prominence=.001)
    k=k[ab[k]>.01]
    first=k[0];same=k[np.sign(wave[k])==np.sign(wave[first])]
    # The first polarity can have two crests within the first half-cycle.
    # Different-polarity crest minima disclose asymmetrical carrier settling.
    first_same=same[1]
    same_min=same[np.argmin(ab[same])]
    glob=k[np.argmin(ab[k])]
    ref=json.loads((D/f'attack_{setting}.json').read_text())['burst_reference_2khz_peak_v']
    def details(i):
        return dict(time_us=float(t[i]),delta_from_leading_peak_us=float(t[i]-t[first]),amplitude_V=float(ab[i]),delta_reference_db=float(20*np.log10(ab[i]/ref)))
    r=dict(attack_setting=setting,reference_peak_V=ref,leading_peak=details(first),first_same_polarity_crest=details(first_same),same_polarity_minimum=details(same_min),absolute_crest_minimum=details(glob),peaks=[details(i)|dict(polarity=int(np.sign(wave[i]))) for i in k])
    (D/f'attack_{setting}_crest.json').write_text(json.dumps(r,indent=2))
    print(json.dumps({k:v for k,v in r.items() if k!='peaks'},indent=2))
