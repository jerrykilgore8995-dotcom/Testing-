cmake_minimum_required(VERSION 3.24)
project(VM215 VERSION 0.1.0 LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
add_library(VM215Circuit STATIC Circuit.cpp)
set_target_properties(VM215Circuit PROPERTIES POSITION_INDEPENDENT_CODE ON)
add_executable(VM215Measure Measure.cpp)
target_link_libraries(VM215Measure PRIVATE VM215Circuit)
enable_testing()
add_test(NAME VM215SolverSmoke COMMAND VM215Measure --bench)
option(VM215_BUILD_VST3 "Build JUCE VST3" ON)
if(VM215_BUILD_VST3)
 include(FetchContent)
 FetchContent_Declare(JUCE GIT_REPOSITORY https://github.com/juce-framework/JUCE.git GIT_TAG 8.0.13 GIT_SHALLOW TRUE)
 FetchContent_MakeAvailable(JUCE)
 juce_add_plugin(VM215 COMPANY_NAME "Analog Workshop" BUNDLE_ID "audio.analogworkshop.vm215"
  PLUGIN_MANUFACTURER_CODE Anwk PLUGIN_CODE Vm21 IS_SYNTH FALSE NEEDS_MIDI_INPUT FALSE
  NEEDS_MIDI_OUTPUT FALSE IS_MIDI_EFFECT FALSE COPY_PLUGIN_AFTER_BUILD FALSE FORMATS VST3
  PRODUCT_NAME "VM215 Nodal")
 target_sources(VM215 PRIVATE Plugin.cpp)
 target_compile_definitions(VM215 PRIVATE JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0)
 target_link_libraries(VM215 PRIVATE VM215Circuit juce::juce_audio_processors juce::juce_dsp
     juce::juce_recommended_config_flags juce::juce_recommended_warning_flags)
endif()
