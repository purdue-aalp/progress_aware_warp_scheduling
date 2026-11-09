#!/usr/bin/env python3

import pandas as pd
import matplotlib.pyplot as plt
from collections import defaultdict
import argparse
import numpy as np
import re

def load_barrier_data(csv_file):
    """
    Load barrier data from CSV file into a structured format.
    
    Returns:
        dict: {(warp_id, barrier_id): {
            'barrier_arrive': [timestamps],
            'barrier_sync': [timestamps], 
            'barrier_release': [timestamps]
        }}
    """
    # Read CSV file
    df = pd.read_csv(csv_file, comment='#', names=['warp_id', 'barrier_id', 'event_type', 'timestamp'])
    
    # Organize data
    barrier_data = defaultdict(lambda: {
        'barrier_arrive': [],
        'barrier_sync': [],
        'barrier_release': []
    })
    
    # Map event types to names
    event_map = {1: 'barrier_arrive', 2: 'barrier_sync', 3: 'barrier_release'}
    
    for _, row in df.iterrows():
        warp_id = int(row['warp_id'])
        barrier_id = int(row['barrier_id'])
        event_type = event_map[int(row['event_type'])]
        timestamp = int(row['timestamp'])
        
        barrier_data[(warp_id, barrier_id)][event_type].append(timestamp)
    
    # Sort timestamps for each series
    for key in barrier_data:
        for event_type in ['barrier_arrive', 'barrier_sync', 'barrier_release']:
            barrier_data[key][event_type].sort()
    
    return dict(barrier_data)

def analyze_barrier_patterns(barrier_data):
    """Analyze patterns in the barrier data."""
    
    print("=== BARRIER ANALYSIS ===\n")
    
    # Count warps and barriers
    all_warps = set()
    all_barriers = set()
    
    for (warp_id, barrier_id) in barrier_data.keys():
        all_warps.add(warp_id)
        all_barriers.add(barrier_id)
    
    print(f"Total unique warps: {len(all_warps)}")
    print(f"Warp IDs: {sorted(all_warps)}")
    print(f"\nTotal unique barriers: {len(all_barriers)}")
    print(f"Barrier IDs: {sorted(all_barriers)}")
    
    # Analyze event counts
    total_arrives = sum(len(data['barrier_arrive']) for data in barrier_data.values())
    total_syncs = sum(len(data['barrier_sync']) for data in barrier_data.values())
    total_releases = sum(len(data['barrier_release']) for data in barrier_data.values())
    
    print(f"\n=== EVENT COUNTS ===")
    print(f"Total barrier arrive events: {total_arrives}")
    print(f"Total barrier sync events: {total_syncs}")
    print(f"Total barrier release events: {total_releases}")

def load_fu_utilization_data(fu_csv_file):
    """
    Load FU utilization data from CSV file into a structured format.
    
    Args:
        fu_csv_file: Path to the CSV file with FU utilization data
        
    Returns:
        dict: {fu_type: {'cycles': [timestamps], 'counts': [operation_counts]}}
    """
    print(f"Loading FU utilization data from: {fu_csv_file}")
    
    # Read CSV file
    df = pd.read_csv(fu_csv_file)
    
    # Organize data by FU type
    fu_data = defaultdict(lambda: {
        'cycles': [],
        'counts': []
    })
    
    for _, row in df.iterrows():
        unit = row['unit']
        count = int(row['count'])
        cycle = int(row['cycle'])
        
        fu_data[unit]['cycles'].append(cycle)
        fu_data[unit]['counts'].append(count)
    
    # Sort data by cycle for each FU type
    for fu_type in fu_data:
        # Sort by cycle and maintain corresponding counts
        sorted_data = sorted(zip(fu_data[fu_type]['cycles'], fu_data[fu_type]['counts']))
        fu_data[fu_type]['cycles'] = [cycle for cycle, _ in sorted_data]
        fu_data[fu_type]['counts'] = [count for _, count in sorted_data]
    
    print(f"Loaded data for {len(fu_data)} FU types: {sorted(fu_data.keys())}")
    return dict(fu_data)
    
