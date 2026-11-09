cmake_minimum_required(VERSION 3.17)

# Project name and version
project(Accel-Sim
        VERSION 1.2.0 
        DESCRIPTION "Accel-Sim" 
        HOMEPAGE_URL https://github.com/accel-sim/accel-sim-framework
        LANGUAGES CXX)

# Specify the C++ standard
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED True)

set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

# Add option to control native architecture optimization
option(USE_NATIVE_ARCH "Use -march=native for compilation" OFF)
option(USE_MOLD_LINKER "Use mold as the linker" OFF)

if($ENV{ACCELSIM_CONFIG} STREQUAL "debug")
    set(CMAKE_BUILD_TYPE Debug)
else()
    set(CMAKE_BUILD_TYPE Release)
endif()

# check envrionment variable string compare
if(${CMAKE_BUILD_TYPE} STREQUAL "Debug")
    add_compile_definitions(DEBUG=1)
    if(USE_NATIVE_ARCH)
        add_compile_options(-Wall -Og -g3 -fPIC -finline-small-functions -march=native)
    else()
        add_compile_options(-Wall -Og -g3 -fPIC -finline-small-functions)
    endif()
else()
    add_compile_definitions(DEBUG=0)
    if(USE_NATIVE_ARCH)
        add_compile_options(-Wall -O3 -g3 -fPIC -march=native)
    else()
        add_compile_options(-Wall -O3 -g3 -fPIC)
    endif()
endif()

# Set mold linker if requested
if(USE_MOLD_LINKER)
    set(CMAKE_EXE_LINKER_FLAGS "${CMAKE_EXE_LINKER_FLAGS} -fuse-ld=mold")
    set(CMAKE_SHARED_LINKER_FLAGS "${CMAKE_SHARED_LINKER_FLAGS} -fuse-ld=mold")
endif()

# run command
execute_process(
    COMMAND git log --abbrev-commit -n 1
    COMMAND head -1
    COMMAND sed -re "s/commit (.*)/\\1/"
    OUTPUT_VARIABLE GIT_COMMIT
    OUTPUT_STRIP_TRAILING_WHITESPACE
    )
execute_process(
    COMMAND git diff --numstat
    COMMAND wc
    COMMAND sed -re "s/^\\s+([0-9]+).*/\\1./"
    OUTPUT_VARIABLE GIT_FILES_CHANGED_A
    OUTPUT_STRIP_TRAILING_WHITESPACE
    )
execute_process(
    COMMAND git diff --numstat --cached
    COMMAND wc
    COMMAND sed -re "s/^\\s+([0-9]+).*/\\1/"
    OUTPUT_VARIABLE GIT_FILES_CHANGED
    OUTPUT_STRIP_TRAILING_WHITESPACE
    )
execute_process(
    COMMAND date +"%y-%m-%d-%H-%M-%S"
    OUTPUT_VARIABLE TIME
    OUTPUT_STRIP_TRAILING_WHITESPACE
    )
string(REPLACE "\"" "" TIME ${TIME})
set(ACCELSIM_BUILD accelsim-commit-${GIT_COMMIT}_modified_${GIT_FILES_CHANGED_A}${GIT_FILES_CHANGED}_${TIME})

file(WRITE ${CMAKE_BINARY_DIR}/accelsim_version.h "const char *g_accelsim_version=\"${ACCELSIM_BUILD}\";")

add_subdirectory($ENV{GPGPUSIM_ROOT})
add_subdirectory(trace-driven)
add_subdirectory(trace-parser)
add_subdirectory(extern/pybind11)


include_directories($ENV{CUDA_INSTALL_PATH}/include)
include_directories($ENV{GPGPUSIM_ROOT}/libcuda)
include_directories($ENV{GPGPUSIM_ROOT}/src)
include_directories(${CMAKE_BINARY_DIR})
include_directories(ISA_Def)
include_directories(trace-driven)
include_directories(trace-parser)


add_executable(accel-sim.out accel-sim.cc main.cc)
target_link_libraries(accel-sim.out PUBLIC cuda ptxsim gpgpusim intersim accelwattch entrypoint)
target_link_libraries(accel-sim.out PUBLIC -lm -lz -pthread)
if(OpenGL_FOUND)
    target_link_libraries(accel-sim.out PUBLIC OpenGL::GL)
endif()
target_link_libraries(accel-sim.out PUBLIC trace-driven trace-parser)

pybind11_add_module(accel_sim ./accel-sim.cc ./python_wrapper/python_wrapper.cc)
target_link_libraries(accel_sim PRIVATE cuda ptxsim gpgpusim intersim accelwattch entrypoint)
target_link_libraries(accel_sim PRIVATE trace-driven trace-parser)

# allow failure for stubgen
add_custom_target(gen_pyi ALL
    COMMAND $ENV{HOME}/.local/bin/stubgen -m accel_sim -o . || (exit 0)
    DEPENDS accel_sim
    WORKING_DIRECTORY ${CMAKE_SOURCE_DIR}
    )


install(TARGETS accel-sim.out DESTINATION ${CMAKE_SOURCE_DIR}/bin/$ENV{ACCELSIM_CONFIG})