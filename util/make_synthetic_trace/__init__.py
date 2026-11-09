#!/usr/bin/env python3
"""
Trace Line Extractor Package

This package provides functionality to extract specific lines from xz-compressed trace files
and generate synthetic traces with specified duplication and warp counts.
"""

__version__ = "1.0.0"
__author__ = "GPU Scheduling Project"

from .json_validator import read_program_structure, validate_program_structure, print_expected_json_structure
from .trace_extractor import extract_lines_from_xz, extract_component_lines
from .trace_writer import write_synthetic_trace_to_xz, write_kernelslist_file
from .cli import parse_arguments, create_argument_parser

__all__ = [
    'read_program_structure',
    'validate_program_structure', 
    'print_expected_json_structure',
    'extract_lines_from_xz',
    'extract_component_lines',
    'write_synthetic_trace_to_xz',
    'write_kernelslist_file',
    'parse_arguments',
    'create_argument_parser'
]
