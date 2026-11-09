#!/usr/bin/env python3
"""
JSON Validator Module

This module handles validation of program structure JSON files to ensure
they contain all required fields with correct structure.
"""

import json
from typing import Dict, Any


def read_program_structure(json_file_path: str) -> Dict[str, Any]:
    """
    Read and parse the program structure JSON file.
    
    Args:
        json_file_path (str): Path to the JSON file
        
    Returns:
        dict: Parsed program structure data
    """
    try:
        with open(json_file_path, 'r') as file:
            data = json.load(file)
        return data
    except FileNotFoundError:
        print(f"Error: File '{json_file_path}' not found.")
        print("Use --show-json-structure to see the expected JSON format.")
        return None
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON format in '{json_file_path}': {e}")
        print("Use --show-json-structure to see the expected JSON format.")
        return None
    except Exception as e:
        print(f"Error reading file '{json_file_path}': {e}")
        return None


def print_expected_json_structure():
    """
    Print a detailed example of the expected JSON structure.
    """
    print("Expected JSON structure:")
    print("  {")
    print("    \"program_structure\": {")
    print("      \"file\": \"kernel-4-ctx_0x641267dc1560.no_spinloop_traceg.xz\",")
    print("      \"softmax\": {")
    print("        \"start_lineno\": 292,")
    print("        \"end_lineno\": 744")
    print("      },")
    print("      \"gemm\": {")
    print("        \"start_lineno\": 40038,")
    print("        \"end_lineno\": 40262")
    print("      }")
    print("    }")
    print("  }")
    print()
    print("Field descriptions:")
    print("  - file: Name of the xz-compressed trace file")
    print("  - softmax: Line range for softmax operations (start_lineno to end_lineno)")
    print("  - gemm: Line range for GEMM operations (start_lineno to end_lineno)")
    print("  - All line numbers must be positive integers with start_lineno <= end_lineno")


def validate_program_structure(data: Dict[str, Any]) -> bool:
    """
    Validate that the JSON data contains all required fields with correct structure.
    
    Args:
        data (dict): Parsed JSON data
        
    Returns:
        bool: True if validation passes, False otherwise
    """
    # Check if top-level 'program_structure' key exists
    if 'program_structure' not in data:
        print("Error: Missing required top-level key 'program_structure'")
        return False
    
    program_structure = data['program_structure']
    
    # Check if 'file' field exists and is a string
    if 'file' not in program_structure:
        print("Error: Missing required field 'file' in program_structure")
        return False
    
    if not isinstance(program_structure['file'], str):
        print("Error: Field 'file' must be a string")
        return False
    
    if not program_structure['file'].strip():
        print("Error: Field 'file' cannot be empty")
        return False
    
    # Check if filename has reasonable length
    if len(program_structure['file']) > 500:
        print(f"Error: Filename is unreasonably long ({len(program_structure['file'])} characters)")
        return False
    
    # Check if filename has valid extension
    if not program_structure['file'].endswith('.xz'):
        print("Warning: Filename doesn't end with '.xz' - this might not be an xz-compressed file")
    
    # Check if 'softmax' field exists and has required structure
    if 'softmax' not in program_structure:
        print("Error: Missing required field 'softmax' in program_structure")
        return False
    
    softmax = program_structure['softmax']
    if not isinstance(softmax, dict):
        print("Error: Field 'softmax' must be a dictionary")
        return False
    
    if 'start_lineno' not in softmax:
        print("Error: Missing required field 'start_lineno' in softmax")
        return False
    
    if 'end_lineno' not in softmax:
        print("Error: Missing required field 'end_lineno' in softmax")
        return False
    
    if not isinstance(softmax['start_lineno'], int) or not isinstance(softmax['end_lineno'], int):
        print("Error: Fields 'start_lineno' and 'end_lineno' must be integers")
        return False
    
    if softmax['start_lineno'] <= 0 or softmax['end_lineno'] <= 0:
        print("Error: Fields 'start_lineno' and 'end_lineno' must be positive integers")
        return False
    
    if softmax['start_lineno'] > softmax['end_lineno']:
        print("Error: 'start_lineno' must be less than or equal to 'end_lineno' in softmax")
        return False
    
    # Check if 'gemm' field exists and has required structure
    if 'gemm' not in program_structure:
        print("Error: Missing required field 'gemm' in program_structure")
        return False
    
    gemm = program_structure['gemm']
    if not isinstance(gemm, dict):
        print("Error: Field 'gemm' must be a dictionary")
        return False
    
    if 'start_lineno' not in gemm:
        print("Error: Missing required field 'start_lineno' in gemm")
        return False
    
    if 'end_lineno' not in gemm:
        print("Error: Missing required field 'end_lineno' in gemm")
        return False
    
    if not isinstance(gemm['start_lineno'], int) or not isinstance(gemm['end_lineno'], int):
        print("Error: Fields 'start_lineno' and 'end_lineno' must be integers")
        return False
    
    if gemm['start_lineno'] <= 0 or gemm['end_lineno'] <= 0:
        print("Error: Fields 'start_lineno' and 'end_lineno' must be positive integers")
        return False
    
    if gemm['start_lineno'] > gemm['end_lineno']:
        print("Error: 'start_lineno' must be less than or equal to 'end_lineno' in gemm")
        return False
    
    print("JSON validation passed successfully")
    return True
