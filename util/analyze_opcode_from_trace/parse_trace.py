#!/usr/bin/env python3
"""
Parse machine code trace file (compressed or uncompressed) and count opcode distribution for each warp.
"""

import lzma
import re
import sys
from collections import defaultdict, Counter
import argparse
import os


def parse_trace_file(file_path):
    """
    Parse the trace file (compressed or uncompressed) and extract warp information.
    
    Args:
        file_path (str): Path to the trace file (.xz or plain text)
        
    Returns:
        dict: Dictionary with warp_id as key and dict of opcode counts as value
    """
    warp_data = {}
    current_warp = None
    current_warp_insts = 0
    current_opcode_counts = Counter()
    
    try:
        # Determine if file is compressed based on extension
        if file_path.endswith('.xz'):
            file_handle = lzma.open(file_path, 'rt', encoding='utf-8')
        else:
            file_handle = open(file_path, 'r', encoding='utf-8')
        
        with file_handle as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                
                # Skip empty lines
                if not line:
                    continue
                
                # Check for warp header
                warp_match = re.match(r'warp\s*=\s*(\d+)', line)
                if warp_match:
                    # Save previous warp data if exists
                    if current_warp is not None:
                        warp_data[current_warp] = {
                            'expected_insts': current_warp_insts,
                            'opcode_counts': dict(current_opcode_counts),
                            'total_counted': sum(current_opcode_counts.values())
                        }
                    
                    # Start new warp
                    current_warp = int(warp_match.group(1))
                    current_opcode_counts = Counter()
                    continue
                
                # Check for instruction count
                insts_match = re.match(r'insts\s*=\s*(\d+)', line)
                if insts_match:
                    current_warp_insts = int(insts_match.group(1))
                    continue
                
                # Check for separator
                if line == '--':
                    continue
                
                # Parse instruction line
                # Format: PC mask reg_indicator [register] opcode ...
                if current_warp is not None:
                    opcode = parse_instruction_line(line)
                    if opcode:
                        current_opcode_counts[opcode] += 1
            
            # Save the last warp
            if current_warp is not None:
                warp_data[current_warp] = {
                    'expected_insts': current_warp_insts,
                    'opcode_counts': dict(current_opcode_counts),
                    'total_counted': sum(current_opcode_counts.values())
                }
                
    except Exception as e:
        print(f"Error reading file {file_path}: {e}")
        sys.exit(1)
    
    return warp_data


def parse_instruction_line(line):
    """
    Parse a single instruction line to extract the opcode.
    
    Format: PC mask reg_indicator [register] opcode ...
    
    Args:
        line (str): The instruction line
        
    Returns:
        str: The opcode, or None if parsing failed
    """
    parts = line.split()
    
    # Need at least PC, mask, reg_indicator, and opcode
    if len(parts) < 4:
        return None
    
    try:
        # parts[0] = PC (hex)
        # parts[1] = mask (hex)  
        # parts[2] = reg_indicator (0 or 1)
        
        reg_indicator = parts[2]
        
        if reg_indicator == '0':
            # Format: PC mask 0 opcode ...
            if len(parts) >= 4:
                return parts[3]
        elif reg_indicator == '1':
            # Format: PC mask 1 register opcode ...
            if len(parts) >= 5:
                return parts[4]
        
    except (ValueError, IndexError):
        pass
    
    return None


def print_results(warp_data, max_warps=None):
    """
    Print the opcode distribution results for each warp.
    
    Args:
        warp_data (dict): Dictionary containing warp analysis results
        max_warps (int): Maximum number of warps to display (None for all)
    """
    print("=" * 80)
    print("OPCODE DISTRIBUTION ANALYSIS")
    print("=" * 80)
    
    warp_ids = sorted(warp_data.keys())
    if max_warps:
        warp_ids = warp_ids[:max_warps]
        if len(warp_data) > max_warps:
            print(f"Showing first {max_warps} warps out of {len(warp_data)} total warps")
    
    for warp_id in warp_ids:
        data = warp_data[warp_id]
        expected = data['expected_insts']
        counted = data['total_counted']
        opcodes = data['opcode_counts']
        
        print(f"\nWarp {warp_id}:")
        print(f"  Expected instructions: {expected}")
        print(f"  Counted instructions:  {counted}")
        
        if expected == counted:
            print(f"  ✓ Counts match!")
        else:
            print(f"  ✗ Count mismatch! Difference: {counted - expected}")
        
        print(f"  Opcode distribution:")
        
        # Sort opcodes by count (descending) then by name
        sorted_opcodes = sorted(opcodes.items(), key=lambda x: (-x[1], x[0]))
        
        for opcode, count in sorted_opcodes:
            percentage = (count / counted * 100) if counted > 0 else 0
            print(f"    {opcode:<15}: {count:>6} ({percentage:5.1f}%)")


def print_summary(warp_data):
    """
    Print a summary of all warps.
    
    Args:
        warp_data (dict): Dictionary containing warp analysis results
    """
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    
    total_warps = len(warp_data)
    total_instructions = sum(data['total_counted'] for data in warp_data.values())
    matching_warps = sum(1 for data in warp_data.values() 
                        if data['expected_insts'] == data['total_counted'])
    
    # Collect all opcodes across all warps
    all_opcodes = Counter()
    for data in warp_data.values():
        for opcode, count in data['opcode_counts'].items():
            all_opcodes[opcode] += count
    
    print(f"Total warps: {total_warps}")
    print(f"Warps with matching counts: {matching_warps}/{total_warps}")
    print(f"Total instructions across all warps: {total_instructions}")
    print(f"Unique opcodes found: {len(all_opcodes)}")
    
    print(f"\nTop 10 opcodes across all warps:")
    for opcode, count in all_opcodes.most_common(10):
        percentage = (count / total_instructions * 100) if total_instructions > 0 else 0
        print(f"  {opcode:<15}: {count:>8} ({percentage:5.1f}%)")


def main():
    parser = argparse.ArgumentParser(description='Parse machine code trace file and count opcode distribution')
    parser.add_argument('trace_file', help='Path to the trace file (.xz compressed or plain text)')
    parser.add_argument('--summary-only', action='store_true', 
                       help='Show only summary, not per-warp details')
    parser.add_argument('--max-warps', type=int, metavar='N',
                       help='Maximum number of warps to show in detail (useful for large files)')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.trace_file):
        print(f"Error: File '{args.trace_file}' not found.")
        sys.exit(1)
    
    file_type = "compressed" if args.trace_file.endswith('.xz') else "uncompressed"
    print(f"Parsing {file_type} trace file: {args.trace_file}")
    
    warp_data = parse_trace_file(args.trace_file)
    
    if not warp_data:
        print("No warp data found in the file.")
        sys.exit(1)
    
    if not args.summary_only:
        print_results(warp_data, args.max_warps)
    
    print_summary(warp_data)


if __name__ == '__main__':
    main() 