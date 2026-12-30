cmake_minimum_required(VERSION 3.22)
project(BlueStripeCircuitLab VERSION 0.10.0 LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
add_executable(RevABenchmark realtime/oversample_benchmark.cpp)
if(MSVC)
  target_compile_options(RevABenchmark PRIVATE /O2 /fp:precise /arch:AVX2)
else()
  target_compile_options(RevABenchmark PRIVATE -O3 -fno-math-errno)
endif()
option(BUILD_EXPERIMENTAL_VST3 "Build prototype VST3 (not a validated release)" OFF)
set(JUCE_DIR "" CACHE PATH "Path to a JUCE source tree")
if(BUILD_EXPERIMENTAL_VST3)
  if(JUCE_DIR)
    add_subdirectory("${JUCE_DIR}" juce)
  else()
    include(FetchContent)
    FetchContent_Declare(JUCE GIT_REPOSITORY https://github.com/juce-framework/JUCE.git GIT_TAG 8.0.6 GIT_SHALLOW TRUE)
    FetchContent_MakeAvailable(JUCE)
  endif()
  juce_add_binary_data(FaceplateAssets SOURCES plugin/assets/faceplate_base.png plugin/assets/knob_large.png plugin/assets/knob_small.png)
  juce_add_plugin(BlueStripeCircuitLab
    COMPANY_NAME "Circuit Lab"
    BUNDLE_ID "org.circuitlab.bluestripe"
    PLUGIN_MANUFACTURER_CODE Clab
    PLUGIN_CODE BsaA
    FORMATS VST3
    PRODUCT_NAME "1176 Blue Stripe"
    IS_SYNTH FALSE
    NEEDS_MIDI_INPUT FALSE
    NEEDS_MIDI_OUTPUT FALSE
    COPY_PLUGIN_AFTER_BUILD FALSE
    VST3_CATEGORIES Fx Dynamics)
  target_sources(BlueStripeCircuitLab PRIVATE plugin/Plugin.cpp)
  target_include_directories(BlueStripeCircuitLab PRIVATE realtime)
  target_link_libraries(BlueStripeCircuitLab PRIVATE FaceplateAssets juce::juce_audio_utils juce::juce_audio_processors juce::juce_gui_basics juce::juce_recommended_config_flags juce::juce_recommended_lto_flags)
  target_compile_definitions(BlueStripeCircuitLab PRIVATE JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0)
  if(MSVC)
    target_compile_options(BlueStripeCircuitLab PRIVATE /O2 /fp:precise /arch:AVX2)
  else()
    target_compile_options(BlueStripeCircuitLab PRIVATE -O3 -fno-math-errno)
  endif()
endif()
