#!/usr/bin/env python3

import re
from collections import defaultdict
import argparse

def extract_barrier_timestamps(trace_file):
    """
    Extract barrier timestamps from trace file.
    
    Returns:
        dict: {(warp_id, barrier_id): {
            'barrier_arrive': [timestamps],
            'barrier_sync': [timestamps], 
            'barrier_release': [timestamps]
        }}
    """
    
    # Dictionary to store time series for each (warp_id, barrier_id) combination
    barrier_data = defaultdict(lambda: {
        'barrier_arrive': [],
        'barrier_sync': [],
        'barrier_release': []
    })
    
    # Regular expressions to parse the log lines
    barrier_line_pattern = re.compile(
        r'GPGPU-Sim Cycle (\d+): BARRIER_SET.*?warp_reaches_barrier.*?warp_id[:=](\d+).*?bar_id[:=](\d+).*?bar_type[:=](\d+)'
    )
    
    barrier_info_pattern = re.compile(
        r'GPGPU-Sim Cycle (\d+): BARRIER_SET.*?barrier_info.*?bar_id[:=](\d+).*?waiting_warps[:=]\[(.*?)\]'
    )
    
    barrier_release_pattern = re.compile(
        r'GPGPU-Sim Cycle (\d+): BARRIER_SET.*?barrier released.*?bar_id[:=](\d+)'
    )
    
    with open(trace_file, 'r') as f:
        lines = f.readlines()
    
    # Process each line
    for i, line in enumerate(lines):
        line = line.strip()
        
        # Skip lines that don't start with the expected pattern
        if not line.startswith('GPGPU-Sim Cycle') or 'BARRIER_SET' not in line:
            continue
            
        # Check for barrier arrive/sync events
        barrier_match = barrier_line_pattern.search(line)
        if barrier_match:
            cycle = int(barrier_match.group(1))
            warp_id = int(barrier_match.group(2))
            barrier_id = int(barrier_match.group(3))
            bar_type = int(barrier_match.group(4))
            
            if bar_type == 1:  # barrier sync
                barrier_data[(warp_id, barrier_id)]['barrier_sync'].append(cycle)
            elif bar_type == 2:  # barrier arrive
                barrier_data[(warp_id, barrier_id)]['barrier_arrive'].append(cycle)
            continue
        
        # Check for barrier release events
        release_match = barrier_release_pattern.search(line)
        if release_match:
            cycle = int(release_match.group(1))
            barrier_id = int(release_match.group(2))
            
            # Look for barrier_info line in the same cycle to find affected warps
            # Usually it's the line right before the release
            affected_warps = []
            
            # Search backwards from current line to find matching barrier_info
            for j in range(i-1, max(0, i-10), -1):
                prev_line = lines[j].strip()
                info_match = barrier_info_pattern.search(prev_line)
                if info_match:
                    info_cycle = int(info_match.group(1))
                    info_barrier_id = int(info_match.group(2))
                    
                    # If it's the same cycle and barrier_id, extract waiting warps
                    if info_cycle == cycle and info_barrier_id == barrier_id:
                        warp_list_str = info_match.group(3).strip()
                        if warp_list_str:
                            # Parse warp list, handling trailing commas
                            warp_strs = [w.strip().rstrip(',') for w in warp_list_str.split(',') if w.strip().rstrip(',')]
                            affected_warps = [int(w) for w in warp_strs if w.isdigit()]
                        break
            
            # Add release timestamp for all affected warps
            for warp_id in affected_warps:
                barrier_data[(warp_id, barrier_id)]['barrier_release'].append(cycle)
    
    return dict(barrier_data)

def print_summary(barrier_data):
    """Print a summary of the extracted data."""
    print(f"Extracted barrier data for {len(barrier_data)} (warp_id, barrier_id) combinations:")
    print()
    
    # Sort by warp_id, then barrier_id for consistent output
    sorted_keys = sorted(barrier_data.keys())
    
    for (warp_id, barrier_id) in sorted_keys:
        data = barrier_data[(warp_id, barrier_id)]
        print(f"Warp {warp_id}, Barrier {barrier_id}:")
        print(f"  Barrier Arrive:  {len(data['barrier_arrive'])} events")
        print(f"  Barrier Sync:    {len(data['barrier_sync'])} events") 
        print(f"  Barrier Release: {len(data['barrier_release'])} events")
        
        # Show first few timestamps as examples
        for event_type in ['barrier_arrive', 'barrier_sync', 'barrier_release']:
            if data[event_type]:
                timestamps = data[event_type][:5]  # First 5 timestamps
                more_str = f" (+ {len(data[event_type]) - 5} more)" if len(data[event_type]) > 5 else ""
                print(f"    {event_type} examples: {timestamps}{more_str}")
        print()

def save_to_file(barrier_data, output_file):
    """Save the barrier data to a file in a readable format."""
    with open(output_file, 'w') as f:
        f.write("# Barrier Timestamp Data\n")
        f.write("# Format: warp_id,barrier_id,event_type,timestamp\n")
        f.write("# event_type: arrive=1, sync=2, release=3\n\n")
        
        # Sort by warp_id, then barrier_id for consistent output
        sorted_keys = sorted(barrier_data.keys())
        
        for (warp_id, barrier_id) in sorted_keys:
            data = barrier_data[(warp_id, barrier_id)]
            
            # Write arrive events
            for timestamp in data['barrier_arrive']:
                f.write(f"{warp_id},{barrier_id},1,{timestamp}\n")
                
            # Write sync events  
            for timestamp in data['barrier_sync']:
                f.write(f"{warp_id},{barrier_id},2,{timestamp}\n")
                
            # Write release events
            for timestamp in data['barrier_release']:
                f.write(f"{warp_id},{barrier_id},3,{timestamp}\n")

def main():
    parser = argparse.ArgumentParser(description='Extract barrier timestamps from GPGPU-Sim trace file')
    parser.add_argument('trace_file', help='Input trace file')
    parser.add_argument('-o', '--output', help='Output file (optional)')
    parser.add_argument('-s', '--summary', action='store_true', help='Print summary to console')
    
    args = parser.parse_args()
    
    print(f"Processing trace file: {args.trace_file}")
    barrier_data = extract_barrier_timestamps(args.trace_file)
    
    if args.summary:
        print_summary(barrier_data)
    
    if args.output:
        save_to_file(barrier_data, args.output)
        print(f"Barrier data saved to: {args.output}")
    
    return barrier_data

if __name__ == "__main__":
    main()