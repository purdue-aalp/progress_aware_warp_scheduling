#!/usr/bin/env python3
"""
Command Line Interface Module

This module handles command-line argument parsing and user interaction.
"""

import argparse
import sys
from pathlib import Path
from json_validator import print_expected_json_structure


def create_argument_parser() -> argparse.ArgumentParser:
    """
    Create and configure the argument parser.
    
    Returns:
        argparse.ArgumentParser: Configured argument parser
    """
    parser = argparse.ArgumentParser(
        description="Extract specific lines from xz-compressed trace files based on program structure",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                                    # Use default JSON path
  %(prog)s ../traces_fp16_b1_h64_q1024_k1024_d128/program_structure.json  # Specify JSON file path
  %(prog)s /path/to/program_structure.json   # Use absolute path
  %(prog)s --show-json-structure             # Show expected JSON structure
        """
    )
    
    parser.add_argument(
        '--json_file',
        default='../../traces_fp16_b1_h64_q1024_k1024_d128/program_structure.json',
        help='Path to the program_structure.json file (default: ../../traces_fp16_b1_h64_q1024_k1024_d128/program_structure.json)'
    )
    parser.add_argument(
        '--softmax_dup',
        type=int,
        default=1,
        help='Number of times to duplicate the softmax lines in each warp (default: 1)'
    )
    parser.add_argument(
        '--softmax_warp',
        type=int,
        default=1,
        help='Number of softmax warps (default: 1)'
    )
    parser.add_argument(
        '--gemm_dup',
        type=int,
        default=1,
        help='Number of times to duplicate the gemm lines (default: 1)'
    )
    parser.add_argument(
        '--gemm_warp',
        type=int,
        default=1,
        help='Number of gemm warps (default: 1)'
    )
    parser.add_argument(
        '--tb_count',
        type=int,
        default=1,
        help='Number of thread blocks (default: 1)'
    )
    parser.add_argument(
        '--show-json-structure',
        action='store_true',
        help='Show the expected JSON structure and exit'
    )
    
    return parser


def parse_arguments() -> argparse.Namespace:
    """
    Parse command line arguments and handle special cases.
    
    Returns:
        argparse.Namespace: Parsed arguments
    """
    parser = create_argument_parser()
    args = parser.parse_args()
    
    # Handle show-json-structure option
    if args.show_json_structure:
        print_expected_json_structure()
        sys.exit(0)
    
    return args


def validate_file_paths(json_file_path: Path) -> tuple[Path, Path]:
    """
    Validate and construct file paths.
    
    Args:
        json_file_path: Path to the JSON file
        
    Returns:
        tuple: (json_file_dir, trace_file_path)
    """
    if not json_file_path.exists():
        print(f"Error: JSON file '{json_file_path}' not found")
        sys.exit(1)
    
    json_file_dir = json_file_path.parent
    return json_file_dir


def print_extraction_summary(extracted_components: dict) -> None:
    """
    Print a summary of the extracted components.
    
    Args:
        extracted_components: Dictionary containing extracted components
    """
    print("\n" + "="*50)
    print("EXTRACTION SUMMARY")
    print("="*50)
    
    for component_name, lines in extracted_components.items():
        print(f"{component_name.upper()}: {len(lines)} lines extracted")
        
        # Show first few lines as preview
        if lines:
            print(f"  First line: {lines[0][:100]}{'...' if len(lines[0]) > 100 else ''}")
            if len(lines) > 1:
                print(f"  Last line:  {lines[-1][:100]}{'...' if len(lines[-1]) > 100 else ''}")
        print()


def print_processing_info(args, output_path: Path) -> None:
    """
    Print information about the processing parameters.
    
    Args:
        args: Command line arguments
        output_path: Path to the output file
    """
    print(f"Writing synthetic trace to: {output_path}")
    print(f"Softmax: {args.softmax_warp} warps × {args.softmax_dup} duplications")
    print(f"GEMM: {args.gemm_warp} warps × {args.gemm_dup} duplications")
    print()
