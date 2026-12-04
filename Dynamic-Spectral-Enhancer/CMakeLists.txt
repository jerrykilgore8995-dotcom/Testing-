cmake_minimum_required(VERSION 3.20)
project(DynamicSpectralEnhancer LANGUAGES CXX)

set(CAT22_DECK "" CACHE FILEPATH "Generated Cat22Deck.h from the local SPICE models")
if(NOT EXISTS "${CAT22_DECK}")
    message(FATAL_ERROR "Run scripts/generate_nodal_deck.py first, then pass -DCAT22_DECK=/path/to/Cat22Deck.h")
endif()
get_filename_component(CAT22_DECK_DIR "${CAT22_DECK}" DIRECTORY)

add_library(Cat22Circuit STATIC src/solver/Cat22.cpp)
target_compile_features(Cat22Circuit PUBLIC cxx_std_20)
target_include_directories(Cat22Circuit PUBLIC src/solver PRIVATE "${CAT22_DECK_DIR}")

option(CAT22_ENABLE_DEVICE_LOOKUP "Evaluate the Cat. 22 BJT laws with cubic Hermite tables" OFF)
if(CAT22_ENABLE_DEVICE_LOOKUP)
    target_compile_definitions(Cat22Circuit PRIVATE DSE_DEVICE_LOOKUP=1)
endif()

option(CAT22_ENABLE_AVX2 "Enable the packed four-band kernels on AVX2 processors" OFF)
if(CAT22_ENABLE_AVX2)
    if(MSVC)
        target_compile_options(Cat22Circuit PRIVATE /arch:AVX2)
    else()
        target_compile_options(Cat22Circuit PRIVATE -mavx2 -mfma)
    endif()
endif()

set(CAT22_EXPERIMENTAL_DEFECT "" CACHE FILEPATH "Optional NativeDefect.h for the offline native-rate experiment")
if(CAT22_EXPERIMENTAL_DEFECT)
    if(NOT EXISTS "${CAT22_EXPERIMENTAL_DEFECT}")
        message(FATAL_ERROR "Generate a trapezoidal NativeDefect.h with fit-native-defect.py")
    endif()
    target_compile_definitions(Cat22Circuit PRIVATE DSE_NATIVE_DEFECT="${CAT22_EXPERIMENTAL_DEFECT}")
endif()

add_executable(Cat22Render benchmarks/Render.cpp)
target_link_libraries(Cat22Render PRIVATE Cat22Circuit)

add_executable(Cat22StereoStress benchmarks/StereoStress.cpp)
target_link_libraries(Cat22StereoStress PRIVATE Cat22Circuit)

add_executable(Cat22LinearReference benchmarks/LinearReference.cpp)
target_link_libraries(Cat22LinearReference PRIVATE Cat22Circuit)
