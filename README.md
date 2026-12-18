# Welcome to the code release for the MICRO 2026 paper *Attention, Watch Your Progress*

This repository accompanies the paper
[*Attention, Watch Your Progress: Balancing Warp-Specialized GPU Pipelines*](https://engineering.purdue.edu/tgrogers/publication/shen-micro-2026/shen-micro-2026.pdf)
(Fangjia Shen, Nicolai Oswald, Timothy G. Rogers; MICRO 2026). It contains the
simulator, trace tools and traces used to evaluate Progress-Aware Warp
Scheduling (PAWS).

This README has two parts, in this order:

1. **[Part 1: PAWS artifact](#part-1-paws-artifact)** covers what is specific
   to the paper: the PAWS and baseline warp schedulers, the trace tools built
   for the paper, how to build the simulator and rerun the experiments, and
   which components are not included because of an NDA. Start here.
2. **[Part 2: Upstream Accel-Sim README](#part-2-upstream-accel-sim-readme)** is
   the README of Accel-Sim, from which this repository is derived. It is kept
   for reference and documents the general simulator infrastructure the paper
   builds on. Where the two parts disagree, Part 1 applies to this repository.

# Part 1: PAWS artifact

**This repository is neither Accel-Sim nor GPGPU-Sim.** It is a self-contained
snapshot of modified versions of both simulators, packaged so that the paper's
experiments can be rerun. It does not track either upstream project, and
upstream documentation and scripts inside it may not apply unchanged.

The tracer was developed only for a pre-release NVBit build covered by an NDA,
which is not included, and may not work with public NVBit releases; see
[Components not included (NDA)](#components-not-included-nda).

## Repository layout

| Path | Contents |
|---|---|
| `gpu-simulator/` | Trace-driven front end (derived from Accel-Sim) |
| `gpu-simulator/gpgpu-sim/` | Timing model (derived from GPGPU-Sim); the warp schedulers are in `src/gpgpu-sim/shader.{h,cc}` |
| `util/tracer_nvbit/tracer_tool/` | NVBit-based tracer (see [Components not included (NDA)](#components-not-included-nda)) |
| `util/control_bit_tool/`, `util/suffix_sum_tool/` | Annotate traces with SASS stall counts, then with task ids and progress bits |
| `util/mbarrier_to_nbarrier/` | Convert mbarrier operations in traces to named barriers |
| `util/make_synthetic_trace/` | Generate attention traces with different GEMM/softmax work ratios from a traced kernel |
| `util/analyze_opcode_from_trace/` | Per-warp opcode statistics of a trace |
| `util/overlap_visualizer/` | Plot warp activity and functional-unit utilization from simulator logs |
| `traces/` | The traced CUTLASS example 77 kernel and a trace generated from it; [traces/README.md](traces/README.md) describes how generated traces are derived |
| `experiments/` | Launch scripts for the paper's experiments |

Each tool under `util/` has its own README. Other directories under `util/`
are inherited from Accel-Sim and were not used for the paper.

## GPGPU-Sim is part of this repository

In upstream Accel-Sim, `gpu-simulator/gpgpu-sim` is a separate GPGPU-Sim
checkout that `gpu-simulator/setup_environment.sh` clones on first use. Here it
is ordinary tracked source, and the setup flow has been changed accordingly:

- `gpu-simulator/setup_environment.sh` never clones GPGPU-Sim. It always uses
  the copy in `gpu-simulator/gpgpu-sim` and fails if that directory is missing.
  Do not replace it with an upstream GPGPU-Sim checkout; the PAWS changes live
  there.
- A `GPGPUSIM_ROOT` left in your shell by another Accel-Sim or GPGPU-Sim
  checkout is ignored (with a warning). The same applies to the
  `gpu-simulator/gpgpu-sim/setup` file that the CMake build generates: it is
  specific to the checkout that produced it, so do not source one from another
  checkout.
- The GPGPU-Sim build string reports this repository's commit.
- The upstream READMEs ([Part 2](#part-2-upstream-accel-sim-readme) of this
  file and [gpu-simulator/gpgpu-sim/README.md](gpu-simulator/gpgpu-sim/README.md))
  are kept for reference. Their instructions for cloning or syncing GPGPU-Sim
  do not apply.

## Building

From the repository root (tested with GCC 13.3 and CUDA 12.9):

```bash
export CUDA_INSTALL_PATH=/path/to/cuda
source gpu-simulator/setup_environment.sh debug
cmake -S gpu-simulator -B gpu-simulator/build
cmake --build gpu-simulator/build -j
cmake --install gpu-simulator/build
```

The simulator is installed as `gpu-simulator/bin/debug/accel-sim.out`. The
first `source` clones pybind11 into `gpu-simulator/extern/`.

The paper's experiments used this debug build. Sourcing
`setup_environment.sh` without `debug` gives a release build in
`gpu-simulator/bin/release/`, which runs faster and produces identical
results.

## Running

All experiments use the B200 configuration:

```bash
CFG="-config gpu-simulator/gpgpu-sim/configs/tested-cfgs/SM100_B200/gpgpusim.config \
     -config gpu-simulator/configs/tested-cfgs/SM100_B200/trace.config \
     -config gpu-simulator/configs/tested-cfgs/generic/fu.config \
     -config gpu-simulator/configs/tested-cfgs/generic/opndcoll.config \
     -config gpu-simulator/configs/tested-cfgs/generic/ignore_resource_limit.config"
SIM=gpu-simulator/bin/debug/accel-sim.out
TRACE=traces/tb1_softmax8x90_gemm8x90/kernelslist.g

# PAWS
$SIM -trace $TRACE $CFG -gpgpu_scheduler fangjia_grr_hysteresis -gpgpu_fangjia_grr_hysteresis 600
# GRR baseline
$SIM -trace $TRACE $CFG -gpgpu_scheduler grr
```

Schedulers evaluated in the paper:

| Paper name | `-gpgpu_scheduler` | Additional options |
|---|---|---|
| PAWS | `fangjia_grr_hysteresis` | `-gpgpu_fangjia_grr_hysteresis 600` |
| LRR | `lrr` | |
| GRR | `grr` | |
| prioritize-gemm | `aug14_scheduler_for_example77_fp16_b1_h64_q1024_k1024_d128_prioritize_gemm` | |
| prioritize-softmax | `aug14_scheduler_for_example77_fp16_b1_h64_q1024_k1024_d128_prioritize_softmax` | |

The two polar schedulers identify GEMM and softmax warps by hardcoded PC
ranges of the traced CUTLASS example 77 kernel, from which all attention traces
are generated (see [traces/README.md](traces/README.md)).

`-gpgpu_fangjia_grr_resort_period N` makes PAWS refresh its warp order only
every N cycles, modeling a multi-cycle sorting network (paper Table IV). With
the trace above, GRR takes 221,744 cycles and PAWS takes 192,753, 192,742,
192,814 and 192,939 cycles for N = 1, 2, 4 and 8.
[experiments/sorting_network_refresh_period/launch_script.py](experiments/sorting_network_refresh_period/launch_script.py)
runs this sweep (N = 1..16) and writes one log per run to its `results/`
directory.

The simulated kernel time is reported as `gpu_sim_cycle`. The line
`warp completion ... spread: S` gives the difference between the slowest and
fastest warps' completion times, used for the spread fraction (S divided by
the kernel's cycles; negative when the softmax warps finish first).

## Traces

All attention traces in the paper are generated from a single traced kernel:
CUTLASS example 77 (fp16, head count 64, sequence and context length 1024,
head dimension 128) on a B200. `traces/` contains this archetype trace and
one generated trace, `tb1_softmax8x90_gemm8x90/`, used in the examples above.
[traces/README.md](traces/README.md) describes the archetype and gives the
step-by-step commands that derive a generated trace from it: removing spin
loops, extracting the softmax and GEMM regions, replicating them across
warps, and annotating instructions with SASS stall counts and progress bits.

## Components not included (NDA)

The traces used in the paper were collected with a pre-release build of
[NVBit](https://github.com/NVlabs/NVBit) that NVIDIA provided under a
non-disclosure agreement. At the time, that build provided instrumentation
APIs for Tensor Memory Accelerator (TMA) instructions that no public NVBit
release offered. Because of the NDA, the pre-release NVBit build
(`util/tracer_nvbit/nvbit_release/`) is not included in this repository and
will not be made available.

Public NVBit releases have supported TMA instrumentation since
[version 1.8](https://github.com/NVlabs/NVBit/releases/tag/v1.8).

### What this affects

- **The tracer.** `util/tracer_nvbit/tracer_tool/` was developed against the
  NDA-protected pre-release NVBit build. As shipped, it does not build against
  public NVBit 1.8.2, because some of the TMA functions it calls have
  different names or signatures there. With small source changes, which are
  not included in this repository, it works: using public NVBit 1.8.2 and
  CUDA 13.3 on a Blackwell GPU (compute capability 10.0), it traced CUTLASS
  example 77 into a trace with the same structure as the archetype trace in
  `traces/`, and simulating the two gives cycle counts within 0.4% of each
  other. We have not tested other workloads or NVBit versions. The inherited
  `util/tracer_nvbit/install_nvbit.sh` downloads public NVBit 1.7.4, which
  lacks the TMA APIs altogether.

### What this does not affect

- The simulator (`gpu-simulator/`), including the PAWS warp scheduler and
  the baseline schedulers evaluated in the paper.
- The trace post-processing and annotation tools under `util/` (for example,
  `control_bit_tool`, `suffix_sum_tool`, `mbarrier_to_nbarrier`,
  `make_synthetic_trace`, and `overlap_visualizer`). These operate on trace
  files and do not depend on NVBit.
- Simulating the traces provided in `traces/`.

## License

The code derived from Accel-Sim is under the BSD 2-Clause license in
[LICENSE](LICENSE). The code derived from GPGPU-Sim is under the license in
[gpu-simulator/gpgpu-sim/COPYRIGHT](gpu-simulator/gpgpu-sim/COPYRIGHT).

# Part 2: Upstream Accel-Sim README

> **Note:** the rest of this file is the README of upstream Accel-Sim and
> AccelWattch, kept for reference. Only its title, CI status badges and
> Codespaces badge were removed. Where it disagrees with
> [Part 1](#part-1-paws-artifact), Part 1 applies. In particular, instructions
> below that clone or sync GPGPU-Sim do not apply here, and the GitHub Actions
> workflows and `short-tests.sh` it mentions are not part of this repository.

- [Dependencies](#dependencies)
- [Overview](#overview)
- [Accel-Sim Components](#accel-sim-components)
  - [Accel-Sim Tracer](#accel-sim-tracer)
    - [A simple example](#a-simple-example)
    - [Pre-traced applications](#pre-traced-applications)
  - [Accel-Sim SASS Frontend and Simulation Engine](#accel-sim-sass-frontend-and-simulation-engine)
  - [Accel-Sim Correlator](#accel-sim-correlator)
  - [Accel-Sim Tuner](#accel-sim-tuner)
  - [How do I quickly just run what GitHub action runs?](#how-do-i-quickly-just-run-what-github-action-runs)
- [AccelWattch Overview](#accelwattch-overview)

The [ISCA 2020 paper](https://conferences.computer.org/isca/pdfs/ISCA2020-4QlDegUf3fKiwUXfV0KdCm/466100a473/466100a473.pdf)
describes the goals of Accel-Sim and introduces the tool. This readme is meant to provide tutorial-like details on how to use the Accel-Sim
framework. If you use any component of Accel-Sim, please cite:

```
Mahmoud Khairy, Zhensheng Shen, Tor M. Aamodt, Timothy G. Rogers,
Accel-Sim: An Extensible Simulation Framework for Validated GPU Modeling,
in 2020 ACM/IEEE 47th Annual International Symposium on Computer Architecture (ISCA)
```

This repository also includes AccelWattch: A Power Modeling Framework for Modern GPUs. The [MICRO 2021 paper](http://paragon.cs.northwestern.edu/papers/2021-MICRO-AccelWattch-Kandiah.pdf) introduces AccelWattch. Please look at our [AccelWattch MICRO'21 Artifact Manual](https://github.com/accel-sim/accel-sim-framework/blob/release/AccelWattch.md) for detailed information on various AccelWattch components. For information on just running AccelWattch, please look at the [AccelWattch Overview](https://github.com/accel-sim/accel-sim-framework/blob/release/README.md#accelwattch-overview) section in this read-me.
If you use any component of AccelWattch, please cite:

```
Vijay Kandiah, Scott Peverelle, Mahmoud Khairy, Amogh Manjunath, Junrui Pan, Timothy G. Rogers, Tor Aamodt, Nikos Hardavellas,
AccelWattch: A Power Modeling Framework for Modern GPUs,
in 2021 IEEE/ACM International Symposium on Microarchitecture (MICRO)
```


## Dependencies

This package is meant to be run on a modern linux distro.
A docker image that works with this repo can be found [here](https://github.com/accel-sim/Dockerfile/pkgs/container/accel-sim-framework).
The dockerfile used to build this image can be found [here](https://github.com/accel-sim/Dockerfile), which built on top of `nvidia/cuda:12.8.0-cudnn-devel-ubuntu24.04`.

To build on local machine, install the following packages with CUDA toolkit:
```bash
# Assuming running on Ubuntu 24.04 and installing CUDA 12.8
sudo apt-get install  -y wget build-essential xutils-dev bison zlib1g-dev flex \
      libglu1-mesa-dev git g++ libssl-dev libxml2-dev libboost-all-dev git g++ \
      libxml2-dev vim python-setuptools build-essential python3-pip

pip3 install pyyaml plotly psutil
wget https://developer.download.nvidia.com/compute/cuda/12.8.1/local_installers/cuda_12.8.1_570.124.06_linux.run
sh cuda_12.8.1_570.124.06_linux.run --silent --toolkit
rm cuda_12.8.1_570.124.06_linux.run
```

## Overview

The code for the Accel-Sim and AccelWattch frameworks are in this repo. Accel-Sim 1.0 uses the
[GPGPU-Sim 4.0](https://github.com/accel-sim/accel-sim-framework/blob/dev/gpu-simulator/gpgpu-sim4.md) performance model, which was released as part of the original
Accel-Sim paper. Building the trace-based Accel-Sim will pull the right version of
GPGPU-Sim 4.0 and the AccelWattch power model to use in Accel-Sim. AccelWattch replaces the GPUWattch power model in GPGPU-Sim 4.0.

There is an additional repo where we have collected a set of common GPU applications and a common infrastructure for building
them with different versions of CUDA. If you use/extend this app framework, it makes Accel-Sim easily usable
with a few simple command lines. The instructions in this README will take you through how to use Accel-Sim with
the apps in from this collection as well as just on your own, with your own apps.

[GPU App Collection](https://github.com/accel-sim/gpu-app-collection)

AccelWattch microbenchmarks and AccelWattch validation set benchmarks are also included. For more information on these benchmarks, please look at our [MICRO 2021 paper](http://paragon.cs.northwestern.edu/papers/2021-MICRO-AccelWattch-Kandiah.pdf) and [AccelWattch MICRO'21 Artifact Manual](https://github.com/accel-sim/accel-sim-framework/blob/release/AccelWattch.md).

## Accel-Sim Components

![Accel-Sim Overview](https://accel-sim.github.io/assets/img/accel-sim-crop.svg)

> Note, that all the python scripts in the following sections have more detailed options explanations when run with `--help`

### Accel-Sim Tracer

An NVBit tool for generating SASS traces from CUDA applications. Code for the tool lives in `./util/tracer_nvbit/`. To make the tool:

```bash
export CUDA_INSTALL_PATH=<your_cuda>
export PATH=$CUDA_INSTALL_PATH/bin:$PATH
./util/tracer_nvbit/install_nvbit.sh
make -C ./util/tracer_nvbit/
```
#### A simple example

The following example demonstrates how to trace the simple rodinia functional tests
that get run in our travis regressions:

```bash
# Make sure CUDA_INSTALL_PATH is set, and PATH includes nvcc
# Get the applications, their data files and build them:
git clone https://github.com/accel-sim/gpu-app-collection
source ./gpu-app-collection/src/setup_environment
make -j -C ./gpu-app-collection/src rodinia_2.0-ft
make -C ./gpu-app-collection/src data

# Run the applications with the tracer (remember you need a real GPU for this):
./util/tracer_nvbit/run_hw_trace.py -B rodinia_2.0-ft -D <gpu-device-num-to-run-on>
```

That's it. The traces for the short-running rodinia tests will be generated in:
```bash
./hw_run/traces/
```

To extend the tracer, use other apps and understand what, exactly is going on, read [this](https://github.com/accel-sim/accel-sim-framework/blob/dev/util/tracer_nvbit/README.md).

#### Pre-traced applications
For convience, we have included a repository of pre-traced applications - to get all those traces, simply run:
```bash
./get-accel-sim-traces.py
```
and follow the instructions.

### Accel-Sim SASS Frontend and Simulation Engine

A simulator frontend that consumes SASS traces and feeds them into a performance model. The intial release of Accel-Sim coincides with the release of [GPGPU-Sim 4.0](https://github.com/accel-sim/accel-sim-framework/blob/dev/gpu-simulator/gpgpu-sim4.md), which acts as the detailed performance model. To build the Accel-Sim simulator that uses the traces, do the following:

```bash
pip3 install -r requirements.txt
source ./gpu-simulator/setup_environment.sh

# Build with make
make -j -C ./gpu-simulator/

# Build with CMake
cmake -S ./gpu-simulator/ -B ./gpu-simulator/build
cmake --build ./gpu-simulator/build -j8
cmake --install ./gpu-simulator/build
```

This will produce an executable in:
```bash
./gpu-simulator/bin/release/accel-sim.out
```

Running the [simple example](#a-simple-example) in the [tracer section](#accel-sim-tracer):

```bash
./util/job_launching/run_simulations.py -B rodinia_2.0-ft -C QV100-SASS -T ./hw_run/traces/device-<device-num>/<cuda-version>/ -N myTest
```

The above command will run the workloads in Accel-Sim's SASS traces-driven mode. You can also run the workloads in PTX mode using:

```txt
PTX mode usage: ./util/job_launching/run_simulations.py -B <benchmark> -C <gpu_config> -N <run_identifier>
Optional:
[-B benchmark]              (From the gpu-app-collection compiled in Step 1)
[-C gpu_config]             (List of supported configs: accel-sim-framework/util/job_launching/configs/define-standard-cfgs.yml)
```
Eg:
```bash
./util/job_launching/run_simulations.py -B rodinia_2.0-ft -C QV100-PTX -N myTest-PTX
```


You can monitor the tests using:
```bash
./util/job_launching/monitor_func_test.py -v -N myTest
```
After the jobs finish - you can collect all the stats using:
```bash
./util/job_launching/get_stats.py -N myTest | tee stats.csv
```

If you want to run the accel-sim.out executable command itself for specific workload, you can use:
```bash
/gpu-simulator/bin/release/accel-sim.out -trace ./hw_run/rodinia_2.0-ft/9.1/backprop-rodinia-2.0-ft/4096___data_result_4096_txt/traces/kernelslist.g -config ./gpu-simulator/gpgpu-sim/configs/tested-cfgs/SM7_QV100/gpgpusim.config -config ./gpu-simulator/configs/tested-cfgs/SM7_QV100/trace.config
```
However, we encourage you to use our workload launch manager 'run_simulations' script as shown above, which will greatly simplify the simulation process and increase productivity.

To understand what is going on and how to just run the simulator in isolation without the framework, read [this](https://github.com/accel-sim/accel-sim-framework/tree/dev/util/job_launching/README.md).

To better undersatnd the Accel-Sim front-end and the interface with GPGPU-Sim, read [this](https://github.com/accel-sim/accel-sim-framework/blob/dev/gpu-simulator/README.md).

### Accel-Sim Correlator
A tool that matches, plots and correlates statistics from the performance model with real hardware statistics generated by profiling tools. To use the correlator, you must first generate hardware output and simulation statistics. To generate output from the GPU, use the scripts in [./util/hw_stats](./util/hw_stats).
For example, to generate the profiler numbers for the short-running apps in our running example, do the following:

> Note: this step assumes you have already built the apps using the instructions from [simple example](#a-simple-example) in the [tracer section](#accel-sim-tracer).
```bash
./util/hw_stats/run_hw.py -B rodinia_2.0-ft
```

> Note: Different cards support different profilers. By default - this script will use nvprof. However, you can use nsight-cli instead using:
```bash
./util/hw_stats/run_hw.py -B rodinia_2.0-ft --nsight_profiler --disable_nvprof
```

All the stats will be output in:
```bash
./hw_run/...
```

> Note: that in order to correlate our running example with your local machine - you need to have a QV100 card.

However - we also provide a comprehensive suite of hardware profiling results, which can be obtained by running:
```bash
./util/hw_stats/get_hw_data.sh
```

Now you can use the statistics from the simulation run you did in (2) to correlate with these results.
To generate stats that can be correlated - do the following:
```bash
./util/job_launching/get_stats.py -R -k -K -B rodinia_2.0-ft -C QV100-SASS | tee per.kernel.stats.csv
```

To run the correlator - do the following:
```
./util/plotting/plot-correlation.py -c per.kernel.stats.csv -H ./hw_run/QUADRO-V100/device-0/9.1/
```

The script may take a few minutes to run (primarily because it is parsing a large amount of hardware data for >150 apps).
Stdout will print the summary of counters error, correlation, etc. and a set of correlation plots will be generated
in:
```
./util/plotting/correl-html/
```

Here you will find interactive HTML plots, csvs and textual summaries of how well the simulator correlated against hardware on both a per-kernel and per-app basis.
Note that the simple tests we ran in this tutorial are short running and not generally representative of scaled GPU apps and are just meant to quickly validate you can get Accel-Sim working.
For a true validation, you should attempt correlating the fully-scaled set of apps used in the paper.
**These will take hours to run (even on a cluster), and some consume significant memory**, but can be run using:

```bash
./util/job_launching/run_simulations.py -B rodinia-3.1,GPU_Microbenchmark,sdk-4.2-scaled,parboil,polybench,cutlass_5_trace,Deepbench_nvidia -C QV100-SASS -T ~/../common/accel-sim/traces/tesla-v100/latest/ -N all-apps -M 70G

# Once complete, collect the stats and plot
./util/job_launching/get_stats.py -k -K -R -N all-apps | tee all-apps.csv
./util/plotting/plot-correlation.py -c all-apps.csv -H ./hw_run/QUADRO-V100/device-0/9.1/
```

### Accel-Sim Tuner

An automated tuner that automates configuration file generation from a detailed microbenchmark suite. You need to provide a C header file `hw_def` that contains minimal information about the hardware model. This file is used to configure and tune the microbenchmarks for the unduerline hardware. See an example of Ampere RTX 3060 card [here](https://github.com/accel-sim/accel-sim-framework/blob/dev/util/tuner/GPU_Microbenchmark/hw_def/ampere_RTX3070_hw_def.h). Then, compile and run the microbenchmarks and the tuner:

```bash
# Make sure PATH includes nvcc
# If your hardware has new compute capability, ensure to add it in the /GPU_Microbenchmark/common/common.mk
# Compile microbenchmarks
make -C ./util/tuner/GPU_Microbenchmark/

# Set the device id that you want to tune to
# If you do not know the device id, run ./tuner/GPU_Microbenchmark/bin/list_devices
export CUDA_VISIBLE_DEVICES=0

# Run the ubench and save output in stats.txt
./util/tuner/GPU_Microbenchmark/run_all.sh | tee stats.txt
# Run the tuner with the stats.txt from the previous step
./util/tuner/tuner.py -s stats.txt
```

The tuner.py script will parse the microbenchmarks output and generate a folder with the same device name (e.g. "RTX_3060"). The folder will contain the config files for GPGPU-Sim performance model and Accel-Sim trace-driven front-end that matche and model the underline hardware as much as possible. For more detilas about the Accel-Sim tuner and the microbemcakring suite, read [this](https://github.com/accel-sim/accel-sim-framework/tree/dev/util/tuner#readme).


### How do I quickly just run what GitHub action runs?

Install docker, then simply run:

```bash
docker run -v `pwd`:/accel-sim:rw ghcr.io/accel-sim/accel-sim-framework:ubuntu-24.04-cuda-12.8 /bin/bash short-tests.sh
```

If something is dying and you want to debug it - you can always run it in interactive mode:

```bash
docker run -it -v `pwd`:/accel-sim:rw ghcr.io/accel-sim/accel-sim-framework:ubuntu-24.04-cuda-12.8 /bin/bash
```

Then from within the docker run:
```bash
./short-tests.sh
```

You can also play around and do stuff inside the image (even debug the
simulator) - if you want to do this, installing gdb will help:
```bash
apt-get install gdb
```

Don't want to install docker?
Just use a linux distro with the packages detailed in dependencies, set
`CUDA_INSTALL_PATH`./short-tests.sh, the run `./short-tests.sh`.


## AccelWattch Overview

![AccelWattch Overview](https://github.com/VijayKandiah/accel-sim.github.io/blob/master/assets/img/accelwattch-flowchart.svg)

1. **Running AccelWattch SASS SIM**: To run *the simple example from bullet 1* with AccelWattch power estimations enabled using the *AccelWattch SASS SIM* model,
```bash
./util/job_launching/run_simulations.py -B rodinia_2.0-ft -C GV100-Accelwattch_SASS_SIM -T ./hw_run/traces/device-<device-num>/<cuda-version>/ -N myTest
```
This will use the *AccelWattch SASS SIM* xml configuration file for the power model. The configuration files for the AccelWattch power model presented in our [MICRO 2021 paper](http://paragon.cs.northwestern.edu/papers/2021-MICRO-AccelWattch-Kandiah.pdf) can be found [here](https://github.com/accel-sim/gpgpu-sim_distribution/tree/release-accelwattch/configs/tested-cfgs/SM7_QV100). Please look at `./util/job_launching/configs/define-standard-cfgs.yml` for a list of provided AccelWattch configurations. The *AccelWattch HYBRID* configuration provided there uses activity factors for L2 and NOC from Accel-Sim and the rest from hardware performance counters. You can create your own *AccelWattch HYBRID* configuration in this file with a different mix of AccelWattch activity factors from Accel-Sim and hardware execution.
Upon completion of simulations, AccelWattch power estimations are stored in a *accelwattch_power_report.log* in a per-kernel format in the run directory.

2. **Running AccelWattch HW or AccelWattch HYBRID:** To run *the simple example from bullet 1* with *AccelWattch HW* or *AccelWattch HYBRID* configurations,
```bash
./util/job_launching/run_simulations.py -B rodinia_2.0-ft -a -C <GV100-Accelwattch_SASS_HW or GV100-Accelwattch_SASS_HYBRID> -T ./hw_run/traces/device-<device-num>/<cuda-version>/ -N myTest
```
Note that *AccelWattch HW* and *AccelWattch HYBRID* configurations require hardware performance counter information for the target application stored in a *hw_perf.csv* file in the run directory. A sample *hw_perf.csv* file with performance counter information collected from a GV100 card for validation suite benchmarks used in our [MICRO 2021 paper](http://paragon.cs.northwestern.edu/papers/2021-MICRO-AccelWattch-Kandiah.pdf) is copied over to the run directory by default with the above *run_simulations.py* command. The *-a* argument for *run_simulations.py* is used to feed the application name to AccelWattch. Please make sure that there is a hardware performance counter information entry with the same application name in *hw_perf.csv* for AccelWattch to obtain activity factors from. Please look at example entries in the provided `./util/accelwattch/accelwattch_hw_profiler/hw_perf.csv`.

3. **Running AccelWattch PTX SIM**: To run *the simple example from bullet 1* with AccelWattch power estimations enabled using the *AccelWattch PTX SIM* model,
```bash
./util/job_launching/run_simulations.py -B rodinia_2.0-ft -C GV100-Accelwattch_PTX_SIM -N myTest
```

4. **Hardware Power and Performance Profiler**: The AccelWattch hardware profiler scripts are located at `./util/accelwattch/accelwattch_hw_profiler/` in this repository. For more information on how to use them, please look at [this](https://github.com/accel-sim/accel-sim-framework/blob/release/AccelWattch.md#hardware-profiling-for-accelwattch-validation) section in our MICRO'21 Artifact Manual.

5. **Microbenchmarks and Quadratic Optimization Solver**: The source code for the microbenchmarks used for AccelWattch dynamic power modeling are located [here](https://github.com/accel-sim/gpu-app-collection/tree/release-accelwattch/src/cuda/accelwattch-ubench) and can be compiled by following the README [here](https://github.com/accel-sim/gpu-app-collection/tree/release-accelwattch). The Quadratic Optimization Solver MATLAB script is located at `./util/accelwattch/quadprog_solver.m`.

6. **SASS to Power Component Mapping**: The header file `gpu-simulator/ISA_Def/accelwattch_component_mapping.h` contains the Accel-Sim instruction opcode to AccelWattch power component mapping and can be extended to support new SASS instructions for future architectures. Please look at the *opcode.h* files for respective GPU Architectures in the same directory `gpu-simulator/ISA_Def/` for SASS instruction to Accel-Sim opcode mapping.
