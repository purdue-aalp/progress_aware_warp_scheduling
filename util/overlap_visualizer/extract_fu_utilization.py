#!/usr/bin/env python3

import pandas as pd
import matplotlib.pyplot as plt
from collections import defaultdict
import argparse
import re

def load_fu_utilization_data(trace_file):
    """
    Load FU utilization data from trace file into a structured format.
    
    Args:
        trace_file: Path to the trace file containing FU utilization data
        
    Returns:
        dict: {(core_id, fu_type): {
            'cycles': [timestamps],
            'counts': [operation_counts]
        }}
    """
    # Pattern to match FU utilization lines
    # Format: GPGPU-Sim Cycle <cycle>: F_ISSU_COUNT - Core <core> - FU <unit> issued <count> ops in the last 64 shader cycles
    pattern = r'GPGPU-Sim Cycle (\d+): F_ISSU_COUNT - Core (\d+) - FU (\w+)\s+issued (\d+) ops in the last 64 shader cycles'
    
    # Organize data by (core_id, fu_type)
    fu_data = defaultdict(lambda: {
        'cycles': [],
        'counts': []
    })
    
    print(f"Loading FU utilization data from: {trace_file}")
    
    with open(trace_file, 'r') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            
            # Skip empty lines and comments
            if not line or line.startswith('#'):
                continue
            
            # Try to match the pattern
            match = re.match(pattern, line)
            if match:
                cycle = int(match.group(1))
                core_id = int(match.group(2))
                fu_type = match.group(3)
                count = int(match.group(4))
                
                key = (core_id, fu_type)
                fu_data[key]['cycles'].append(cycle)
                fu_data[key]['counts'].append(count)
            else:
                # Skip lines that don't match the pattern (irrelevant lines)
                continue
    
    # Sort data by cycle for each FU type
    for key in fu_data:
        # Sort by cycle and maintain corresponding counts
        sorted_data = sorted(zip(fu_data[key]['cycles'], fu_data[key]['counts']))
        fu_data[key]['cycles'] = [cycle for cycle, _ in sorted_data]
        fu_data[key]['counts'] = [count for _, count in sorted_data]
    
    print(f"Loaded data for {len(fu_data)} unique (core, FU) combinations")
    return dict(fu_data)

def analyze_fu_patterns(fu_data):
    """Analyze patterns in the FU utilization data."""
    
    print("=== FU UTILIZATION ANALYSIS ===\n")
    
    # Count cores and FU types
    all_cores = set()
    all_fu_types = set()
    
    for (core_id, fu_type) in fu_data.keys():
        all_cores.add(core_id)
        all_fu_types.add(fu_type)
    
    print(f"Total unique cores: {len(all_cores)}")
    print(f"Core IDs: {sorted(all_cores)}")
    print(f"\nTotal unique FU types: {len(all_fu_types)}")
    print(f"FU types: {sorted(all_fu_types)}")
    
    # Analyze utilization patterns
    print(f"\n=== UTILIZATION STATISTICS ===")
    
    for (core_id, fu_type) in sorted(fu_data.keys()):
        data = fu_data[(core_id, fu_type)]
        total_cycles = len(data['cycles'])
        total_ops = sum(data['counts'])
        avg_utilization = total_ops / total_cycles if total_cycles > 0 else 0
        max_utilization = max(data['counts']) if data['counts'] else 0
        
        print(f"Core {core_id} - {fu_type}: {total_cycles} cycles, {total_ops} total ops, "
              f"avg {avg_utilization:.2f} ops/cycle, max {max_utilization} ops/cycle")

def export_to_csv(fu_data, output_file):
    """
    Export FU utilization data to CSV format with columns: unit, count, cycle.
    
    Args:
        fu_data: FU utilization data dictionary
        output_file: Output CSV file path
    """
    print(f"\nExporting data to CSV: {output_file}")
    
    # Prepare data for CSV export
    rows = []
    for (core_id, fu_type) in fu_data.keys():
        data = fu_data[(core_id, fu_type)]
        for cycle, count in zip(data['cycles'], data['counts']):
            # Create unit identifier as just the FU type
            unit = fu_type
            rows.append({
                'unit': unit,
                'count': count,
                'cycle': cycle
            })
    
    # Create DataFrame and sort by cycle, then by unit
    df = pd.DataFrame(rows)
    df = df.sort_values(['cycle', 'unit'])
    
    # Write to CSV
    df.to_csv(output_file, index=False)
    print(f"Exported {len(rows)} data points to {output_file}")
    
    return df

