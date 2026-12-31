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
option(BUILD_FACTORY125_SELECTED_CANDIDATE "Build separate experimental FD333 leakage/FET candidate" OFF)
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
  if(BUILD_FACTORY125_SELECTED_CANDIDATE)
    set(BLUE_PRODUCT "1176 Blue Stripe Candidate")
    set(BLUE_BUNDLE "org.circuitlab.bluestripe.candidate")
    set(BLUE_CODE BsaC)
  else()
    set(BLUE_PRODUCT "1176 Blue Stripe")
    set(BLUE_BUNDLE "org.circuitlab.bluestripe")
    set(BLUE_CODE BsaA)
  endif()
  juce_add_plugin(BlueStripeCircuitLab
    COMPANY_NAME "Circuit Lab"
    BUNDLE_ID "${BLUE_BUNDLE}"
    PLUGIN_MANUFACTURER_CODE Clab
    PLUGIN_CODE ${BLUE_CODE}
    FORMATS VST3
    PRODUCT_NAME "${BLUE_PRODUCT}"
    IS_SYNTH FALSE
    NEEDS_MIDI_INPUT FALSE
    NEEDS_MIDI_OUTPUT FALSE
    COPY_PLUGIN_AFTER_BUILD FALSE
    VST3_CATEGORIES Fx Dynamics)
  target_sources(BlueStripeCircuitLab PRIVATE plugin/Plugin.cpp)
  target_include_directories(BlueStripeCircuitLab PRIVATE realtime)
  target_link_libraries(BlueStripeCircuitLab PRIVATE FaceplateAssets juce::juce_audio_utils juce::juce_audio_processors juce::juce_gui_basics juce::juce_recommended_config_flags juce::juce_recommended_lto_flags)
  target_compile_definitions(BlueStripeCircuitLab PRIVATE JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0)
  if(BUILD_FACTORY125_SELECTED_CANDIDATE)
    target_compile_definitions(BlueStripeCircuitLab PRIVATE REVA_FACTORY125_SELECTED_FD333=1)
  endif()
  if(MSVC)
    target_compile_options(BlueStripeCircuitLab PRIVATE /O2 /fp:precise /arch:AVX2)
  else()
    target_compile_options(BlueStripeCircuitLab PRIVATE -O3 -fno-math-errno)
  endif()
endif()
