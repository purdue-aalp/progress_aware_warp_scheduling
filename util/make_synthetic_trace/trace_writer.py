#!/usr/bin/env python3
"""
Trace Writer Module

This module handles writing synthetic traces to xz-compressed files with
specified duplication and warp counts.
"""

import subprocess
from pathlib import Path
from typing import List, Dict, Any


def write_warp_lines(output_stream, lines: List[str], dup_count: int, warp_id: int) -> None:
    """
    Write warp lines with duplication to the output stream.
    
    Args:
        output_stream: Output stream to write to
        lines: List of lines to write
        dup_count: Number of times to duplicate the lines
        warp_id: ID of the warp
    """
    line_count = len(lines) * dup_count
    # Write warp id
    output_stream.write(f"warp = {warp_id}\n")
    # Write total line count
    output_stream.write(f"insts = {line_count}\n")
    # Write lines
    for i in range(dup_count):
        for line in lines:
            output_stream.write(line + '\n')
    output_stream.write('\n')
    output_stream.flush()


def write_header_with_modification(output_stream, extracted_components: Dict[str, List[str]], args) -> None:
    """
    Write header with modified grid and block dimensions.
    
    Args:
        output_stream: Output stream to write to
        extracted_components: Dictionary containing extracted components
        args: Command line arguments containing duplication and warp counts
    """
    # We need to modify the header lines regarding grid dimension and block dimension
    new_grid_dim = f"({args.tb_count},1,1)"
    new_block_dim = f"({32 * (args.softmax_warp + args.gemm_warp)},1,1)"

    header_lines = extracted_components['header']
    for line in header_lines:
        if line.startswith("-grid dim"):
            output_stream.write(f"-grid dim = {new_grid_dim}\n")
        elif line.startswith("-block dim"):
            output_stream.write(f"-block dim = {new_block_dim}\n")
        else:
            output_stream.write(line + '\n')
    output_stream.flush()


def write_tb(output_stream, extracted_components: Dict[str, List[str]], args, tb_id: int) -> None:
    """
    Write a thread block section to the output stream.
    
    Args:
        output_stream: Output stream to write to
        extracted_components: Dictionary containing extracted components
        args: Command line arguments containing duplication and warp counts
        tb_id: Thread block ID
    """
    output_stream.write(f"#BEGIN_TB\n\n")
    output_stream.write(f"thread block = {tb_id},0,0\n\n")
    wid = 0
            
    # Write softmax lines with duplication and warp counts
    assert 'softmax' in extracted_components
    softmax_lines = extracted_components['softmax']
    print(f"Writing softmax lines: {len(softmax_lines)} lines × {args.softmax_dup} duplications × {args.softmax_warp} warps")
    
    for i in range(args.softmax_warp):
        write_warp_lines(output_stream, softmax_lines, args.softmax_dup, wid)
        wid += 1

    # Write GEMM lines with duplication and warp counts
    assert 'gemm' in extracted_components
    gemm_lines = extracted_components['gemm']
    print(f"Writing GEMM lines: {len(gemm_lines)} lines × {args.gemm_dup} duplications × {args.gemm_warp} warps")
    
    for i in range(args.gemm_warp):
        write_warp_lines(output_stream, gemm_lines, args.gemm_dup, wid)
        wid += 1

    output_stream.write(f"#END_TB\n\n")
    output_stream.flush()


def write_synthetic_trace_to_xz(extracted_components: Dict[str, List[str]], output_path: Path, args) -> None:
    """
    Write the extracted components to a new xz-compressed file with specified duplication and warp counts.
    
    Args:
        extracted_components (dict): Dictionary containing extracted lines for each component
        output_path (Path): Path to the output xz file
        args: Command line arguments containing duplication and warp counts
    """
    try:
        # Start xz compression process with stdout piped to output file
        with open(output_path, 'wb') as output_file:
            process = subprocess.Popen(
                ['xz', '-1', '-T0', '-c'],  # -1: fast compression, -T0: use all CPU cores, -c: write to stdout
                stdin=subprocess.PIPE,
                stdout=output_file,  # Pipe stdout directly to output file
                stderr=subprocess.PIPE,
                text=True
            )

            write_header_with_modification(process.stdin, extracted_components, args)
            
            for i in range(args.tb_count):
                write_tb(process.stdin, extracted_components, args, i)
            
            # Close stdin and wait for xz process to finish
            process.stdin.flush()
            process.stdin.close()
            process.wait()
            
            if process.returncode != 0:
                stderr_output = process.stderr.read()
                print(f"Warning: xz process returned code {process.returncode}")
                if stderr_output:
                    print(f"stderr: {stderr_output.decode('utf-8')}")
            
            print("XZ compression completed successfully")
        
    except FileNotFoundError:
        print(f"Error: xz command not found. Please ensure xz is installed.")
    except subprocess.SubprocessError as e:
        print(f"Error running xz command: {e}")
    except Exception as e:
        print(f"Error writing synthetic trace: {e}")


def write_kernelslist_file(output_filename: str, json_file_dir: Path) -> Path:
    """
    Write the kernelslist file for the synthetic trace.
    
    Args:
        output_filename: Name of the output trace file
        json_file_dir: Directory to write the kernelslist file in
        
    Returns:
        Path: Path to the written kernelslist file
    """
    kernelslist_file_path = json_file_dir / output_filename.replace(".traceg.xz", ".kernelslist.g")
    with open(kernelslist_file_path, "w") as f:
        f.write(f"{output_filename}\n")
    print(f"Kernelslist file written to: {kernelslist_file_path}")
    return kernelslist_file_path
