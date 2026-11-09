# Control Bit Tool

A C++ program for processing GPU trace files and appending SASS control code information. This tool reads CUDA ELF files to extract control codes and appends them to instruction lines in trace files.

## Features

- **CUDA ELF Parsing**: Automatically parses CUDA binary files (.cubin) to extract SASS control codes
- **Trace File Processing**: Processes trace files line by line and appends control code information
- **Control Code Extraction**: Extracts stall cycles, yield bits, write barriers, read barriers, and wait masks
- **File Format Support**: Handles plain text files and LZMA compressed files (.xz, .lzma)
- **Automatic Detection**: Automatically detects input file format and matches output compression
- **Progress Tracking**: Shows progress during file processing
- **Error Handling**: Comprehensive error handling and reporting

## Control Codes Extracted

The tool extracts the following control codes from SASS instructions (bits 41-57):

- **Stall Cycles** (4 bits, 0-15): Number of stall cycles
- **Yield Bit** (1 bit, 0/1): Yield flag
- **Write Barrier** (3 bits, 0-7): Write barrier identifier
- **Read Barrier** (3 bits, 0-7): Read barrier identifier  
- **Wait Mask** (6 bits, 0-63): Bitmask indicating which barriers to wait for

## Dependencies

- **xz-utils**: For LZMA compression/decompression support via command line
- **C++17**: Modern C++ standard required

### Installing Dependencies

On Ubuntu/Debian:
```bash
sudo apt-get install xz-utils
```

On CentOS/RHEL:
```bash
sudo yum install xz
```

## Building

### Using CMake (Recommended)

```bash
mkdir build
cd build
cmake ..
make
```

### Using GNU Make

```bash
make
```

## Usage

```bash
./control_bit_tool <input_file> <output_file> <cuda_elf_file> [--compress|--no-compress]
```

### Arguments

- `input_file`: Input trace file (plain text, .xz, or .lzma)
- `output_file`: Output file path
- `cuda_elf_file`: CUDA ELF file (.cubin) for control code lookup
- `--compress`: Force compression of output file
- `--no-compress`: Force no compression of output file

### Examples

```bash
# Process plain text trace with CUDA ELF
./control_bit_tool input.txt output.txt kernel.cubin

# Process compressed trace with CUDA ELF
./control_bit_tool input.xz output.txt kernel.cubin

# Force compression of output
./control_bit_tool input.txt output.xz kernel.cubin --compress

# Force no compression
./control_bit_tool input.xz output.txt kernel.cubin --no-compress
```

## Output Format

The tool appends five control code fields to each instruction line:

```
<original_instruction_line> <stall_cycles> <yield_bit> <write_barrier> <read_barrier> <wait_mask>
```

For example:
```
0x12345678 0xffff 2 R0 STL R1 R2 0 0 0 0 0
```

If control codes cannot be found for an instruction, all fields are set to zero.

## Implementation Details

### CUDA SASS Backend Integration

The tool integrates the CUDA SASS decoder backend to:
- Parse ELF headers and find CUDA kernel sections
- Decode SASS instructions and extract control codes
- Store control codes indexed by kernel name and instruction offset

### Trace File Processing

The tool processes trace files by:
- Extracting kernel names from trace file headers
- Identifying instruction lines vs. metadata lines
- Extracting PC values from instruction lines (first field)
- Calculating instruction indices by dividing PC by 16 (since each SASS instruction is 16 bytes)
- Looking up control codes for each instruction using the calculated index
- Appending control codes to instruction lines

### Error Handling

The program handles various error conditions:
- File not found or inaccessible
- Invalid CUDA ELF files
- Corrupted trace files
- Memory allocation failures

All errors are reported with descriptive messages.

## Performance

- **Streaming**: Processes files line-by-line without loading entire content into memory
- **Efficient Lookup**: Uses STL containers for fast control code lookup
- **Minimal Overhead**: Direct file operations with minimal processing overhead

## License

This tool is part of the Accel-Sim framework and follows the same licensing terms. 