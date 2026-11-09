from parallel_manager.manager import BaseShellManager
from parallel_manager.workerGroup import ShellWorkerGroup
import logging
import asyncio
import time
import itertools
import argparse
import os

parser = argparse.ArgumentParser(description="Generate synthetic traces over a sweep of warp and repetition counts")
parser.add_argument("program_structure_file", help="Path to the program_structure.json of the archetype trace")
program_structure_file = os.path.abspath(parser.parse_args().program_structure_file)
softmax_dup_list = list(range(5, 51, 5))
gemm_dup_list = list(range(10, 101, 10))
gemm_warp_list = [4, 8]
softmax_warp_list = [4, 8, 12]
tb_count_list = [1]

def generate_command(softmax_dup, gemm_dup, gemm_warp, softmax_warp, tb_count):
    return [
        "python3",
        "extract_trace_lines.py",
        "--json_file",
        program_structure_file,
        f"--softmax_dup={softmax_dup}",
        f"--softmax_warp={softmax_warp}",
        f"--gemm_dup={gemm_dup}",
        f"--gemm_warp={gemm_warp}",
        f"--tb_count={tb_count}"
    ]

def generate_descriptor_string(softmax_dup, gemm_dup, gemm_warp, softmax_warp, tb_count):
    return f"softmax_dup_{softmax_dup}_gemm_dup_{gemm_dup}_gemm_warp_{gemm_warp}_softmax_warp_{softmax_warp}_tb_count_{tb_count}"


async def Main():
    """
    This example shows how to create a shell worker manager,
    submit tasks to them, and wait for the worker to process
    """
    # Initialize workers
    simpleShellWorkergroup = ShellWorkerGroup("simpleShellWorkergroup", "./log", 20)
    simpleShellManager = BaseShellManager("simpleShellManager")
    simpleShellManager.add_workergroup("shell", simpleShellWorkergroup)
    await simpleShellManager.init()

    # Add requests
    for x in itertools.product(softmax_dup_list, gemm_dup_list, gemm_warp_list, softmax_warp_list, tb_count_list):
        softmax_dup, gemm_dup, gemm_warp, softmax_warp, tb_count = x
        command = generate_command(softmax_dup, gemm_dup, gemm_warp, softmax_warp, tb_count)
        descriptor_string = generate_descriptor_string(softmax_dup, gemm_dup, gemm_warp, softmax_warp, tb_count)
        simpleShellManager.add_shell_request(descriptor_string, " ".join(command))

    # Wait til all requests are done
    await simpleShellManager.done()

logging.basicConfig(level=logging.INFO)
asyncio.run(Main())
