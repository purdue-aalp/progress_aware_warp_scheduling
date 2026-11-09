#!/usr/bin/env python3
"""Parameter sweep for the `-gpgpu_fangjia_grr_resort_period` knob (paper Table IV).

Runs a `grr` control-group baseline plus the `fangjia_grr_hysteresis` scheduler
over resort-period values 1..16, capturing each run's combined stdout/stderr into
./results/. Execution is serial.
"""

from __future__ import annotations

import datetime
import shlex
import subprocess
import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
ACCEL_SIM_ROOT = SCRIPT_DIR.parents[1]

SIMULATOR = ACCEL_SIM_ROOT / "gpu-simulator" / "bin" / "debug" / "accel-sim.out"
TRACE_FILE = ACCEL_SIM_ROOT / "traces" / "tb1_softmax8x90_gemm8x90" / "kernelslist.g"
CONFIG_FILES = [
    ACCEL_SIM_ROOT
    / "gpu-simulator"
    / "gpgpu-sim"
    / "configs"
    / "tested-cfgs"
    / "SM100_B200"
    / "gpgpusim.config",
    ACCEL_SIM_ROOT
    / "gpu-simulator"
    / "configs"
    / "tested-cfgs"
    / "SM100_B200"
    / "trace.config",
    ACCEL_SIM_ROOT
    / "gpu-simulator"
    / "configs"
    / "tested-cfgs"
    / "generic"
    / "fu.config",
    ACCEL_SIM_ROOT
    / "gpu-simulator"
    / "configs"
    / "tested-cfgs"
    / "generic"
    / "opndcoll.config",
    ACCEL_SIM_ROOT
    / "gpu-simulator"
    / "configs"
    / "tested-cfgs"
    / "generic"
    / "ignore_resource_limit.config",
]

RESULTS_DIR = SCRIPT_DIR / "results"

SCHEDULER = "fangjia_grr_hysteresis"
HYSTERESIS = 600
RESORT_PERIODS = list(range(1, 17))  # 1, 2, ..., 16

# Control group: plain greedy-round-robin, with none of the hysteresis/resort
# options applied. Set to None to skip the control run.
CONTROL_SCHEDULER = "grr"


def validate_paths() -> None:
    required_paths = [SIMULATOR, TRACE_FILE, *CONFIG_FILES]
    missing_paths = [path for path in required_paths if not path.exists()]
    if missing_paths:
        missing_list = "\n".join(f"  - {path}" for path in missing_paths)
        raise FileNotFoundError(
            "Missing required launch-script paths:\n"
            f"{missing_list}\n"
            "(Build the debug simulator first; see README.md.)"
        )


def build_base_command() -> list[str]:
    cmd = [str(SIMULATOR), "-trace", str(TRACE_FILE)]
    for config_file in CONFIG_FILES:
        cmd.extend(["-config", str(config_file)])
    return cmd


def build_hysteresis_command(resort_period: int) -> list[str]:
    cmd = build_base_command()
    cmd.extend(
        [
            "-gpgpu_scheduler",
            SCHEDULER,
            "-gpgpu_fangjia_grr_hysteresis",
            str(HYSTERESIS),
            "-gpgpu_fangjia_grr_resort_period",
            str(resort_period),
        ]
    )
    return cmd


def build_control_command(scheduler: str) -> list[str]:
    # Control group: drop the hysteresis/resort_period options entirely.
    cmd = build_base_command()
    cmd.extend(["-gpgpu_scheduler", scheduler])
    return cmd


def build_jobs() -> list[tuple[str, list[str]]]:
    """Return (descriptor, command) pairs in execution order."""
    jobs: list[tuple[str, list[str]]] = []
    if CONTROL_SCHEDULER is not None:
        jobs.append(
            (f"{CONTROL_SCHEDULER}_baseline", build_control_command(CONTROL_SCHEDULER))
        )
    for resort_period in RESORT_PERIODS:
        jobs.append(
            (f"resort_period_{resort_period}", build_hysteresis_command(resort_period))
        )
    return jobs


def wrap_in_bash(command: list[str]) -> str:
    return shlex.join(["bash", "-lc", shlex.join(command)])


def run_one(descriptor: str, command: list[str]) -> int:
    wrapped_command = wrap_in_bash(command)
    output_path = RESULTS_DIR / f"{descriptor}.out"

    print(f"[{descriptor}] launching -> {output_path}")
    started_at = datetime.datetime.now()

    with output_path.open("w") as output_file:
        output_file.write(f"descriptor: {descriptor}\n")
        output_file.write(f"run cmd: {wrapped_command}\n")
        output_file.write(f"started_at: {started_at.isoformat()}\n")
        output_file.write(f"cwd: {ACCEL_SIM_ROOT}\n")
        output_file.write("-" * 80 + "\n")
        output_file.flush()

        completed = subprocess.run(
            command,
            cwd=str(ACCEL_SIM_ROOT),
            stdout=output_file,
            stderr=subprocess.STDOUT,
            check=False,
        )

        finished_at = datetime.datetime.now()
        output_file.write("\n" + "-" * 80 + "\n")
        output_file.write(f"returncode: {completed.returncode}\n")
        output_file.write(f"finished_at: {finished_at.isoformat()}\n")
        output_file.write(f"elapsed_seconds: {(finished_at - started_at).total_seconds():.1f}\n")

    status = "ok" if completed.returncode == 0 else f"FAILED (rc={completed.returncode})"
    elapsed = (finished_at - started_at).total_seconds()
    print(f"[{descriptor}] {status} in {elapsed:.1f}s")
    return completed.returncode


def main() -> int:
    validate_paths()
    RESULTS_DIR.mkdir(exist_ok=True)

    jobs = build_jobs()
    return_codes: dict[str, int] = {}
    for descriptor, command in jobs:
        return_codes[descriptor] = run_one(descriptor, command)

    print("\n=== sweep summary ===")
    for descriptor, _ in jobs:
        rc = return_codes[descriptor]
        status = "ok" if rc == 0 else f"FAILED (rc={rc})"
        print(f"  {descriptor}: {status}")

    return 0 if all(rc == 0 for rc in return_codes.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
