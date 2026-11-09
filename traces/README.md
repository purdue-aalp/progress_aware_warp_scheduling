# Traces

| Directory | Contents |
|---|---|
| `example77_fp16_b1_h64_q1024_k1024_d128/` | The archetype: the raw trace of the CUTLASS kernel from which all attention traces in the paper are generated |
| `tb1_softmax8x90_gemm8x90/` | One generated trace (8 softmax warps and 8 GEMM warps, 90 loop iterations each), used for the refresh-period experiment (paper Table IV) |

## The archetype trace

`example77_fp16_b1_h64_q1024_k1024_d128/kernel-4-ctx_0x641267dc1560.traceg.xz`
is the fused multi-head attention forward kernel of CUTLASS example 77
(`77_blackwell_fmha`, fp16 variant), traced on a B200 at head count 64,
sequence length 1024, context length 1024 and head dimension 128. The kernel
is `cutlass::fmha::kernel::Sm100FmhaFwdKernelTmaWarpspecialized` with a
256x128x128 tile and no masking.

The trace holds one thread block of 16 warps. Their roles, as assigned in
`kernel/sm100_fmha_fwd_kernel_tma_warpspecialized.hpp` of example 77, are:

| Warps | Role |
|---|---|
| 0-3 | Softmax0 |
| 4-7 | Softmax1 |
| 8-11 | Correction |
| 12 | MMA (issues the GEMMs) |
| 13 | Load (TMA) |
| 14 | Epilogue |
| 15 | Empty |

The trace is the output of the tracer in `util/tracer_nvbit/tracer_tool/`
(see [Components not included (NDA)](../README.md#components-not-included-nda))
and has not been post-processed. Its mbarrier operations are in their
original form.

## How the generated traces are derived from the archetype

A generated trace keeps the archetype's header and replaces its warps with
copies of two regions of the archetype: one loop iteration of a softmax warp
and one loop iteration of the MMA warp. Each instruction is then annotated
with the progress information that PAWS reads.

The steps below regenerate `tb1_softmax8x90_gemm8x90/` from the archetype.
Run them from the repository root with `xz` and Python 3 installed. Given the
stall counts that step 4 extracts, these steps reproduce the published trace
byte for byte.

```bash
REPO=$PWD
WORK=$(mktemp -d)
cp traces/example77_fp16_b1_h64_q1024_k1024_d128/kernel-4-ctx_0x641267dc1560.traceg.xz $WORK/
make -C util/control_bit_tool
make -C util/suffix_sum_tool
```

### 1. Remove the spin loops

When an mbarrier wait does not succeed immediately, the warp branches to an
out-of-line retry loop (`SYNCS.PHASECHK.TRANS64.TRYWAIT`, `NANOSLEEP.SYNCS`,
`SYNCS.PHASECHK.TRANS64`, `BRA`) and spins until the barrier phase completes.
How many iterations it spins is an artifact of the traced run, so these loops
are removed. In this kernel all of that code is placed after the kernel
body's final `EXIT` at PC `0xe6e0`. The following command drops every traced
instruction past that PC:

```bash
cd $WORK
xz -dc kernel-4-ctx_0x641267dc1560.traceg.xz | python3 -c '
import re, sys
for line in sys.stdin:
    m = re.match(r"([0-9a-f]+) ", line)
    if m and int(m.group(1), 16) > 0xe6e0:
        continue
    sys.stdout.write(line)
' | xz -T0 > kernel-4-ctx_0x641267dc1560.no_spinloop_traceg.xz
```

The script originally used for this step is not preserved. This command
reproduces the line numbers and contents of the regions that step 2 extracts.

### 2. Identify the softmax and GEMM regions

The two regions are located by their PC ranges in the kernel's SASS. Each
region is one iteration of the warp's main loop, ending at the loop's
backward branch:

| Region | Warp | PCs | Lines in the step 1 output | Instructions |
|---|---|---|---|---|
| softmax | 0 (Softmax0) | `0xc910`-`0xe5b0` | 292-744 | 453 |
| gemm | 12 (MMA) | `0xb1d0`-`0xbfd0` | 40038-40262 | 225 |

[util/make_synthetic_trace/example_program_structure.json](../util/make_synthetic_trace/example_program_structure.json)
records these line ranges in the format the generator reads:

```bash
cp $REPO/util/make_synthetic_trace/example_program_structure.json $WORK/program_structure.json
```

### 3. Generate the trace

[util/make_synthetic_trace](../util/make_synthetic_trace) writes a trace with
the requested number of softmax and GEMM warps, each repeating its region the
requested number of times. It also sets the header's grid and block
dimensions to match. The trace is written next to `program_structure.json`:

```bash
cd $REPO/util/make_synthetic_trace
python3 main.py --json_file $WORK/program_structure.json \
    --softmax_warp 8 --softmax_dup 90 --gemm_warp 8 --gemm_dup 90 --tb_count 1
# writes $WORK/synthetic_tb1_softmax8x90_gemm8x90.traceg.xz
```

[aug13_trace_generation_script.py](../util/make_synthetic_trace/aug13_trace_generation_script.py)
runs this step over a sweep of warp counts and repetition counts. It needs
the `parallel_manager` Python package (`pip install parallel_manager`) and is
run from `util/make_synthetic_trace` with the path to `program_structure.json`:

```bash
cd $REPO/util/make_synthetic_trace
python3 aug13_trace_generation_script.py $WORK/program_structure.json
```

### 4. Annotate with SASS stall counts

[util/control_bit_tool](../util/control_bit_tool) reads the control codes of
each instruction from the kernel's `.cubin` and appends them to the
instruction's trace line. Only the first field, the stall count, is used in
step 5.

```bash
cd $WORK
$REPO/util/control_bit_tool/control_bit_tool \
    synthetic_tb1_softmax8x90_gemm8x90.traceg.xz \
    synthetic_tb1_softmax8x90_gemm8x90.control_bit_traceg.xz \
    <example 77 fp16 sm_100a .cubin>
```

The `.cubin` of the traced kernel is not included. It was built from a
modified copy of CUTLASS, and building example 77 from public CUTLASS gives
different SASS (for example, different register allocation), and therefore
different stall counts. The stall counts of the original `.cubin` are
recoverable from the published generated trace: within a warp, an
instruction's stall count is the difference between its suffix sum and the
next instruction's.

### 5. Compute the progress bits

[util/suffix_sum_tool](../util/suffix_sum_tool) replaces the appended control
codes with two fields: a barrier counter (`|0`) and the suffix sum of stall
counts from that instruction to the end of its warp. The suffix sum is the
warp's remaining work, which PAWS uses to order warps. The tool's default
configuration defines no barrier points, so the counter stays at 0 and each
warp is one group.

```bash
$REPO/util/suffix_sum_tool/suffix_sum_tool \
    synthetic_tb1_softmax8x90_gemm8x90.control_bit_traceg.xz \
    kernel_tb1_softmax8x90_gemm8x90.suffix_sum_traceg.xz
echo kernel_tb1_softmax8x90_gemm8x90.suffix_sum_traceg.xz > kernelslist.g
```

The trace and `kernelslist.g` are now in the form of
`tb1_softmax8x90_gemm8x90/` and can be simulated as described in the
[top-level README](../README.md#running).

[util/mbarrier_to_nbarrier](../util/mbarrier_to_nbarrier) was not applied to
the generated traces.
