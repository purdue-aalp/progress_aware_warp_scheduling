MBarriers (memory-based barriers) are a new programming concept. They are not
currently supported in Accel-Sim and GPGPU-Sim. However, the barrier semantics
of MBarriers remains largely similar to the generic barrier: an exepcted arrival
count, the blocking "wait" or "sync" operation, the non-blocking "arrive"
operation. Therefore, it is possible to carefully replace mbarrier instructions
from a trace and replace them with named barriers, which the Accel-Sim simulator
supports.

# Equivalent operations:
## Barrier arrive:
mbarrier: `SYNCS.ARRIVE`, `UTCBAR`
Named barrier: `BAR.ARV`

## Barrier wait:
mbarrier: `SYNCS.PHASECHK`
Named barrier: `BAR.SYNC.DEFER_BLOCKING`


# Special handling
Step 1: remove spin loops from the mbarrier trace. This can be done using any
line editor by removing all lines that start with a PC value within a specific
range. 

Step 2: Replace SYNCS.ARRIVE and UTCBAR with BAR.ARV. Replace SYNCS.PHASECHK
with BAR.SYNC.DEFER_BLOCKING. Use mbarrier memory address in one of the
immediate fields for named barrier id. 

# What the user provides
- A trace file.
- A range of PC values that cover spin loop instructions to be removed from the
  trace.
- A map from mbarrier address, to the number of participating threads in this
  barrier.

# Example
- Trace file:
warp = 7
e3f0 ffffffff 1 R255 SYNCS.ARRIVE.TRANS64.RED.A1T0 2 R0 R255 4 1 0x28468 0 0 0 Val 1 00000000 1 00600000 1 00000000 
e3f0 ffffffff 1 R255 SYNCS.ARRIVE.TRANS64.RED.A1T0 2 R0 R255 4 1 0x28468 0 0 0
Val 1 00000000 1 00600000 1 00000000 
warp = 12
a430 ffffffff 0 SYNCS.PHASECHK.TRANS64.TRYWAIT 2 R0 R3 4 1 0x28468 0 0 0 Val 1 00000000 1 80000000 
b520 ffffffff 0 SYNCS.PHASECHK.TRANS64.TRYWAIT 2 R0 R17 4 1 0x28468 0 0 0 Val 1 00000100 1 00000000 

- Spinloop range:
0x12e00 - 0x14000

- 0x28468 => 160 threads (5 warps participating)

- Result:
warp = 7
e3f0 ffffffff 0 BAR.ARV 0 0 2 164968 160
e3f0 ffffffff 0 BAR.ARV 0 0 2 164968 160
warp = 12
a430 ffffffff 0 BAR.SYNC.DEFER_BLOCKING 0 0 2 164968 160
b520 ffffffff 0 BAR.SYNC.DEFER_BLOCKING 0 0 2 164968 160