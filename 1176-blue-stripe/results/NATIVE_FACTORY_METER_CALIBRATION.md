# Factory native Q-bias and gain-reduction meter calibration

Q-bias **26.95%** retained. Only the physical R75 bridge-null, R71 zero and R44 tracking adjustments were changed. C1 and the 5 MΩ release pot are unchanged. No software meter offset, correction curve, or other component tuning.

## Physical settings
- R59 Q-bias = 0.2695.
- R75 null = 0.4063912759685764 (2 kΩ pot).
- R71 zero = 0.6892860802990388 (2 kΩ pot).
- R44 tracking = 211.12229615951938 Ω.
- Coil reference: 3900 Ω × 99.272364479 µA.
- 44.1 kHz host, 2x oversampling, 600 Ω termination; deterministic tone with noise disabled. Twelve-second settling, voltage measured at audio terminals, true AC RMS. Physical bridge current smoothed with same 65 ms response and conversion as the plugin. Test-only controllable resistor stamps set exactly to the fixed resistance values in the committed header.

## Final measured readings
| Test | Result |
|---|---:|
| GR off, silence | -0.00005839 dB indicated |
| GR off, 2 kHz input -10 dBu, output 9.991809 dBu | -0.00006777 dB indicated |
| GR on, output -0.000250 dBu | -9.99207867 dB indicated |
| Actual audio reduction | 9.99205848 dB |
| Indication minus actual GR | -0.00002020 dB |
| Null test, 0.1 Ω short approximation | -0.00057282 V across collectors |
| Q-bias check at previous reference fixture, GR off | 8.99794678 dBu; approximate drop 1.00253280 dB vs previously measured cutoff |
| Hard solver failures in final measurements | 0 |

The shorted-bridge null was optimized first; R44 was reconnected and R71/R44 were adjusted against measured output reduction at 20:1. Final fixture: input 0.9250541772160952, output 0.07860779148060476, generator nominal -10.227523510142214 dBu (actual terminal ~-10 dBu), fast attack/release. Values refer to electrical pot positions, not front-panel marks. The 0.1 Ω null fixture was a test approximation, not a component change. All final transient initializations succeeded. AC RMS cutoff was measured before meter adjustment, so the rechecked Q-bias drop is an approximate cross-check rather than a new cutoff calibration.

Reference procedure: https://www.hairballaudio.com/blog/resources/build-guides/calibration and UREI factory meter calibration, https://thehistoryofrecording.com/Manuals/UREI/Urei%201176LN%2001.pdf .

Exact measurement rows are in native_factory_meter_calibration.json. This does not validate meter tracking at every reduction depth, attack/release under the new bias, or a host-loaded Windows VST3; the tests used the actual native MNA solver and oversampler. The existing SPICE exporter represents older selected-circuit calibration and must not be used to overwrite the committed native header without reconciling its old Q-bias, meter trim and 4.7 MΩ selected release track.