def plot_fu_utilization(fu_data, output_file=None, core_id=None, fu_types=None):
    """
    Plot FU utilization over time.
    
    Args:
        fu_data: FU utilization data dictionary
        output_file: Optional output file path for the plot
        core_id: Optional core ID to filter (if None, plot all cores)
        fu_types: Optional list of FU types to filter (if None, plot all types)
    """
    
    # Filter data based on parameters
    filtered_data = {}
    for (core, fu_type) in fu_data.keys():
        if core_id is not None and core != core_id:
            continue
        if fu_types is not None and fu_type not in fu_types:
            continue
        filtered_data[(core, fu_type)] = fu_data[(core, fu_type)]
    
    if not filtered_data:
        print("No data to plot after filtering")
        return
    
    print(f"\n=== PLOTTING FU UTILIZATION ===")
    print(f"Plotting data for {len(filtered_data)} FU types")
    
    # Create the plot
    fig, ax = plt.subplots(figsize=(15, 8))
    
    # Colors for different FU types
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b', '#e377c2', '#7f7f7f']
    
    for i, ((core_id, fu_type), data) in enumerate(filtered_data.items()):
        color = colors[i % len(colors)]
        label = fu_type
        
        ax.plot(data['cycles'], data['counts'], 
                color=color, linewidth=1.5, label=label, alpha=0.8)
    
    ax.set_xlabel('GPU Cycle', fontsize=12)
    ax.set_ylabel('Operations Issued', fontsize=12)
    ax.set_title('FU Utilization Over Time', fontsize=14, weight='bold')
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    if output_file:
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"FU utilization plot saved to: {output_file}")
    else:
        plt.show()

def plot_heatmap(fu_data, output_file=None, core_id=None):
    """
    Create a heatmap showing FU utilization across different FU types and time.
    
    Args:
        fu_data: FU utilization data dictionary
        output_file: Optional output file path for the plot
        core_id: Optional core ID to filter (if None, use first available core)
    """
    
    # Determine which core to use
    if core_id is None:
        available_cores = set(core for core, _ in fu_data.keys())
        if not available_cores:
            print("No data available for heatmap")
            return
        core_id = min(available_cores)
    
    # Filter data for the specified core
    core_data = {}
    for (core, fu_type) in fu_data.keys():
        if core == core_id:
            core_data[fu_type] = fu_data[(core, fu_type)]
    
    if not core_data:
        print(f"No data available for core {core_id}")
        return
    
    print(f"\n=== CREATING HEATMAP FOR CORE {core_id} ===")
    
    # Get all cycles and FU types
    all_cycles = set()
    for data in core_data.values():
        all_cycles.update(data['cycles'])
    
    all_cycles = sorted(all_cycles)
    fu_types = sorted(core_data.keys())
    
    # Create matrix for heatmap
    heatmap_data = []
    for fu_type in fu_types:
        row = []
        data = core_data[fu_type]
        cycle_to_count = dict(zip(data['cycles'], data['counts']))
        
        for cycle in all_cycles:
            row.append(cycle_to_count.get(cycle, 0))
        heatmap_data.append(row)
    
    # Create the heatmap
    fig, ax = plt.subplots(figsize=(15, 8))
    
    im = ax.imshow(heatmap_data, cmap='YlOrRd', aspect='auto', interpolation='nearest')
    
    # Set labels
    ax.set_xticks(range(len(all_cycles)))
    ax.set_xticklabels(all_cycles, rotation=45)
    ax.set_yticks(range(len(fu_types)))
    ax.set_yticklabels(fu_types)
    
    ax.set_xlabel('GPU Cycle', fontsize=12)
    ax.set_ylabel('FU Type', fontsize=12)
    ax.set_title(f'FU Utilization Heatmap - Core {core_id}', fontsize=14, weight='bold')
    
    # Add colorbar
    cbar = plt.colorbar(im, ax=ax)
    cbar.set_label('Operations Issued', fontsize=12)
    
    plt.tight_layout()
    
    if output_file:
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"FU utilization heatmap saved to: {output_file}")
    else:
        plt.show()

def main():
    parser = argparse.ArgumentParser(description='Extract and analyze FU utilization data from trace files')
    parser.add_argument('trace_file', help='Input trace file with FU utilization data')
    parser.add_argument('--output', '-o', help='Output CSV file path')
    parser.add_argument('--plot', action='store_true', help='Generate utilization plot')
    parser.add_argument('--plot-output', help='Output file for utilization plot')
    parser.add_argument('--heatmap', action='store_true', help='Generate utilization heatmap')
    parser.add_argument('--heatmap-output', help='Output file for heatmap plot')
    parser.add_argument('--core', type=int, help='Core ID to filter for plotting')
    parser.add_argument('--fu-types', nargs='+', help='FU types to filter for plotting')
    
    args = parser.parse_args()
    
    # Load FU utilization data
    fu_data = load_fu_utilization_data(args.trace_file)
    
    if not fu_data:
        print("No FU utilization data found in the trace file")
        return
    
    # Run analysis
    analyze_fu_patterns(fu_data)
    
    # Export to CSV if requested
    if args.output:
        export_to_csv(fu_data, args.output)
    
    # Generate plots if requested
    if args.plot:
        plot_fu_utilization(fu_data, args.plot_output, args.core, args.fu_types)
    
    if args.heatmap:
        plot_heatmap(fu_data, args.heatmap_output, args.core)
    
    return fu_data

if __name__ == "__main__":
    main() 