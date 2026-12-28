cmake_minimum_required(VERSION 3.22)
project(E26E27Lab VERSION 0.3.0 LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
include(FetchContent)
FetchContent_Declare(JUCE GIT_REPOSITORY https://github.com/juce-framework/JUCE.git GIT_TAG 8.0.6 GIT_SHALLOW TRUE)
FetchContent_MakeAvailable(JUCE)
function(add_variant target code product mode)
    juce_add_plugin(${target}
        COMPANY_NAME "Circuit Dynamics Lab"
        PLUGIN_MANUFACTURER_CODE CdLb
        PLUGIN_CODE ${code}
        PRODUCT_NAME "${product}"
        FORMATS VST3
        IS_SYNTH FALSE
        NEEDS_MIDI_INPUT FALSE
        NEEDS_MIDI_OUTPUT FALSE
        IS_MIDI_EFFECT FALSE
        COPY_PLUGIN_AFTER_BUILD FALSE
        VST3_CATEGORIES Fx Dynamics)
    target_sources(${target} PRIVATE src/plugin.cpp)
    target_compile_definitions(${target} PRIVATE ENGINE_MODE=${mode} JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0)
    target_link_libraries(${target} PRIVATE juce::juce_audio_utils juce::juce_recommended_config_flags juce::juce_recommended_warning_flags)
endfunction()
add_variant(E26Cubic E2Cu "E26 Lab - Cubic" 0)
add_variant(E26Linear E2Li "E26 Lab - Linear" 1)
add_variant(E26Precision E2Pr "E26 Lab - Precision 4x" 2)
add_executable(E26Bench tests/bench.cpp)
