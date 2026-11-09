# MBarrier to Named Barrier Converter Usage

This Python script converts MBarrier instructions to named barrier instructions in trace files, making them compatible with Accel-Sim and GPGPU-Sim.

## Usage

```bash
python3 mbarrier_converter.py <input_trace_file> [output_trace_file]
```

### Input Files
- `.xz` files: LZMA-compressed trace files (automatically decompressed)
- `.traceg` files: Uncompressed trace files

### Output Files
- **Automatic format matching**: Output uses the same compression format as input
- **Custom output**: Specify output file name with desired compression
- If output file not specified, auto-generates name with `_converted` suffix

### Examples
```bash
# Process compressed file -> compressed output (auto-generated name)
python3 mbarrier_converter.py trace_with_mbarriers.xz
# Output: trace_with_mbarriers_converted.xz

# Process uncompressed file -> uncompressed output (custom name)
python3 mbarrier_converter.py input.traceg output.traceg

# Process compressed file -> uncompressed output (explicit)
python3 mbarrier_converter.py input.trace.xz output.traceg

# Process uncompressed file -> compressed output (explicit)
python3 mbarrier_converter.py input.traceg output.traceg.xz
```

## Features

### Streaming Processing
- **Line-by-line processing**: Low memory usage for large trace files
- **Real-time output**: Results written immediately, no buffering delays
- **Automatic compression**: Seamless .xz compression/decompression support

### MBarrier Instructions → Named Barrier Instructions
- `SYNCS.ARRIVE*` → `BAR.ARV`
- `UTCBAR*` → `BAR.ARV`
- `SYNCS.PHASECHK*` → `BAR.SYNC.DEFER_BLOCKING`

### Spinloop Filtering
Instructions with PC values in the configured spinloop range are removed from the trace.

## Configuration (Hard-coded)

The script currently uses hard-coded configuration values:

```python
# PC range for spinloop instructions to remove
SPINLOOP_RANGE = (0x12e00, 0x14000)

# MBarrier address to thread count mapping
MBARRIER_MAP = {
    0x28468: 160  # 5 warps * 32 threads
}
```

## Output Format

Converted barrier instructions follow this format:
```
PC mask 0 BARRIER_OP 0 0 2 barrier_id thread_count
```

Example:
```
e3f0 ffffffff 0 BAR.ARV 0 0 2 164968 160
```

## Trace Format Compatibility

The converter handles post-processed trace format (output from `post-traces-processing`):
- Processes traces organized by thread blocks and warps
- Preserves all metadata and structural elements
- Compatible with Accel-Sim trace parser format

## Test Files

- `test_input.traceg`: Basic MBarrier conversion test
- `test_spinloop.traceg`: Spinloop filtering test
- Run tests: `python3 mbarrier_converter.py test_input.traceg`

## Requirements

- Python 3.x
- `xz` command-line utility (for .xz file support)

## Performance

- **Streaming design**: Handles files of any size with constant memory usage
- **Compression support**: Native .xz handling without temporary files
- **Immediate output**: No waiting for complete processing to see results 