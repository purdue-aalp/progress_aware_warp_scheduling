#!/usr/bin/env python3
"""
Trace Extractor Module

This module handles the extraction of specific lines from xz-compressed trace files
based on the program structure specification.
"""

import subprocess
from typing import List, Dict, Any


def extract_lines_from_xz(xz_file_path: str, start_line: int, end_line: int) -> List[str]:
    """
    Extract specific lines from an xz-compressed file using subprocess.Popen.
    
    Args:
        xz_file_path (str): Path to the xz-compressed file
        start_line (int): Starting line number (1-indexed, inclusive)
        end_line (int): Ending line number (1-indexed, inclusive)
        
    Returns:
        List[str]: List of extracted lines
    """
    try:
        # Use subprocess.Popen to decompress and read the xz file
        process = subprocess.Popen(
            ['xz', '-dc', xz_file_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        extracted_lines = []
        current_line = 0
        
        # Read lines from the decompressed output
        for line in process.stdout:
            current_line += 1
            
            # Check if current line is within the specified range
            if start_line <= current_line <= end_line:
                extracted_lines.append(line.rstrip('\n'))
            
            # Stop reading if we've passed the end line
            if current_line > end_line:
                break
        
        # Wait for the process to complete and check for errors
        process.stdout.close()
        process.wait()
        
        if process.returncode != 0:
            stderr_output = process.stderr.read()
            print(f"Warning: xz process returned code {process.returncode}")
            if stderr_output:
                print(f"stderr: {stderr_output}")
        
        return extracted_lines
        
    except FileNotFoundError:
        print(f"Error: xz command not found. Please ensure xz is installed.")
        return []
    except subprocess.SubprocessError as e:
        print(f"Error running xz command: {e}")
        return []
    except Exception as e:
        print(f"Error extracting lines: {e}")
        return []


def extract_component_lines(program_structure: Dict[str, Any], trace_file_path: str) -> Dict[str, List[str]]:
    """
    Extract lines for all components specified in the program structure.
    
    Args:
        program_structure (dict): The program_structure section from the JSON
        trace_file_path (str): Path to the trace file
        
    Returns:
        dict: Dictionary mapping component names to lists of extracted lines
    """
    components = {}

    # Extract trace file header, namely first fifteen lines
    header_lines = extract_lines_from_xz(trace_file_path, 1, 15)
    components['header'] = header_lines
    print(f"Extracted {len(header_lines)} header lines")

    # Extract softmax lines (required field, already validated)
    softmax_info = program_structure['softmax']
    start_line = softmax_info['start_lineno']
    end_line = softmax_info['end_lineno']
    
    print(f"Extracting softmax lines {start_line}-{end_line}...")
    softmax_lines = extract_lines_from_xz(trace_file_path, start_line, end_line)
    components['softmax'] = softmax_lines
    print(f"Extracted {len(softmax_lines)} softmax lines")
    
    # Extract GEMM lines (required field, already validated)
    gemm_info = program_structure['gemm']
    start_line = gemm_info['start_lineno']
    end_line = gemm_info['end_lineno']
    
    print(f"Extracting GEMM lines {start_line}-{end_line}...")
    gemm_lines = extract_lines_from_xz(trace_file_path, start_line, end_line)
    components['gemm'] = gemm_lines
    print(f"Extracted {len(gemm_lines)} GEMM lines")
    
    return components
