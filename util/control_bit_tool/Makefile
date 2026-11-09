# Makefile for control_bit_tool program

# Compiler and flags
CXX = g++
CXXFLAGS = -std=c++17 -Wall -Wextra -O3
LDFLAGS =

# Target executable
TARGET = control_bit_tool

# Source files
SOURCES = main.cc trace_io.cc cuda_sass/cuda_sass_backend.cpp
OBJECTS = $(SOURCES:.cc=.o)
OBJECTS := $(OBJECTS:.cpp=.o)

# Default target
all: $(TARGET)

# Build the executable
$(TARGET): $(OBJECTS)
	$(CXX) $(OBJECTS) -o $(TARGET) $(LDFLAGS)

# Compile source files
%.o: %.cc
	$(CXX) $(CXXFLAGS) -c $< -o $@

%.o: %.cpp
	$(CXX) $(CXXFLAGS) -c $< -o $@

# Clean build artifacts
clean:
	rm -f $(OBJECTS) $(TARGET)

# Install target (optional)
install: $(TARGET)
	install -m 755 $(TARGET) /usr/local/bin/

# Uninstall target
uninstall:
	rm -f /usr/local/bin/$(TARGET)

# Check if xz command is available
check-deps:
	@echo "Checking dependencies..."
	@which xz > /dev/null || (echo "Error: xz command not found. Please install xz-utils package." && exit 1)
	@echo "Dependencies OK"

# Build with dependency check
build: check-deps $(TARGET)

# Help target
help:
	@echo "Available targets:"
	@echo "  all        - Build the control_bit_tool executable (default)"
	@echo "  build      - Check dependencies and build"
	@echo "  clean      - Remove build artifacts"
	@echo "  install    - Install to /usr/local/bin/"
	@echo "  uninstall  - Remove from /usr/local/bin/"
	@echo "  check-deps - Check if required dependencies are available"
	@echo "  help       - Show this help message"

.PHONY: all clean install uninstall check-deps build help 