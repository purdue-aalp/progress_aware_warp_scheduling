cmake_minimum_required(VERSION 3.10)
project(control_bit_tool)

# Set C++ standard
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Create executable
add_executable(control_bit_tool
    main.cc
    trace_io.cc
    cuda_sass/cuda_sass_backend.cpp
)

# Set output directory
set_target_properties(control_bit_tool PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/bin
)

# Install target
install(TARGETS control_bit_tool
    RUNTIME DESTINATION bin
)

# Print configuration info
message(STATUS "Control bit tool configured successfully") 