cmake_minimum_required(VERSION 3.22)
project(E26E27Lab VERSION 0.19.0 LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
include(FetchContent)
FetchContent_Declare(JUCE GIT_REPOSITORY https://github.com/juce-framework/JUCE.git GIT_TAG 8.0.6 GIT_SHALLOW TRUE)
FetchContent_MakeAvailable(JUCE)
function(add_variant target code product mode variance)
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
    target_compile_definitions(${target} PRIVATE ENGINE_MODE=${mode} VCA_VARIANCE=${variance} JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0)
    target_link_libraries(${target} PRIVATE juce::juce_audio_utils juce::juce_recommended_config_flags juce::juce_recommended_warning_flags)
endfunction()
add_variant(E26VendorCubic E5Cu "E26 Lab - Vendor Cubic 2x" 0 0)
add_variant(E26VendorLinear E5Li "E26 Lab - Vendor Linear 2x" 1 0)
add_variant(E26VendorPrecision E5Pr "E26 Lab - Vendor Precision 4x" 2 0)
add_variant(E26VendorVariance E6Va "E26 Lab - Gold Can Variance 4x" 2 1)
add_variant(E26VendorVariance1 E6V1 "E26 Lab - Gold Can 1 Percent 4x" 2 2)
add_variant(E26GoldCanPrimary E6G3 "Bus Compressor" 2 3)
add_executable(E26Bench tests/bench.cpp)

add_executable(E26PrimaryBench tests/primary_bench.cpp)

# Native editor/control integration check; the exact production plugin's common code.
juce_add_console_app(E26EditorCheck PRODUCT_NAME "E26 Editor Check")
target_sources(E26EditorCheck PRIVATE tests/editor_check.cpp)
target_compile_definitions(E26EditorCheck PRIVATE JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0)
target_link_libraries(E26EditorCheck PRIVATE E26GoldCanPrimary juce::juce_audio_utils juce::juce_recommended_config_flags)

add_executable(E26GSeriesCheck tests/gseries_switch_test.cpp)

add_executable(E26XLogicCheck tests/xlogic_switch_test.cpp)
add_executable(E26XLogicMeasure tests/xlogic_measure.cpp)

add_executable(E26SidechainHPFCheck tests/sidechain_hpf_test.cpp)

add_executable(E26BlendCheck tests/blend_test.cpp)

add_executable(E26CrushCheck tests/crush_check.cpp)
add_executable(E26CrushBench tests/crush_bench.cpp)
add_executable(E26CrushMeasure tests/crush_measure.cpp)

add_executable(E26CrushAliasCheck tests/crush_aa_check.cpp)