def plot_warp_activity(barrier_data, activity_spans, output_file=None, show_markers=True, 
                       duty_cycle_start=10000, duty_cycle_end=30000, fu_data=None):
    """
    Plot warp activity timelapse diagram showing activity time spans for multiple warps.
    
    Args:
        barrier_data: Barrier data dictionary
        activity_spans: List of activity span definitions, each containing:
            {
                'warp_id': int,
                'start_barrier_id': int,
                'start_event_type': str,  # 'barrier_arrive', 'barrier_sync', 'barrier_release'
                'end_barrier_id': int,
                'end_event_type': str,
                'label': str,  # optional label for this activity span
                'color': str   # optional color (default: auto-assigned)
            }
        output_file: Optional output file path
        show_markers: Whether to draw vertical dashed lines at start/end points
        duty_cycle_start: Start cycle for duty cycle analysis
        duty_cycle_end: End cycle for duty cycle analysis
    """
    
    # Get unique warp IDs from activity spans
    warp_ids = set(span['warp_id'] for span in activity_spans)
    print(f"\n=== PLOTTING ACTIVITY FOR WARPS: {sorted(warp_ids)} ===")
    
    # Process activity spans
    valid_spans = []
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b', '#e377c2', '#7f7f7f']
    
    for i, span in enumerate(activity_spans):
        warp_id = span['warp_id']
        start_times = []
        end_times = []
        
        # Find start event timestamps
        start_key = (warp_id, span['start_barrier_id'])
        if start_key in barrier_data:
            start_times = barrier_data[start_key].get(span['start_event_type'], [])
        
        # Find end event timestamps  
        end_key = (warp_id, span['end_barrier_id'])
        if end_key in barrier_data:
            end_times = barrier_data[end_key].get(span['end_event_type'], [])
        
        if not start_times:
            print(f"Warning: Warp {warp_id} - No {span['start_event_type']} events found for barrier {span['start_barrier_id']}")
            continue
        if not end_times:
            print(f"Warning: Warp {warp_id} - No {span['end_event_type']} events found for barrier {span['end_barrier_id']}")
            continue
        
        # Smart pairing: for each start time, find the next available end time
        start_times_sorted = sorted(start_times)
        end_times_sorted = sorted(end_times)
        available_end_times = end_times_sorted.copy()
        
        for start_time in start_times_sorted:
            # Find the first end time that occurs at or after the start time
            paired_end_time = None
            for end_time in available_end_times:
                if end_time >= start_time:
                    paired_end_time = end_time
                    available_end_times.remove(end_time)  # Remove to avoid double-pairing
                    break
            
            if paired_end_time is not None:
                valid_spans.append({
                    'warp_id': warp_id,
                    'start': start_time,
                    'end': paired_end_time,
                    'label': span.get('label', f"Activity {i+1}"),
                    'color': span.get('color', colors[i % len(colors)]),
                    'span_index': i
                })
            else:
                print(f"Warning: Warp {warp_id} - No valid end time found for start time {start_time}")
    
    if not valid_spans:
        print("No valid activity spans found to plot")
        return
    
    print(f"Plotting {len(valid_spans)} activity spans")
    
    # Calculate duty cycles for each warp in the specified range
    duty_cycle_range = duty_cycle_end - duty_cycle_start
    
    print(f"\n=== DUTY CYCLE ANALYSIS (cycles {duty_cycle_start}-{duty_cycle_end}) ===")
    
    warp_duty_cycles = {}
    for warp_id in sorted(warp_ids):
        # Collect spans for this warp that overlap with the duty cycle range
        warp_spans = []
        for span in valid_spans:
            if span['warp_id'] == warp_id:
                # Check if span overlaps with duty cycle range
                span_start = max(span['start'], duty_cycle_start)
                span_end = min(span['end'], duty_cycle_end)
                if span_start < span_end:  # Valid overlap
                    warp_spans.append((span_start, span_end))
        
        # Merge overlapping spans to avoid double counting
        if warp_spans:
            warp_spans.sort()  # Sort by start time
            merged_spans = [warp_spans[0]]
            
            for current_start, current_end in warp_spans[1:]:
                last_start, last_end = merged_spans[-1]
                if current_start <= last_end:  # Overlapping or adjacent
                    # Merge spans
                    merged_spans[-1] = (last_start, max(last_end, current_end))
                else:
                    # Non-overlapping span
                    merged_spans.append((current_start, current_end))
            
            # Calculate total covered cycles
            total_covered = sum(end - start for start, end in merged_spans)
        else:
            total_covered = 0
        
        # Calculate duty cycle (fraction of time idle)
        busy_fraction = total_covered / duty_cycle_range
        duty_cycle = 1 - busy_fraction
        warp_duty_cycles[warp_id] = duty_cycle
        
        print(f"Warp {warp_id}: {total_covered:,} cycles covered, busy {busy_fraction:.1%}, duty cycle {duty_cycle:.1%}")
    
    # Create the plot with explicit size
    fig, ax = plt.subplots(figsize=(15, 8))
    
    # Organize spans by warp_id and assign y-positions
    warp_y_positions = {}  # warp_id -> y_position
    warp_height = 2.0  # space allocated per warp
    span_height = 0.8  # height of individual span rectangles
    
    # Assign y-positions to warps
    sorted_warp_ids = sorted(warp_ids)
    for i, warp_id in enumerate(sorted_warp_ids):
        warp_y_positions[warp_id] = i * warp_height
    
    # Add FU utilization row if data is provided
    fu_y_position = None
    fu_height = warp_height  # Give FU row the same height as warp rows
    if fu_data:
        fu_y_position = len(sorted_warp_ids) * warp_height
        print(f"Adding FU utilization row at y-position {fu_y_position} with height {fu_height}")
    
    # Plot activity spans as rectangles
    for span in valid_spans:
        warp_id = span['warp_id']
        y_base = warp_y_positions[warp_id]
        width = span['end'] - span['start']
        
        # For instantaneous events (start == end), give a minimum visible width
        min_width = 50  # minimum width in cycles for visibility
        display_width = max(width, min_width)
        
        # Draw rectangle
        rect = plt.Rectangle((span['start'], y_base - span_height/2), display_width, span_height,
                           facecolor=span['color'], alpha=0.6, 
                           edgecolor='black', linewidth=1)
        ax.add_patch(rect)
        
        # Add label in the middle of the rectangle
        if width == 0:  # Instantaneous event
            mid_x = span['start'] + display_width / 2
        else:
            mid_x = span['start'] + width / 2
        ax.text(mid_x, y_base, span['label'], ha='center', va='center', 
                fontsize=10, weight='bold')
        
        # Add start/end markers (if enabled)
        if show_markers:
            ax.axvline(x=span['start'], color=span['color'], linestyle='--', alpha=0.8)
            if span['end'] != span['start']:  # Only draw end marker if different from start
                ax.axvline(x=span['end'], color=span['color'], linestyle='--', alpha=0.8)
    
    # Plot FU utilization data if provided
    if fu_data and fu_y_position is not None:
        # Filter to only show specific FU types
        selected_fu_types = ['SP', 'SFU', 'NO_ISSUE', ]
        filtered_fu_data = {fu_type: data for fu_type, data in fu_data.items() if fu_type in selected_fu_types}
        
        print(f"Plotting FU utilization data for {len(filtered_fu_data)} selected FU types: {list(filtered_fu_data.keys())}")
        
        # Colors for different FU types
        fu_colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728']
        
        # Calculate y-range for FU utilization within the row
        fu_y_min = fu_y_position - fu_height/2
        fu_y_max = fu_y_position + fu_height/2
        
        for i, (fu_type, data) in enumerate(filtered_fu_data.items()):
            if len(data['cycles']) > 0:
                color = fu_colors[i % len(fu_colors)]
                
                # Normalize counts to fit within the FU row height
                counts = np.array(data['counts'])
                if len(counts) > 0 and np.max(counts) > 0:
                    # Normalize to the FU row height, with some padding
                    normalized_counts = fu_y_min + (counts / np.max(counts)) * (fu_height * 0.8)
                    
                    # Plot line for this FU type (thinner lines, no dots)
                    ax.plot(data['cycles'], normalized_counts, 
                           color=color, linewidth=1, alpha=0.8)
                else:
                    # If all counts are zero, plot at the baseline
                    baseline_y = fu_y_position
                    ax.plot(data['cycles'], [baseline_y] * len(data['cycles']), 
                           color=color, linewidth=0.5, alpha=0.5, linestyle='--')
    
    # Customize plot
    ax.set_xlabel('GPU Cycle', fontsize=12)
    ax.set_ylabel('Warp ID', fontsize=12)
    ax.set_title(f'Multi-Warp Activity Timeline', fontsize=14, weight='bold')
    
    # Set axis limits and labels
    max_y = max(warp_y_positions.values()) if warp_y_positions else 0
    if fu_y_position is not None:
        max_y = max(max_y, fu_y_position)
    ax.set_ylim(-0.5, max_y + 1)
    
    # Set reasonable x-axis limits based on actual data
    all_times = []
    for span in valid_spans:
        all_times.extend([span['start'], span['end']])
    if fu_data:
        for fu_type, data in fu_data.items():
            all_times.extend(data['cycles'])
    if all_times:
        min_time = min(all_times)
        max_time = max(all_times)
        time_range = max_time - min_time
        padding = time_range * 0.05  # 5% padding
        ax.set_xlim(min_time - padding, max_time + padding)
    
    # Set y-axis ticks to show warp IDs with duty cycles and FU utilization
    y_ticks = [warp_y_positions[warp_id] for warp_id in sorted_warp_ids]
    labels = []
    for warp_id in sorted_warp_ids:
        if warp_id in warp_duty_cycles:
            duty_cycle = warp_duty_cycles[warp_id]
            labels.append(f'Warp {warp_id} ({duty_cycle:.1%})')
        else:
            labels.append(f'Warp {warp_id}')
    
    # Add FU utilization tick if present
    if fu_y_position is not None:
        y_ticks.append(fu_y_position)
        labels.append('FU Utilization')
    
    ax.set_yticks(y_ticks)
    ax.set_yticklabels(labels)
    
    ax.grid(True, alpha=0.3)
    
    # Create a separate legend for FU types at the top of the figure
    if fu_data and fu_y_position is not None:
        # Get handles and labels for FU types only
        fu_handles = []
        fu_labels = []
        for i, (fu_type, data) in enumerate(filtered_fu_data.items()):
            if len(data['cycles']) > 0:
                color = fu_colors[i % len(fu_colors)]
                # Create a line for the legend
                line, = ax.plot([], [], color=color, linewidth=1, alpha=0.8)
                fu_handles.append(line)
                fu_labels.append(fu_type)
        
        # Add FU legend at the top
        if fu_handles:
            ax.legend(fu_handles, fu_labels, loc='upper center', bbox_to_anchor=(0.5, 1.02), 
                     ncol=len(fu_handles), frameon=False, fontsize=10)
    
    plt.tight_layout()
    
    if output_file:
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"Warp activity plot saved to: {output_file}")
    else:
        plt.show()

