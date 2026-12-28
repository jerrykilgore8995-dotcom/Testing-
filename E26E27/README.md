# E26/E27 circuit modeling lab
Experimental development stage, NOT an exact 4000 E reconstruction or a 90% hardware accuracy claim.
Three unique VST3 identifiers; the variants can coexist. The same interim
82E26/E27 routing and nominal timing network feeds each; they are different
approximations of the 202C module. The fully transcribed 202C device topology
is available separately as a SPICE subcircuit and a provisional numerical DC
MNA implementation. It is the source of the runtime lookup, not harmonic injection.
The MNA result is a provisional reference ONLY. Six selected resistors and
matched-device parameters are unverified. The numerical DC model and illustrative
SPICE library are distinct simplifications, not interchangeable reference solvers.

- Cubic: transistor-derived bicubic voltage/current LUT, finite input port,
  4 detector substeps and trapezoidal timing.
- Linear: transistor-derived bilinear LUT, finite input port,
  2 detector substeps and backward Euler timing.
- Reduced: ideal matched translinear current law, 1 detector step and trapezoidal timing.

The table retains DC behavior of the transistor topology but does not include
junction charges or C1 dynamics. The T6/T7 rectifier ratio/bias network, independent sidechain VCA feedback
and nominal control divider are now reduced from schematic values. Real device
rectifier feedback and full op-amp stages, capacitor ESR/leakage,
preamplifier/fader, noise and rail interactions still need circuit implementation.
Controls follow nominal E labels but actual gain and timing are not verified.
The input calibration assumes +18 dBu at a full-scale sine. This stage uses an ideal full-wave precision rectifier, actual nominal ratio
feedback/bias resistors, ideal precision diode OR and a sidechain VCA feedback path.
Ratio contact labels and CV loading remain assumptions; not a calibrated transfer.
Do not compare the plotted errors from table_validation to an analog unit:
they quantify only how closely the chosen reduction fits the *same* provisional
DC simulator.

## Build
Windows x64, MSVC with CMake 3.22+, Git and network access for JUCE 8.0.6.
cmake -S . -B build -G "Visual Studio 17 2022" -A x64
cmake --build build --config Release --parallel 2
3 plug-ins use the generic JUCE editor, a visually distinct UI. No SSL branding.
Use JUCE under the applicable license. No license to original hardware branding is asserted.

## Independent numerical checks
Python 3 + numpy + scipy. From repository E26E27 directory:
python tests/vca_reference.py
python tests/generate_table.py
python tests/check_table.py
g++ -std=c++17 -O3 tests/bench.cpp -o bench && ./bench

## Sources
Original module schematic and selected-resistor annotations:
https://proaudiodesignforum.com/images/pdf/dBx_200_202_202C_2001_2000T_202XT_Schematics_Merged.pdf
Original SSL boards:
https://www.ka-electronics.com/images/SSL/ssl_82E26.pdf
https://www.ka-electronics.com/images/SSL/ssl_82E27.pdf
Control slope and history: https://thatcorp.com/datashts/dn127.pdf

## Gates before claiming 90%
Verified part/device models; exact full-board netlists; crosscheck original
matched selection notes; transient SPICE reference and fully implemented
rectifier/feedback/control; harmonic, FR, phase, IMD, gain and GR timing
tests across frequency, input level and ratio; hardware comparison;
plugin validator/DAW tests, Ryzen worst-case deadline. A simulation of
a nominal unit is not a measured hardware null.
