# M62V Audio Level Controller

An unbranded VST3 of the vintage M62V hardware. The front keeps the
0–10 INPUT LEVEL control, three DISTANCE SELECTOR positions and
MASTER CONTROL. The master switch is a short crossfaded, unity DAW bypass.
Stereo runs two separate virtual units with common control settings.

Use it as an ordinary track or bus insert in REAPER. The DAW signal is
scaled internally for the modeled low-impedance microphone path with a
fixed 150 Ω virtual source and 10 kΩ virtual load. This is
independent of the physical audio device. Use the front-panel INPUT LEVEL control to set drive. At 5,
the modeled 50 kΩ audio-taper pot gives approximately 20 dB of attenuation
before loading.

The native solver runs at twice the host sample rate. The resampling
filters add 50 host samples of latency, which the plug-in reports to the
host. The master bypass includes the same delay.

The native solver implements Figure 6 with component-level BJT and JFET
nonlinearities, the dual-polarity detector, DC warm start, 9 V fixed
supply, B+ decoupling, and a loaded transformer equivalent. The native engine implements the manufacturer model cards at 27 °C,
including internal series resistances, nonlinear junction charge,
transit-time charge storage, Early effect and high-current gain
roll-off. Q1–Q5 and Q8 use onsemi's 2N5088 card. Q6/Q7 use the Diodes
Incorporated MMBT4403 card as a TIS93 substitute. Q9 uses InterFET's
2N5485-H card as a 2N5458 substitute. The detector keeps the Figure 6
2 µF capacitor and 1 MΩ return to circuit common. The transformer uses
a linear equivalent with estimated winding and core parameters.
Temperature drift, device noise and battery aging are omitted.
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
