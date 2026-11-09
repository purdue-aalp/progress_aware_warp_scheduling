NVCC = nvcc
NVCC_FLAGS = -arch=sm_90a -std=c++17 -g -lineinfo
TARGET = simple
SOURCE = simple.cu

all: $(TARGET)

$(TARGET): $(SOURCE)
	$(NVCC) $(NVCC_FLAGS) -o $(TARGET) $(SOURCE)

clean:
	rm -f $(TARGET)

run: $(TARGET)
	./$(TARGET)

.PHONY: all clean run 