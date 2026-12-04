# Dynamic Spectral Enhancer

The stock Cat. 22 transcription follows Dolby drawing ADC 441 for modules with serial numbers 15000 and up. See [the circuit reference](docs/reference.md) for component model sources, fitted resistor values, and the current validation results.

## Reproduce the powered 850 Hz audio checks

Prepare the locally sourced models and run the Cat. 35 tests with ngspice. The powered audio fixture includes the discrete regulator, four analog compressor bands, summing stage, meter circuit, and loaded line amplifier. It holds the tone controls in their audio operating state with the oscillator outside the fixture.

```sh
python3 scripts/prepare-band-models.py --with-power-and-line
python3 scripts/measure-stock-transfer.py --powered-audio --compressors
python3 scripts/measure-stock-transfer.py --powered-audio
(cd spice/testbenches && ngspice -b powered-audio.cir)
(cd spice/testbenches && ngspice -b line-calibration.cir)
```

The powered results are in the [band CSV](measurements/spice/cat35-powered-band-calibration.csv) and [module transfer CSV](measurements/spice/cat35-powered-module-audio.csv). The original fixed-rail fixtures are still available with `--isolated-bands` and `--module-audio`.

For transient spot checks of gain, phase, and distortion, install NumPy and run `python3 scripts/measure-powered-audio.py --frequency 100 1000`. The reference input level is 300 mV RMS. The loaded output uses the published 1:2 transformer ratio and 600 Ω termination. Transformer parasitics have yet to be characterized.

## Run the full stock netlist

```sh
python3 scripts/prepare-band-models.py --full-card
(cd spice/testbenches && ngspice -b stock-card.cir)
```

The full netlist passes the [band checks](measurements/spice/cat35-stock-band-calibration.csv)
and [module transfer checks](measurements/spice/cat35-stock-module-audio.csv) with the oscillator off.

```sh
python3 scripts/measure-stock-transfer.py --compressors
python3 scripts/measure-stock-transfer.py
(cd spice/testbenches && ngspice -b tone-calibration.cir)
```

Full stock validation remains in progress. The recorded measurements identify which factory checks have passed. Stock validation precedes the Vocal and Boom modifications and the C++ nodal port.
