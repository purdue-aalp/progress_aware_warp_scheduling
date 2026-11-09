# Barrier Timestamp Extraction Tools

This directory contains Python scripts to extract and analyze barrier timestamps from GPGPU-Sim trace files.

## Scripts

### 1. `extract_barrier_timestamps.py`

Main script that extracts barrier timestamps from trace files and organizes them by warp_id and barrier_id.

**Usage:**
```bash
python extract_barrier_timestamps.py <trace_file> [options]
```

**Options:**
- `-s, --summary`: Print summary to console
- `-o, --output <file>`: Save extracted data to CSV file

**Example:**
```bash
python extract_barrier_timestamps.py temp_traces_fp16_b1_h64_q1024_k1024_d128.txt -s -o barrier_data.csv
```

**Output Format:**
The script creates three time series for each (warp_id, barrier_id) combination:
- **Barrier Arrive** (bar_type=2): Timestamps when warps arrive at barriers
- **Barrier Sync** (bar_type=1): Timestamps when warps synchronize at barriers  
- **Barrier Release**: Timestamps when barriers are released (affects multiple warps)

### 2. `analyze_barrier_data.py`

Analysis script that loads and analyzes the extracted barrier data.

**Usage:**
```bash
python analyze_barrier_data.py <csv_file> [options]
```

**Options:**
- `--plot-warp <id>`: Warp ID to plot timeline for
- `--plot-barrier <id>`: Barrier ID to plot timeline for  
- `--plot-output <file>`: Output file for timeline plot
- `--plot-activity`: Plot multi-warp activity timeline
- `--activity-output <file>`: Output file for activity timeline plot
- `--no-markers`: Disable vertical dashed lines at activity start/end points
- `--duty-start <cycle>`: Start cycle for duty cycle analysis (default: 10000)
- `--duty-end <cycle>`: End cycle for duty cycle analysis (default: 30000)

**Examples:**
```bash
# Analyze barrier data and show summary
python analyze_barrier_data.py barrier_data.csv

# Plot barrier timeline for specific warp and barrier
python analyze_barrier_data.py barrier_data.csv --plot-warp 0 --plot-barrier 164984 --plot-output timeline.png

# Plot multi-warp activity timeline (requires editing dummy data first)
python analyze_barrier_data.py barrier_data.csv --plot-activity --activity-output activity.png

# Plot multi-warp activity timeline without vertical markers (cleaner visualization)
python analyze_barrier_data.py barrier_data.csv --plot-activity --activity-output activity.png --no-markers

# Plot with custom duty cycle analysis range
python analyze_barrier_data.py barrier_data.csv --plot-activity --activity-output activity.png --duty-start 5000 --duty-end 15000
```

## Data Format

The extracted CSV data uses the following format:
```
warp_id,barrier_id,event_type,timestamp
```

Where:
- `event_type`: 1=arrive, 2=sync, 3=release
- `timestamp`: GPU cycle number

## Example Analysis Results

From the sample trace file:
- **16 unique warps** (IDs 0-15)
- **27 unique barriers** (various barrier IDs)
- **391 barrier arrive events**
- **384 barrier sync events**  
- **384 barrier release events**

## Trace File Format

The scripts parse GPGPU-Sim trace lines with the format:
```
GPGPU-Sim Cycle X: BARRIER_SET - Core Y - warp_reaches_barrier - cta_id=Z, warp_id=W, pc=P, thread count=T, bar_id=B, bar_count=C, bar_type=TYPE
```

And barrier release lines:
```
GPGPU-Sim Cycle X: BARRIER_SET - Core Y - barrier released for cta_id=Z, bar_id=B
```

The affected warps for barrier releases are determined from the preceding `barrier_info` line showing `waiting_warps`.

## Dependencies

- Python 3.x
- pandas (for analysis script)
- matplotlib (for plotting, optional)

## Data Structure

The scripts organize data as:
```python
{
    (warp_id, barrier_id): {
        'barrier_arrive': [timestamp1, timestamp2, ...],
        'barrier_sync': [timestamp1, timestamp2, ...], 
        'barrier_release': [timestamp1, timestamp2, ...]
    }
}
```

