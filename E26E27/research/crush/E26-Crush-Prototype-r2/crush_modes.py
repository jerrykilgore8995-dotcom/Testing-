"""Selectable, offline Crush voice fixture; not the production VST3."""
from sweep import *
import argparse
from probe import MODEL
DEFAULT_MODE=2
MODES={1:.46,2:.48,3:.49}
def config(mode=DEFAULT_MODE):
    return dict(fb=MODES[mode],drive=.26,att=3300,release=1e6)
def deck(mode=DEFAULT_MODE,frequency=1000,dbu=4):
    amp=.775*np.sqrt(2)*10**(dbu/20)
    return 'Bus Compressor - Crush '+str(mode)+' offline fixture\n'+make_net(frequency,amp,**config(mode))+MODEL+'\n.options reltol=1e-6 abstol=1e-12 vntol=1e-8\n.control\nset wr_singlescale\nset wr_vecnames\ntran 5u .280 .240 2.5u\nwrdata crush_waveforms.dat v(in) v(out) v(d) v(drv) v(ctl) v(g)\nquit\n.endc\n.end\n'
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--mode',type=int,choices=list(MODES),default=DEFAULT_MODE)
    p.add_argument('--test',action='store_true')
    args=p.parse_args()
    if args.test:
        points=[(50,18),(100,18),(200,18),(1000,4),(1000,12),(1000,18),(5000,4),(5000,12),(5000,18)]
        jobs=[(config(mode),f,dbu) for mode,(f,dbu) in itertools.product(MODES,points)]
        execute(jobs,'crush_modes.csv')
        execute([(config(mode),1000,4,True) for mode in MODES],'crush_modes_imd.csv')
    else: print(deck(args.mode),end='')
