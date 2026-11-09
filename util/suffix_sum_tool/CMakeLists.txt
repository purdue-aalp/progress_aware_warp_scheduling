cmake_minimum_required(VERSION 3.10)
project(suffix_sum_tool)

# Set C++ standard
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Create executable
add_executable(suffix_sum_tool
    main.cc
    trace_io.cc
    barrier_config.cc
)

# Set output directory
set_target_properties(suffix_sum_tool PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/bin
)

# Install target
install(TARGETS suffix_sum_tool
    RUNTIME DESTINATION bin
)

# Print configuration info
message(STATUS "Suffix sum tool configured successfully") 