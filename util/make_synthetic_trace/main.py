#!/usr/bin/env python3
"""
Main Module for Trace Line Extractor

This is the main entry point for the trace line extractor application.
It orchestrates the JSON validation, trace extraction, and synthetic trace generation.
"""

import sys
from pathlib import Path

from json_validator import read_program_structure, validate_program_structure
from trace_extractor import extract_component_lines
from trace_writer import write_synthetic_trace_to_xz, write_kernelslist_file
from cli import parse_arguments, validate_file_paths, print_extraction_summary, print_processing_info


def main():
    """Main function to run the trace line extractor."""
    # Parse command line arguments
    args = parse_arguments()
    
    json_file_path = Path(args.json_file)
    
    print(f"Reading program structure from: {json_file_path}")
    print()
    
    # Read and parse the JSON file
    data = read_program_structure(json_file_path)
    
    if not data:
        print("Failed to read program structure data.")
        sys.exit(1)
    
    # Validate the JSON structure
    if not validate_program_structure(data):
        print("JSON validation failed. Please check the structure of your input file.")
        from json_validator import print_expected_json_structure
        print_expected_json_structure()
        sys.exit(1)
    
    program_structure = data['program_structure']
    trace_file = program_structure['file']
    
    # Validate file paths
    json_file_dir = validate_file_paths(json_file_path)
    trace_file_path = json_file_dir / trace_file
    
    print(f"Trace file: {trace_file}")
    print(f"Full trace file path: {trace_file_path}")
    print()
    
    # Check if trace file exists
    if not trace_file_path.exists():
        print(f"Error: Trace file '{trace_file_path}' not found")
        sys.exit(1)
    
    # Extract lines for all components
    extracted_components = extract_component_lines(program_structure, str(trace_file_path))
    
    # Display summary
    print_extraction_summary(extracted_components)
    
    # Generate output filename and path
    output_filename = f"synthetic_tb{args.tb_count}_softmax{args.softmax_warp}x{args.softmax_dup}_gemm{args.gemm_warp}x{args.gemm_dup}.traceg.xz"
    output_path = json_file_dir / output_filename
    
    # Print processing information
    print_processing_info(args, output_path)
    
    # Write to xz-compressed file
    write_synthetic_trace_to_xz(extracted_components, output_path, args)
    
    print(f"Synthetic trace written successfully to: {output_path}")

    # Write kernelslist file
    write_kernelslist_file(output_filename, json_file_dir)

    # Return the extracted data for further processing
    return extracted_components


if __name__ == "__main__":
    extracted_data = main()
    
    # Example of how to access the extracted data
    if extracted_data:
        print("Extracted data is available in the 'extracted_data' variable")
        print("You can access it as:")
        for component, lines in extracted_data.items():
            print(f"  extracted_data['{component}'] -> {len(lines)} lines")
