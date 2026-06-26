cmake_minimum_required(VERSION 3.18)
project(vol_engine CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# ── Release optimisations ─────────────────────────────────────────────────────
if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release)
endif()

if(MSVC)
    add_compile_options(/O2 /W4)
else()
    add_compile_options(-O3 -Wall -Wextra -march=native)
endif()

# ── Find Python + pybind11 ────────────────────────────────────────────────────
find_package(Python3 REQUIRED COMPONENTS Interpreter Development)

# Fetch pybind11 automatically if not installed
include(FetchContent)
FetchContent_Declare(
    pybind11
    GIT_REPOSITORY https://github.com/pybind/pybind11.git
    GIT_TAG        v2.12.0
)
FetchContent_MakeAvailable(pybind11)

# ── Core library (no Python dependency) ──────────────────────────────────────
# Build the maths as a plain static lib so it can be unit-tested without Python.
add_library(vol_core STATIC
    volatility.cpp
    position_sizer.cpp
    backtest_engine.cpp
)
target_include_directories(vol_core PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})

# ── Python extension module ───────────────────────────────────────────────────
pybind11_add_module(vol_engine bindings.cpp)
target_link_libraries(vol_engine PRIVATE vol_core)

# ── Install to project root so Python can import it ──────────────────────────
install(TARGETS vol_engine DESTINATION ${CMAKE_SOURCE_DIR}/..)

# ── Optional: standalone C++ tests ───────────────────────────────────────────
option(BUILD_TESTS "Build C++ unit tests" OFF)
if(BUILD_TESTS)
    enable_testing()
    add_subdirectory(tests)
endif()
