# Dynamic Spectral Enhancer

The stock circuit transcription targets Dolby drawing ADC 441 for Cat. 22 modules with serial numbers 15000 and up. The card netlist exposes its supply, audio, control, and service test pins. It includes the four compressor circuits, summing and output stages, regulator, meter, and tone circuitry.

See [circuit references and required inputs](docs/reference.md) for the exact component models and calibration values needed to enable simulation. The fixture intentionally requires a local `approved-models.inc` and `factory-trims.inc`. Both files are absent pending sourcing or characterization.

## Run the 850 Hz calibration checks

The fixed-rail fixtures simulate the four analog compressor bands and the module's audio path through pin 4. They use the fitted component values saved with the fixture.

```sh
python3 scripts/prepare-band-models.py
python3 scripts/measure-stock-transfer.py --isolated-bands
python3 scripts/measure-stock-transfer.py --module-audio
```

The measured values and acceptance windows are in [the band CSV](measurements/spice/cat35-band-calibration.csv) and [the module audio CSV](measurements/spice/cat35-module-audio.csv). The fixed-rail tests leave the separate line amplifier, tone oscillator and discrete regulator outside the measurement.

## Whole-card measurement fixtures

After the model and trim sources are verified, run the fixtures from `spice/testbenches`.

```sh
ngspice -b front-end-ac.cir
ngspice -b stock-card.cir
```

The Python runner reproduces the service-manual signal levels using an external 850 Hz sine. Its per-band test uses an AC-coupled generator at the service pin and a Cat. 35-style AC load. It reports simulated AC and DC voltages and identifies points in the published windows.

```sh
python3 scripts/measure-stock-transfer.py
python3 scripts/measure-stock-transfer.py --compressors
```

The model must pass stock validation before either modification or the C++ port.
