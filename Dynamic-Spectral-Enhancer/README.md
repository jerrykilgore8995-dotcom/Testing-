# Dynamic Spectral Enhancer

Component-level audio simulation of the Dolby Cat. 22, ADC 441, serial 15000 and up. [Device sources, circuit references and bench notes](docs/reference.md). [Current validation](docs/audio-validation.md). [Real-time investigation](docs/realtime-investigation.md).

[Bounded engine, control-grid and host validation](docs/bounded-validation.md).

## Ideal-rail audio reference

The audio fixture powers the input, driver, four band branches, encode/decode summing, output 2, and line amplifier from ideal regulated rails. The line amplifier sees the 150 Ω load reflected from the host's nominal 1:2 transformer and 600 Ω secondary termination. The fixture reports secondary voltage at twice the primary voltage.

```sh
python3 scripts/prepare-band-models.py --with-power-and-line
python3 scripts/measure-stock-transfer.py --ideal-rail --compressors
python3 scripts/measure-stock-transfer.py --ideal-rail
python3 scripts/verify-ideal-audio.py --ac > ac.csv
python3 scripts/verify-ideal-audio.py --frequency 50 850 5000 10000 20000 --level -60 -20 > tones.csv
python3 scripts/measure-program.py --case burst --index 1 3 4 > bursts.csv
python3 scripts/measure-program.py --case multitone --index 2 4 > multitone.csv
python3 scripts/plot-verification.py ac.csv tones.csv figures
```

The verification and deck-export scripts require NumPy. Plots also require Matplotlib. Use `--ngspice /path/to/ngspice` when the executable is outside `PATH`.

Vocal opens R109 and R209. Boom opens R309 and R409. The branches remain biased, and the direct signal and summing topology stay connected. The extra benches for the discrete regulator, Cat. 35 line amplifier and built-in tone remain available. Their results are in the circuit reference.

## Native circuit renderer

Generate the deck locally from the reviewed SPICE models, then compile the C++20 engine. The resulting executable performs its own nonlinear nodal solve and runs independently of ngspice.

```sh
mkdir -p build
python3 scripts/generate_nodal_deck.py build/Cat22Deck.h
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCAT22_DECK="$PWD/build/Cat22Deck.h"
cmake --build build --config Release
build/Cat22Render 44100 0 850 -40 0.4 > native.csv
```

On a multiconfiguration generator, run the renderer from the Release subdirectory. For a direct compiler build, pass `-std=c++20 -O3 -DNDEBUG -I build -I src/solver src/solver/Cat22.cpp benchmarks/Render.cpp`. The renderer takes sample rate, mode (0 Stock, 1 Vocal, 2 Boom), sine frequency, source level in dBu, and duration in seconds. Optional arguments set trapezoidal prewarp frequency in Hz and the number of internal circuit steps per timed block. Measurements run at the requested internal rate. The 176.4 kHz fixture captures the circuit without a host resampler.

```sh
python3 scripts/verify-ideal-audio.py --mode encode vocal boom --frequency 100 850 5000 10000 15000 20000 --level -40 > match.csv
python3 scripts/compare-native.py build/Cat22Render match.csv --frequency 100 850 5000 10000 15000 20000 > compare-44.csv
python3 scripts/compare-native.py build/Cat22Render match.csv --frequency 850 10000 15000 20000 --rate 176400 --prewarp 15500 > compare-176.csv
```

Run `build/Cat22StereoStress 1` for stereo startup and stepped multitone stability at 44.1 kHz, or `build/Cat22StereoStress 4 15500` for the internal-rate experiment. Each reports failures and wall time for 512 host frames with separate circuit state per channel.

The deck generator defaults to the partitioned four-band layout. To enable its AVX2 path on supported CPUs, add `-DCAT22_ENABLE_AVX2=ON` to the CMake configuration. The generator's `--schedule runtime` option exports the same physical circuit for the original sparse solver, which supplies a numerical cross-check.

Add `-DCAT22_ENABLE_DEVICE_LOOKUP=ON` to benchmark the optional BJT evaluation tables. `Cat22LinearReference` exports the native linearized circuit for offline analysis.

Pass an explicit block deadline as the third stress argument, for example `build/Cat22StereoStress 4 15500 11.6`. The benchmark processes stereo independently at 44.1 kHz with 512 host frames per timed block. Exit code 4 means a rejected or nonfinite sample, and 5 means the deadline was exceeded.

The renderer is an offline validation executable. The timing and full-band native acceptance checks govern the Windows VST3 release.
