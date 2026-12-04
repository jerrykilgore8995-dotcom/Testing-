# Dynamic Spectral Enhancer

This directory contains the stock Cat. 22 circuit work for a Windows x64 VST3. The electrical reference is Dolby drawing ADC 441 for serial numbers 15000 and up. See [references and progress](docs/reference.md) for the current state of the SPICE circuit, measurement conditions, and model provenance.

## Run the front-end fixture

Install ngspice and use Python 3 to prepare the two locally required transistor models.

```sh
python3 scripts/prepare-front-end-models.py
cd spice/testbenches
ngspice -b front-end-ac.cir
```

The console shows the operating points and low-pass corner. The generated `front-end-ac.dat` provides frequency, magnitude in dB, and unwrapped phase in degrees. The fixture uses ideal rails and includes the input, driver, and unloaded compressor interfaces of Bands 3 and 4. The input stage sees the loading of the two connected filters.

The test fixture measures these stages in isolation. The stock module still requires integration and validation before the Vocal and Boom variants and C++ solver are implemented.
