#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Direct (non-hypervisor) Linux boot for t6050 bring-up.

Stripped-down tools/linux.py: no cpufreq_init() (unsupported on t6050),
no secondary CPU start (the bring-up DT has only the boot CPU), no u-boot.
"""
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parents[1]))

import argparse

parser = argparse.ArgumentParser(description='t6050 direct Linux loader')
parser.add_argument('kernel', type=pathlib.Path, help="Image.gz")
parser.add_argument('dtb', type=pathlib.Path)
parser.add_argument('initramfs', type=pathlib.Path)
parser.add_argument('-b', '--bootargs', type=str, required=True)
args = parser.parse_args()

from m1n1.setup import *

kernel_gz = args.kernel.read_bytes()
dtb = args.dtb.read_bytes()
initramfs = args.initramfs.read_bytes()

print(f'Setting boot args: "{args.bootargs}"')
p.kboot_set_chosen("bootargs", args.bootargs)

gz_addr = u.malloc(len(kernel_gz))
print(f"Loading {len(kernel_gz)} bytes of Image.gz to {gz_addr:#x}...")
iface.writemem(gz_addr, kernel_gz, True)

dtb_addr = u.malloc(len(dtb))
print(f"Loading DTB to {dtb_addr:#x}...")
iface.writemem(dtb_addr, dtb)

kernel_size = 512 * 1024 * 1024
kernel_base = u.memalign(2 * 1024 * 1024, kernel_size)
print(f"Kernel base: {kernel_base:#x}")

initramfs_base = u.memalign(65536, len(initramfs))
print(f"Loading {len(initramfs)} initramfs bytes to {initramfs_base:#x}...")
iface.writemem(initramfs_base, initramfs, True)
p.kboot_set_initrd(initramfs_base, len(initramfs))

if p.kboot_prepare_dt(dtb_addr):
    print("DT prepare failed")
    sys.exit(1)
print("DT prepared")

iface.dev.timeout = 40
print("Uncompressing kernel...")
size = p.gzdec(gz_addr, len(kernel_gz), kernel_base, kernel_size)
if size < 0:
    raise Exception("Decompression error!")
print(f"Kernel: {size} bytes")

p.dc_cvau(kernel_base, size)
p.ic_ivau(kernel_base, size)

u.msr(DAIF, 0xc0)
print("Booting Linux. From here on, output is on the MacBook screen.")
p.kboot_boot(kernel_base)