def plot_barrier_timeline(barrier_data, warp_id, barrier_id, output_file=None):
    """Plot timeline for a specific warp and barrier."""
    
    key = (warp_id, barrier_id)
    if key not in barrier_data:
        print(f"No data found for warp {warp_id}, barrier {barrier_id}")
        return
    
    data = barrier_data[key]
    
    plt.figure(figsize=(12, 6))
    
    # Plot different event types
    if data['barrier_arrive']:
        plt.scatter(data['barrier_arrive'], [1]*len(data['barrier_arrive']), 
                   color='blue', marker='o', s=50, label='Barrier Arrive', alpha=0.7)
    
    if data['barrier_sync']:
        plt.scatter(data['barrier_sync'], [2]*len(data['barrier_sync']), 
                   color='green', marker='s', s=50, label='Barrier Sync', alpha=0.7)
    
    if data['barrier_release']:
        plt.scatter(data['barrier_release'], [3]*len(data['barrier_release']), 
                   color='red', marker='^', s=50, label='Barrier Release', alpha=0.7)
    
    plt.yticks([1, 2, 3], ['Arrive', 'Sync', 'Release'])
    plt.xlabel('GPU Cycle')
    plt.ylabel('Event Type')
    plt.title(f'Barrier Timeline - Warp {warp_id}, Barrier {barrier_id}')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    if output_file:
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"Timeline plot saved to: {output_file}")
    else:
        plt.show()

