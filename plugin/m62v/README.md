# M62V Audio Level Controller

An unbranded VST3 of the vintage M62V hardware. The front keeps the
0–10 INPUT LEVEL control, three DISTANCE SELECTOR positions and
MASTER CONTROL. Click AUDIO LEVEL CONTROLLER to open the rear/DAW
settings. The master switch is a short crossfaded, unity DAW bypass.
Stereo runs two separate virtual units, with common control settings.

Default DAW setup uses the +16 dBu D/A reference published for the
ADA8200 and the +16 dBu maximum output on the UMC1820, a virtual 50 dB
mic pad, a 150 Ω pad output impedance, and a 10 kΩ virtual return load.
The UMC1820 and ADA8200 A/D choices use published nominal limits and
assume those limits correspond to full scale at the documented setting.
A physical gain or pad change moves that reference. The 20 kΩ choice
models the ADA8200 balanced line-input load. The 33 kΩ and 47 kΩ
positions are the Shure microphone and aux curve measurement loads.

The software reference uses a full-scale sine convention. Under the
+16 dBu D/A reference, a sine with a digital peak of −18 dBFS is −2 dBu
RMS before the virtual pad. The +76 dB low-mic, +56 dB hi-mic and
−2 dB aux return gains are DAW gain staging outside the circuit. Input
Level 5 is approximately 20 dB down in the 50 kΩ pot law before loading.

The native solver implements Figure 6 with component-level BJT and JFET
nonlinearities, the dual-polarity detector, DC warm start, 9 V fixed
supply, B+ decoupling, and a loaded transformer equivalent. A reduced
Gummel–Poon implementation uses the 2N5088 datasheet values for the main
BJT terms. A 2N3906 estimate substitutes for TIS93. The Q9 model uses a
published 2N5458 model-card sample. A timing fit adjusts the detector
capacitor, bleed resistor and idle voltage. The transformer uses a
linear model. Device noise and battery aging are omitted.
See the [reference circuit and measurements](../../research/m62v/README.md).

## Build

On Windows x64 with Visual Studio 2022 and CMake ≥3.24:

```console
cmake -S plugin/m62v -B build-m62v -G "Visual Studio 17 2022" -A x64
cmake --build build-m62v --config Release --target M62V_VST3 M62VMeasure
ctest --test-dir build-m62v -C Release --output-on-failure
```

Copy the complete `M62V Audio Level Controller.vst3` bundle to
`C:\Program Files\Common Files\VST3` and rescan.
The benchmark can also be built with `-DM62V_BUILD_VST3=OFF` without JUCE.
