#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""First contact with t6050 over the m1n1 proxy.

Prints CPU identity registers and the boot ADT summary, and saves the raw ADT
handed over by iBoot to adt-t6050.bin in the current directory.
"""
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parents[1]))

from m1n1.setup import *

midr = u.mrs(MIDR_EL1)
mpidr = u.mrs(MPIDR_EL1)
part = (midr >> 4) & 0xfff
rev = (((midr >> 20) & 0xf) << 4) | (midr & 0xf)
print(f"MIDR_EL1  = {midr:#018x} (part {part:#x}, rev {rev:#x})")
print(f"MPIDR_EL1 = {mpidr:#018x}")
try:
    print(f"CurrentEL = {(u.mrs(CurrentEL) >> 2) & 3}")
except Exception as e:
    print(f"CurrentEL: n/a ({e})")

adt = u.get_adt()
pathlib.Path("adt-t6050.bin").write_bytes(adt)
print(f"ADT: {len(adt)} bytes saved to adt-t6050.bin")

chosen = u.adt["/chosen"]
print("compatible:", u.adt["/"].compatible)
print("chip-id:   ", hex(chosen.chip_id))
print("firmware:  ", chosen.firmware_version)
print("RAM:       ", hex(u.ba.mem_size))