def define_activity_spans():
    """
    Define activity span configurations for warp activity analysis.
    
    Each span defines a time period for warp activity with:
    - warp_id: Which warp this activity span applies to
    - start_barrier_id: Barrier ID whose event marks the start
    - start_event_type: Type of start event ('barrier_arrive', 'barrier_sync', 'barrier_release')
    - end_barrier_id: Barrier ID whose event marks the end
    - end_event_type: Type of end event
    - label: Human-readable label for this activity
    - color: Optional color (will auto-assign if not specified)
    """
    

    activity_spans = [
        {
            'warp_id': 12,
            'start_barrier_id': 164864,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164864,
            'end_event_type': 'barrier_release',
            'label': 'q',
            'color': '#d62728'
        },
        {
            'warp_id': 12,
            'start_barrier_id': 164872,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164872,
            'end_event_type': 'barrier_release',
            'label': 'q',
            'color': '#d62728'
        },
        {
            'warp_id': 12,
            'start_barrier_id': 164896,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164896,
            'end_event_type': 'barrier_release',
            'label': 'k',
            'color': '#d62728'
        },
        {
            'warp_id': 12,
            'start_barrier_id': 164904,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164904,
            'end_event_type': 'barrier_release',
            'label': 'k',
            'color': '#d62728'
        },   
        {
            'warp_id': 12,
            'start_barrier_id': 164912,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164912,
            'end_event_type': 'barrier_release',
            'label': 'k',
            'color': '#d62728'
        },               
        {
            'warp_id': 12,
            'start_barrier_id': 164952,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164952,
            'end_event_type': 'barrier_release',
            'label': '0', # s0
            'color': '#d62728'
        },       
        {
            'warp_id': 12,
            'start_barrier_id': 164968,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164968,
            'end_event_type': 'barrier_release',
            'label': '1', # s1
            'color': '#d62728'
        },
        {
            'warp_id': 12,
            'start_barrier_id': 165024,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165024,
            'end_event_type': 'barrier_release',
            'label': '-', # o0
            'color': '#d62728'
        },
        {
            'warp_id': 12,
            'start_barrier_id': 165032,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165032,
            'end_event_type': 'barrier_release',
            'label': '+', # o1
            'color': '#d62728'
        },
        {
            'warp_id': 0,
            'start_barrier_id': 164944,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164944,
            'end_event_type': 'barrier_release',
            'label': 'm',
            'color': '#d62728'
        },
        {
            'warp_id': 0,
            'start_barrier_id': 164984,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164984,
            'end_event_type': 'barrier_release',
            'label': 'c',
            'color': '#d62728'
        },
        {
            'warp_id': 3,
            'start_barrier_id': 164944,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164944,
            'end_event_type': 'barrier_release',
            'label': 'm',
            'color': '#d62728'
        },
        {
            'warp_id': 3,
            'start_barrier_id': 164984,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164984,
            'end_event_type': 'barrier_release',
            'label': 'c',
            'color': '#d62728'
        },
        {
            'warp_id': 1,
            'start_barrier_id': 164944,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164944,
            'end_event_type': 'barrier_release',
            'label': 'm',
            'color': '#d62728'
        },
        {
            'warp_id': 1,
            'start_barrier_id': 164984,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164984,
            'end_event_type': 'barrier_release',
            'label': 'c',
            'color': '#d62728'
        },
        {
            'warp_id': 2,
            'start_barrier_id': 164944,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164944,
            'end_event_type': 'barrier_release',
            'label': 'm',
            'color': '#d62728'
        },
        {
            'warp_id': 2,
            'start_barrier_id': 164984,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164984,
            'end_event_type': 'barrier_release',
            'label': 'c',
            'color': '#d62728'
        },
        {
            'warp_id': 4,
            'start_barrier_id': 164960,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164960,
            'end_event_type': 'barrier_release',
            'label': 'm',
            'color': '#d62728'
        },
        {
            'warp_id': 4,
            'start_barrier_id': 165000,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165000,
            'end_event_type': 'barrier_release',
            'label': 'c',
            'color': '#d62728'
        },
        {
            'warp_id': 7,
            'start_barrier_id': 164960,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164960,
            'end_event_type': 'barrier_release',
            'label': 'm',
            'color': '#d62728'
        },
        {
            'warp_id': 7,
            'start_barrier_id': 165000,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165000,
            'end_event_type': 'barrier_release',
            'label': 'c',
            'color': '#d62728'
        },
                {
            'warp_id': 4,
            'start_barrier_id': 164960,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164960,
            'end_event_type': 'barrier_release',
            'label': 'm',
            'color': '#d62728'
        },
        {
            'warp_id': 5,
            'start_barrier_id': 165000,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165000,
            'end_event_type': 'barrier_release',
            'label': 'c',
            'color': '#d62728'
        },
        {
            'warp_id': 5,
            'start_barrier_id': 164960,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164960,
            'end_event_type': 'barrier_release',
            'label': 'm',
            'color': '#d62728'
        },
        {
            'warp_id': 6,
            'start_barrier_id': 165000,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165000,
            'end_event_type': 'barrier_release',
            'label': 'c',
            'color': '#d62728'
    },
        {
            'warp_id': 6,
            'start_barrier_id': 164976,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164976,
            'end_event_type': 'barrier_release',
            'label': 's0',
            'color': '#d62728'
        },
        {
            'warp_id': 11,
            'start_barrier_id': 164976,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164976,
            'end_event_type': 'barrier_release',
            'label': 's0',
            'color': '#d62728'
        },
        {
            'warp_id': 11,
            'start_barrier_id': 164992,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164992,
            'end_event_type': 'barrier_release',
            'label': 's1',
            'color': '#d62728'
        },
        {
            'warp_id': 11,
            'start_barrier_id': 165008,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165008,
            'end_event_type': 'barrier_release',
            'label': 'm',
            'color': '#d62728'
        },
        {
            'warp_id': 11,
            'start_barrier_id': 165016,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165016,
            'end_event_type': 'barrier_release',
            'label': 'm',
            'color': '#d62728'
        },
        {
            'warp_id': 11,
            'start_barrier_id': 165056,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165056,
            'end_event_type': 'barrier_release',
            'label': 'e',
            'color': '#d62728'
        },
        {
            'warp_id': 11,
            'start_barrier_id': 165064,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165064,
            'end_event_type': 'barrier_release',
            'label': 'e',
            'color': '#d62728'
        },
        {
            'warp_id': 8,
            'start_barrier_id': 164976,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164976,
            'end_event_type': 'barrier_release',
            'label': 's0',
            'color': '#d62728'
        },
        {
            'warp_id': 8,
            'start_barrier_id': 164992,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164992,
            'end_event_type': 'barrier_release',
            'label': 's1',
            'color': '#d62728'
        },
        {
            'warp_id': 8,
            'start_barrier_id': 165008,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165008,
            'end_event_type': 'barrier_release',
            'label': 'm',
            'color': '#d62728'
        },
        {
            'warp_id': 8,
            'start_barrier_id': 165016,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165016,
            'end_event_type': 'barrier_release',
            'label': 'm',
            'color': '#d62728'
        },
        {
            'warp_id': 8,
            'start_barrier_id': 165056,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165056,
            'end_event_type': 'barrier_release',
            'label': 'e',
            'color': '#d62728'
        },
        {
            'warp_id': 8,
            'start_barrier_id': 165064,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165064,
            'end_event_type': 'barrier_release',
            'label': 'e',
            'color': '#d62728'
        },
        {
            'warp_id': 9,
            'start_barrier_id': 164976,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164976,
            'end_event_type': 'barrier_release',
            'label': 's0',
            'color': '#d62728'
        },
        {
            'warp_id': 9,
            'start_barrier_id': 164992,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164992,
            'end_event_type': 'barrier_release',
            'label': 's1',
            'color': '#d62728'
        },
        {
            'warp_id': 9,
            'start_barrier_id': 165008,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165008,
            'end_event_type': 'barrier_release',
            'label': 'm',
            'color': '#d62728'
        },
        {
            'warp_id': 9,
            'start_barrier_id': 165016,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165016,
            'end_event_type': 'barrier_release',
            'label': 'm',
            'color': '#d62728'
        },
        {
            'warp_id': 9,
            'start_barrier_id': 165056,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165056,
            'end_event_type': 'barrier_release',
            'label': 'e',
            'color': '#d62728'
        },
        {
            'warp_id': 9,
            'start_barrier_id': 165064,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165064,
            'end_event_type': 'barrier_release',
            'label': 'e',
            'color': '#d62728'
        },
        {
            'warp_id': 10,
            'start_barrier_id': 164976,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164976,
            'end_event_type': 'barrier_release',
            'label': 's0',
            'color': '#d62728'
        },
        {
            'warp_id': 10,
            'start_barrier_id': 164992,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 164992,
            'end_event_type': 'barrier_release',
            'label': 's1',
            'color': '#d62728'
        },
        {
            'warp_id': 10,
            'start_barrier_id': 165008,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165008,
            'end_event_type': 'barrier_release',
            'label': 'm',
            'color': '#d62728'
        },
        {
            'warp_id': 10,
            'start_barrier_id': 165016,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165016,
            'end_event_type': 'barrier_release',
            'label': 'm',
            'color': '#d62728'
        },
        {
            'warp_id': 10,
            'start_barrier_id': 165056,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165056,
            'end_event_type': 'barrier_release',
            'label': 'e',
            'color': '#d62728'
        },
        {
            'warp_id': 10,
            'start_barrier_id': 165064,
            'start_event_type': 'barrier_sync',
            'end_barrier_id': 165064,
            'end_event_type': 'barrier_release',
            'label': 'e',
            'color': '#d62728'
        },
    ]

    # Subtract 0x14000 from barrier IDs
    # for span in activity_spans:
    #     span['start_barrier_id'] -= 0x14000
    #     span['end_barrier_id'] -= 0x14000
    
    print(f"Activity spans defined: {len(activity_spans)} spans")
    warp_groups = {}
    for span in activity_spans:
        warp_id = span['warp_id']
        if warp_id not in warp_groups:
            warp_groups[warp_id] = []
        warp_groups[warp_id].append(span)
    
    for warp_id in sorted(warp_groups.keys()):
        print(f"  Warp {warp_id}:")
        for span in warp_groups[warp_id]:
            print(f"    - {span['label']}: {span['start_barrier_id']}({span['start_event_type']}) -> {span['end_barrier_id']}({span['end_event_type']})")
    
    return activity_spans

