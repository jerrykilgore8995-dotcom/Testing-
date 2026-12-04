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

add_executable(Cat22Render benchmarks/Render.cpp)
target_link_libraries(Cat22Render PRIVATE Cat22Circuit)

add_executable(Cat22StereoStress benchmarks/StereoStress.cpp)
target_link_libraries(Cat22StereoStress PRIVATE Cat22Circuit)
