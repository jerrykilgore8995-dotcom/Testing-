# dbx 160VU — accuracy pass 5
Development branch only. No production plugin or original 200 VCA changed. All original external component values retained in the new regulator and detector, including R10 220 ohm, R12 1k, C6 560p, and detector C15 22u. The complete new engineering candidate is full_160_die_pass5_candidate.cir; it remains unqualified for unassisted startup and production. The previous board/decks remain intact.

## LM301 die
Pass 4 matched several measurements but Avol at 2k was only 72,099 vs 160,000 typical. Separate Early voltage sweep confirms increasing lateral PNP VAF raises large-signal gain but degrades GBW/slew and quiescent current if other process estimates are not refitted. Fit 15 unknown die/process parameters including Early voltages against seven independent numerical objectives, retaining published resistor and compensation values. Subsequent independent loaded DC sweep and existing pass-3 AC/slew fixture give:

| Metric | Typical reference | Pass 4 | Pass 5 | Signed relative error |
|---|---:|---:|---:|---:|
| Iq, mA |1.8|1.791919|1.801761|+0.098%|
| input bias, nA|70|70.1938|70.0190|+0.027%|
| follower BW, MHz (approx)|1|1.008090|1.016655|+1.665%|
| positive slew, V/us|.5|.502170|.499710|-0.058%|
| negative slew magnitude, V/us|.5|.521937|.504465|+0.893%|
| gain 10 GBW, MHz (approx)|1|.959380|.972194|-2.781%|
| gain 100 GBW, MHz (approx)|1|.953228|.966254|-3.375%|
| Avol at 2k, V/V|160000|72098.5|160451.8|+0.282%|

Full DC sweep -15 to +15 in .1V increments monotonic within numerical tolerance at 2k and 10k loads. At 2k swing +13.988/-13.007V; at 10k +14.203/-13.043V, asymmetric still and does not claim exact 10k negative typical swing. Nominal input offset .102mV vs typical 2mV; selected nominal die unverified. No evidence for actual die process, noise, common mode or temp characterization. Source: National LM101A/LM301A https://web.mit.edu/6.301/www/LM101A.pdf and onsemi https://www.onsemi.com/pdf/datasheet/lm301a-d.pdf .

## Positive supply corrections
Read original dbx schematic (https://www.technicalaudio.com/pdf/dbx/dbx_160.pdf), TI LM723 internal circuit p15 (https://www.ti.com/lit/ds/symlink/lm723.pdf). CR20 is interpreted as 1N960B (9.1V nominal Zener, the scanned B resembles 8; reverse diode symbol and required voltage support this interpretation; period clone forum also identifies 1N960B). Not 1N3608 fast switching diode. 1N960B datasheet: https://siliconsupplies.com/media/literature/ss/1N960B.pdf . Model estimate includes 9.1V at 14mA and approximate avalanche impedance; no measured low-current curve. LM723 Q7-Q16 error/output/current-limit section now physical with shared PNP mirror bias from Q2, and R10/CR20 external emitter return. Collector terminal drives original external BC361 pair; original C6 compensation retained, arbitrary 100n internal behavioral pole removed. LM723 reference and remaining bias network still approximate (7.15V ideal reference, bias current surrogates), so not complete die or noise accurate.

Existing user BC361 model gave hFE 25.62 at 25mA, 28.67 at 50mA and 30.08 at 100mA, with VCE=-5V. Period reference 1971 transistor DATA book grade -6/-10 includes 63 at 50mA (https://www.bitsavers.org/components/derivationAndTabulationAssociates/1971_DATA_Book_Transistor_Edition_30.pdf#page=88); generic BC361 hFE min 40 (https://www.datasheets360.com/part/detail/bc361/-3933612469617340855/). Original model unable to support correct regulation with physical current limiting. A candidate revision changes ONLY base recombination ISE from 14p to 3p; at 25/50/100mA hFE 67.58/69.02/65.32. This is a nominal plausible period-data-constrained fit, not measured physical transistor. Same candidate used in separate output-stage model for Q8; old library unchanged.

Standalone with measured prior board quiescent load +50.0567/-29.1625mA and raw +6.712/-4.655mA. All transients .16s, measurement window .08-.16s:
| Condition | +15 rail min/max V | -15 rail min/max V |
|---|---|---|
| prior static |15.000459 / 15.001364|-14.999295 / -14.998366|
| new static |14.993308 / 14.993416|-14.991330 / -14.991220|
| load steps +15mA/-10mA (1us edges)|14.978274 / 15.004772|-15.003938 / -14.975572|
| 1kHz load currents +10mA and 7mA peak|14.991719 / 14.994732|-14.992355 / -14.989727|

Static ripple 0.107/0.110mV peak-to-peak, 88.15%/88.17% lower than prior candidate. Not factory hardware measured ripple. Mean +14.99336/-14.99127V, within 0.06% of nominal. R16SEL unchanged. Transformer winding/rectifier/ESR remain uncharacterized nominal surrogates.

Full simultaneous board + regulator, pass4 208, seeded from physical board and newly solved regulator OP with all temporary shunts exactly zero before measurement, 120ms. +15 rail range 14.992932-14.993185V and -15 -14.991108 to -14.990833V; prior coupled +15 rail 14.275-15.599V. But OA6 positive rail collapsed to 5.40-10.58V. With updated BC361 Q8 it instead passed positive rail 12.10-17.33V but negative OA6 rail collapsed to -10.91/-6.26V and mute gate near zero. Audio from both runs rejected. Extra mute/boot initial clamps failed unassisted OP; weak mute seed unqualified. Do not claim full circuit supply/THD closure.

Isolated actual output stage (updated BC361 Q8, 600ohm, 1k driver .8V peak, coupled physical regulator with constant remainder load) ran 1.5 seconds with no assistance. Final 50ms OA6 positive 13.668-15.833V, negative -16.394/-14.295V, mute gate -24.870/-23.201V (correctly off), symmetrical output. So regulator + output subnet can work; full board startup or interaction remains unresolved. LM301_BOARD for OA1/OA6 still a behavioral candidate, not full transistor solution; reference generator and output startup are priority.

## Detector and integration
New 208 candidate uses new LM301 die. Full board on ideal rail fixture, assisted initial state with shunts fully open before audio, +4dBu 1kHz at minimum ratio and 600ohm, 80ms. Output +3.753604dBu, THD .00219302%, K2 .00170308%, K3 .00040542%; prior .00234078% THD. RMSOUT drift -2.425mV in final halves, so short diagnostic only and not a settled factory comparison. No physical R36 change accepted. Direct 100Hz -60dB peak-start at 37k produced plausible initial OP but did not complete within runtime; frozen capacitor DC crossover sweeps unable to converge. Isolated detector 20dB step at -20dB baseline completed 520ms: attack 6.49075ms, release central 112.7634dB/s, detector delta 19.1407dB, prestep drift .622mV. It closely retains pass4 detector timing but is not fully settled and not a full compressor measurement; the 5ms factory compressor timing remains unresolved. No replacement of correct RMS topology by approximation or fitted attack curve.

## Next acceptance gates
Resolve true zero-crossing startup/convergence and period LM301 compensation; test final LM301 in all board positions, complete LM723 reference transistor network, fully coupled mute/boot and actual transformer loading, factory ratio/level/meter trim, THD+N, phase, impedances, noise, maximum level, and temperature. Re-run real-time nodal equivalents and CPU once SPICE oracle passes. No VST3 rebuilt. No blanket percentage for hardware agreement; eight LM301 nominal tests within 3.4%, supply stable in standalone and coupled regulated rails but board output-stage operating point not yet validated.
