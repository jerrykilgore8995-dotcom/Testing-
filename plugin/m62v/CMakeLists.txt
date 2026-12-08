cmake_minimum_required(VERSION 3.24)
project(M62V VERSION 0.2.0 LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(M62VCircuit STATIC Circuit.cpp)
set_target_properties(M62VCircuit PROPERTIES POSITION_INDEPENDENT_CODE ON)
if(CMAKE_CXX_COMPILER_ID MATCHES "Clang|GNU")
    target_compile_options(M62VCircuit PRIVATE -fno-math-errno)
endif()

add_executable(M62VMeasure Measure.cpp)
target_link_libraries(M62VMeasure PRIVATE M62VCircuit)
enable_testing()
add_test(NAME M62VStereoBudget COMMAND M62VMeasure --bench)

option(M62V_BUILD_VST3 "Build the JUCE plug-in" ON)
if(M62V_BUILD_VST3)
    include(FetchContent)
    FetchContent_Declare(JUCE
        GIT_REPOSITORY https://github.com/juce-framework/JUCE.git
        GIT_TAG 8.0.13
        GIT_SHALLOW TRUE)
    FetchContent_MakeAvailable(JUCE)

    juce_add_plugin(M62V
        COMPANY_NAME "Analog Workshop"
        BUNDLE_ID "audio.analogworkshop.m62v"
        PLUGIN_MANUFACTURER_CODE "Anwk"
        PLUGIN_CODE "M62V"
        IS_SYNTH FALSE
        NEEDS_MIDI_INPUT FALSE
        NEEDS_MIDI_OUTPUT FALSE
        IS_MIDI_EFFECT FALSE
        COPY_PLUGIN_AFTER_BUILD FALSE
        FORMATS VST3
        PRODUCT_NAME "M62V Audio Level Controller")
    target_sources(M62V PRIVATE Plugin.cpp)
    target_compile_definitions(M62V PRIVATE JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0 JUCE_DISPLAY_SPLASH_SCREEN=0)
    target_link_libraries(M62V PRIVATE M62VCircuit juce::juce_audio_processors
        juce::juce_recommended_config_flags juce::juce_recommended_warning_flags)
endif()
