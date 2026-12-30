cmake_minimum_required(VERSION 3.22)
project(HE_STR VERSION 0.1.0 LANGUAGES CXX)

find_package(SEAL CONFIG REQUIRED)

add_library(he_str_core
    src/data.cpp
    src/crypto.cpp
    src/matching.cpp
    src/evaluation.cpp
    src/utils.cpp
)
target_include_directories(he_str_core PUBLIC include)
target_compile_features(he_str_core PUBLIC cxx_std_17)
if(TARGET SEAL::seal)
    target_link_libraries(he_str_core PUBLIC SEAL::seal)
else()
    target_link_libraries(he_str_core PUBLIC SEAL::seal_shared)
endif()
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
