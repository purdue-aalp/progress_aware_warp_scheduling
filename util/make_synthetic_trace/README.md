# Trace Line Extractor

This application reads a program structure JSON file and extracts specific lines from an xz-compressed trace file based on the line ranges specified in the JSON.

## Project Structure

The code has been reorganized into logical modules for better maintainability:

- **`main.py`** - Main entry point that orchestrates the entire process
- **`json_validator.py`** - JSON validation and structure checking
- **`trace_extractor.py`** - Core trace extraction functionality
- **`trace_writer.py`** - Writing synthetic traces to files
- **`cli.py`** - Command-line interface and argument parsing
- **`__init__.py`** - Package initialization and exports

## Usage

### Basic Usage

```bash
# Use default JSON path
python3 main.py

# Specify JSON file path
python3 main.py --json_file path/to/program_structure.json

# Show expected JSON structure
python3 main.py --show-json-structure
```

### Command Line Options

- `--json_file`: Path to the program_structure.json file
- `--softmax_dup`: Number of times to duplicate softmax lines in each warp
- `--softmax_warp`: Number of softmax warps
- `--gemm_dup`: Number of times to duplicate GEMM lines
- `--gemm_warp`: Number of GEMM warps
- `--tb_count`: Number of thread blocks
- `--show-json-structure`: Show expected JSON structure and exit

### Expected JSON Structure

```json
{
  "program_structure": {
    "file": "kernel-4-ctx_0x641267dc1560.no_spinloop_traceg.xz",
    "softmax": {
      "start_lineno": 292,
      "end_lineno": 744
    },
    "gemm": {
      "start_lineno": 40038,
      "end_lineno": 40262
    }
  }
}
```

## Features

- **Comprehensive JSON Validation**: Ensures all required fields are present with correct types
- **Modular Design**: Clean separation of concerns for easier maintenance
- **Error Handling**: Detailed error messages with helpful suggestions
- **Flexible Configuration**: Configurable duplication and warp counts
- **XZ Compression**: Efficient compression of output files

## Dependencies

- Python 3.6+
- `xz` command-line tool for compression/decompression

## Development

The modular structure makes it easy to:
- Add new validation rules in `json_validator.py`
- Extend trace extraction logic in `trace_extractor.py`
- Modify output formats in `trace_writer.py`
- Add new command-line options in `cli.py`

## Migration from Old Structure

The original `extract_trace_lines.py` file has been replaced with this modular structure. All functionality remains the same, but the code is now more organized and maintainable.