def main():
    parser = argparse.ArgumentParser(description='Analyze extracted barrier data')
    parser.add_argument('csv_file', help='Input CSV file with barrier data')
    parser.add_argument('--plot-warp', type=int, help='Warp ID to plot timeline for')
    parser.add_argument('--plot-barrier', type=int, help='Barrier ID to plot timeline for')
    parser.add_argument('--plot-output', help='Output file for timeline plot')
    parser.add_argument('--plot-activity', action='store_true', help='Plot multi-warp activity timeline')
    parser.add_argument('--activity-output', help='Output file for activity timeline plot')
    parser.add_argument('--no-markers', action='store_true', help='Disable vertical dashed lines at activity start/end points')
    parser.add_argument('--duty-start', type=int, default=10000, help='Start cycle for duty cycle analysis (default: 10000)')
    parser.add_argument('--duty-end', type=int, default=25000, help='End cycle for duty cycle analysis (default: 30000)')
    parser.add_argument('--fu-util', help='FU utilization CSV file to include in activity plot')
    parser.add_argument('--only-show-partition-0', action='store_true', help='Only show warps from partition 0 (exclude warps 1, 2, 3, 5, 6, 7, 9, 10, 11)')
    
    args = parser.parse_args()
    
    print(f"Loading barrier data from: {args.csv_file}")
    barrier_data = load_barrier_data(args.csv_file)
    
    # Run analysis
    analyze_barrier_patterns(barrier_data)
    
    # Plot barrier timeline if requested
    if args.plot_warp is not None and args.plot_barrier is not None:
        plot_barrier_timeline(barrier_data, args.plot_warp, args.plot_barrier, args.plot_output)
    
    # Plot multi-warp activity timeline if requested
    if args.plot_activity:
        activity_spans = define_activity_spans()

        # Filter out activity spans for warps 1, 2, 3, 5, 6, 7, 9, 10, 11 if --only-show-partition-0 is specified
        if args.only_show_partition_0:
            activity_spans = [span for span in activity_spans if span['warp_id'] not in [1, 2, 3, 5, 6, 7, 9, 10, 11, 13, 14, 15]]
            print(f"Filtered activity spans (excluding warps 1, 2, 3, 5, 6, 7, 9, 10, 11, 13, 14, 15): {len(activity_spans)} spans remaining")
        else:
            print(f"Using all activity spans: {len(activity_spans)} spans")

        show_markers = not args.no_markers  # Default True, False if --no-markers flag is used
        
        # Load FU utilization data if provided
        fu_data = None
        if args.fu_util:
            fu_data = load_fu_utilization_data(args.fu_util)
        
        plot_warp_activity(barrier_data, activity_spans, args.activity_output, show_markers, 
                          args.duty_start, args.duty_end, fu_data)
    
    return barrier_data

if __name__ == "__main__":
    main()