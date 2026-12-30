cmake_minimum_required(VERSION 3.22)
project(HE_STR VERSION 0.1.0 LANGUAGES C CXX)

# Build only the local SEAL C++ library. Never download dependencies.
set(SEAL_SRC "${CMAKE_CURRENT_SOURCE_DIR}/third_party/SEAL")
if(NOT EXISTS "${SEAL_SRC}/CMakeLists.txt" OR
   NOT EXISTS "${SEAL_SRC}/native/src/seal/seal.h")
    message(FATAL_ERROR
        "Microsoft SEAL source is missing or incomplete. "
        "Place the full source tree in ${SEAL_SRC} so that "
        "third_party/SEAL/CMakeLists.txt exists, then rerun CMake.")
endif()

set(SEAL_BUILD_DEPS OFF)
set(SEAL_USE_MSGSL OFF)
set(SEAL_USE_ZLIB OFF)
set(SEAL_USE_ZSTD OFF)
set(SEAL_USE_INTEL_HEXL OFF)
set(SEAL_BUILD_EXAMPLES OFF)
set(SEAL_BUILD_TESTS OFF)
set(SEAL_BUILD_BENCH OFF)
set(SEAL_BUILD_SEAL_C OFF)
set(BUILD_SHARED_LIBS OFF)
add_subdirectory(third_party/SEAL EXCLUDE_FROM_ALL)

add_library(he_str_core
    src/data.cpp
    src/crypto.cpp
    src/matching.cpp
    src/evaluation.cpp
    src/utils.cpp
)
target_include_directories(he_str_core PUBLIC include)
target_compile_features(he_str_core PUBLIC cxx_std_17)
target_link_libraries(he_str_core PUBLIC SEAL::seal)
if(MSVC)
    target_compile_options(he_str_core PUBLIC /utf-8)
endif()

add_executable(he_str src/main.cpp)
target_link_libraries(he_str PRIVATE he_str_core)

include(CTest)
if(BUILD_TESTING)
    add_executable(he_str_test test/test.cpp)
    target_link_libraries(he_str_test PRIVATE he_str_core)
    add_test(NAME smoke COMMAND he_str_test)

    add_executable(he_str_benchmark test/benchmark.cpp)
    target_link_libraries(he_str_benchmark PRIVATE he_str_core)
endif()
