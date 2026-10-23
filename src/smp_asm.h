/* SPDX-License-Identifier: GPL-2.0-or-later */

#ifndef __SMP_ASM_H__
#define __SMP_ASM_H__

/*
 * t6050 has 18 CPUs. 24 (not 32) keeps the raw m1n1 image at or below 0x4D0000
 * bytes: larger raw boot objects are not started by iBoot on this machine.
 */
#define MAX_CPUS     24
#define MAX_EL3_CPUS 4

#define SECONDARY_STACK_SIZE 0x10000

#endif
