# SPDX-License-Identifier: GPL-3.0-or-later
# bc250bench.exe, Win Game Benchmark's scenes for the GPU driver. tools/build_release.py builds it for a release. By hand,
# for the app from the checkout, which finds it in target\Release:
#   cmake -S . -B target -A x64
#   cmake --build target --config Release
cmake_minimum_required(VERSION 3.24)
project(bc250bench LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
# The C++ runtime inside the program: the board needs no Visual C++ redistributable for it
set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")

add_executable(bc250bench main.cpp)
target_compile_definitions(bc250bench PRIVATE UNICODE _UNICODE NOMINMAX WIN32_LEAN_AND_MEAN)
target_link_libraries(bc250bench PRIVATE d3d12 dxgi d3dcompiler)
if(MSVC)
  target_compile_options(bc250bench PRIVATE /W4 /permissive- /utf-8)
endif()
