# Additional measured results, 2026-12-31
Native libngspice. THD K2–K20, weighted least-squares on adaptive timestamps of last ten cycles, unity VCA command. Audio only: RMS detector replaced by original R38 into virtual ground to isolate audio branch; front connector differential dBu (OA3 attenuates ~7dB). TL082 macro, not verified actual hardware. No output-driver stage.

| Hz | -18 dBu THD % | +4 dBu THD % | +18 dBu THD % |
|---:|---:|---:|---:|
|100|0.000301844|0.001269292|0.007626825|
|1000|0.001770995|0.002933288|0.008664255|
|5000|0.000587078|0.006065851|0.015768778|
|10000|0.001044961|0.011585595|0.027881284|

At +4dBu/1k K2 0.002614682%, K3 0.000727130%. At 10k +4dBu K2 0.01156801%, K3 0.00024345%. Numerical distortion floor not independently resolved.

TI LM301 100Hz -60dB RMS fresh local run: +124.053mV, summing node 38.376mV peak. Candidate 4x +292.995mV, summing node 0.865mV peak. Expected from extrapolated law +284mV. Actual DC symmetry trim is common, not independently fitted per level.
DC polarity absolute output mismatch at input +/-0.1, 0.3, 1.228, 3, 12.28, 122.8, 1228mV:
TI model 9.012,2.362,0,0.451,0.692,0.769,0.783mV;
4x candidate 8.981,2.407,0,0.455,0.693,0.764,0.773mV.
Thus static low-current asymmetry is mostly retained and needs physical input bias/leakage investigation; compensation improvement alone does not resolve it. At +1.228mV input, TI summing-node voltage +15.39uV, candidate +4.08uV.
Upper-level AC transient for 4x candidate not completed. Model not accepted.