This structure allows for efficient analysis of barrier synchronization patterns and timing relationships.

## Multi-Warp Activity Timeline Feature

The analysis script includes a multi-warp activity timeline plotting feature that visualizes activity time spans for multiple warps simultaneously.

### How It Works

1. **Activity Spans**: Each activity span is defined by:
   - **Warp ID**: Which warp this activity applies to
   - **Start Event**: A specific barrier event (arrive/sync/release) that marks the beginning
   - **End Event**: A specific barrier event (arrive/sync/release) that marks the end
   - **Label**: Human-readable description of the activity
   - **Color**: Optional color for visualization

2. **Activity Span Definition**: Edit the `define_activity_spans()` function to define your activity spans:

```python
activity_spans = [
    {
        'warp_id': 0,
        'start_barrier_id': 164984,
        'start_event_type': 'barrier_sync',
        'end_barrier_id': 164984,
        'end_event_type': 'barrier_release',
        'label': 'Computation Phase 1',
        'color': '#1f77b4'  # Optional
    },
    {
        'warp_id': 1,
        'start_barrier_id': 164944,
        'start_event_type': 'barrier_sync',
        'end_barrier_id': 164944,
        'end_event_type': 'barrier_release',
        'label': 'Memory Transfer',
        'color': '#ff7f0e'
    },
    # Add more spans...
]
```

3. **Visualization**: The plot shows:
   - **Each warp on a separate row** labeled with "Warp X"
   - **Colored rectangles** representing activity time spans
   - **Start/end markers** as dashed vertical lines (optional, can be disabled with `--no-markers`)

### Usage Example

```bash
# Edit define_activity_spans() in analyze_barrier_data.py first
python analyze_barrier_data.py barrier_data.csv --plot-activity --activity-output multi_warp_activity.png
```

### Notes

- **Multi-warp support**: Activity spans can be defined for multiple warps simultaneously
- Multiple activity spans can overlap or be sequential within and across warps
- Start and end barriers can be different 
- Start and end event types can be different
- **Instantaneous events** are supported (where start_time == end_time)
- Only spans where end_time < start_time are considered invalid and filtered out
- Instantaneous events are given a minimum visual width for visibility
- Each warp is displayed on its own row with clear labeling

## Duty Cycle Analysis

The activity timeline plotting automatically calculates **duty cycle** for each plotted warp.

### How Duty Cycle is Calculated

1. **Time Range**: Analysis is performed over a specified cycle range (default: 10000-30000)
2. **Coverage Calculation**: For each warp, find all activity spans that overlap with the time range
3. **Merge Overlaps**: Overlapping spans are merged to avoid double-counting busy time
4. **Duty Cycle Formula**: `duty_cycle = 1 - (busy_cycles / total_range_cycles)`

### Interpretation

- **Duty Cycle = 0%**: Warp is busy 100% of the time (fully utilized)
- **Duty Cycle = 100%**: Warp is completely idle (never active)
- **Duty Cycle = 30%**: Warp is busy 70% of the time, idle 30%

### Display

- **Console Output**: Detailed breakdown per warp showing covered cycles, busy percentage, and duty cycle
- **Plot Labels**: Duty cycle percentage shown in parentheses next to each warp ID on the y-axis

### Customization

```bash
# Analyze duty cycle for cycles 5000-15000
python analyze_barrier_data.py data.csv --plot-activity --duty-start 5000 --duty-end 15000
```

### Example Output

```
=== DUTY CYCLE ANALYSIS (cycles 10000-30000) ===
Warp 3: 1,815 cycles covered, busy 9.1%, duty cycle 90.9%
Warp 7: 2,885 cycles covered, busy 14.4%, duty cycle 85.6%
Warp 11: 14,044 cycles covered, busy 70.2%, duty cycle 29.8%
Warp 12: 12,902 cycles covered, busy 64.5%, duty cycle 35.5%
```