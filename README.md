# m1n1 for M5 Max (t6050) — unofficial fork

This is a personal, **unofficial** fork of [AsahiLinux/m1n1](https://github.com/AsahiLinux/m1n1)
with changes for the Apple M5 Max (SoC **t6050**, tested on MacBook Pro 14" Mac17,7, board J714c).
It should also apply to other M5 Max machines, but only J714c has been tested.

The Linux side (device tree, kernel patches, initramfs, hardware notes) lives in
[linux-m5max-t6050](https://github.com/ilytimua/linux-m5max-t6050).

- Base: upstream m1n1 commit `7cde7d1a` ("experiments: Fix SPRR access bit names"); the full
  upstream history is kept, the t6050 changes are the commits on top of it.
- What the changes do: start the 18 CPU cores on t605x (linear start mask), `idle=wfisave`,
  MPIDR fixup, GPU firmware/carveout reservations, DAPF skip, MTP firmware reservation,
  early framebuffer console, and proxyclient tools (`proxyclient/tools/t6050_*.py`,
  `tools/t6050_patch.py`). SMP needs the macOS 27.3 (or later) boot loader on the volume that
  holds the raw boot object.

## Honest note: AI-assisted work, not an Asahi contribution

The t6050 changes in this fork were written with heavy help from an AI assistant
(Anthropic's Claude), driven and tested on real hardware by me. **This is not an Asahi Linux
contribution.** The Asahi Linux project does not accept AI/LLM-assisted work (see
[AGENTS.md](AGENTS.md) and <https://asahilinux.org/slop/>), so please do not submit anything
from this fork upstream and do not report problems with it to the Asahi developers. Use it at
your own risk; it is experimental bring-up code.

No Apple binaries, firmware, ADT dumps, serial numbers or other machine identifiers are included.

## Thanks to Asahi Linux

Huge thanks to the [Asahi Linux](https://asahilinux.org/) developers. Without m1n1, their
drivers and the years of reverse engineering behind them, none of this would have been
possible. And special thanks for their bug report to Apple about secondary cores not starting
from a custom raw boot object on M5 Pro / M5 Max / M5 Ultra — the fix in the macOS 27.3 boot
loader is what made SMP work here. Without them everything would have been much harder.

## License

Same as upstream m1n1: MIT (see [LICENSE](LICENSE), [LICENSE.MIT](LICENSE.MIT) and
[3rdparty_licenses](3rdparty_licenses)). All upstream copyrights are kept.

---

# m1n1: A bootloader and experimentation playground for Apple Silicon

## Building

You need an `aarch64-linux-gnu-gcc` cross-compiler toolchain (or a native one, if running on ARM64).
You will also need to install the `aarch64-unknown-none-softfloat` toolchain for rust.

```shell
$ rustup target add aarch64-unknown-none-softfloat
```

```shell
$ git clone --recursive https://github.com/AsahiLinux/m1n1.git
$ cd m1n1
$ make
```

To build on a native ARM64 machine:
* On Linux, use `make ARCH=`.
* On macOS using Homebrew:
```shell
$ brew install llvm lld
$ make
```
* On macOS using MacPorts:
```shell
$ sudo port install llvm clang
$ sudo port select llvm llvm-mp-<version>
$ make
```

The output will be in `build/m1n1.macho`.

To build verbosely, use `make V=1`.

### Building using the container setup

If you have a container runtime installed, like Podman or Docker, you can make use of the compose setup, which contains all build dependencies.

```shell
$ git clone --recursive https://github.com/AsahiLinux/m1n1.git
$ cd m1n1
$ podman-compose run m1n1 make
$ # or
$ docker-compose run m1n1 make
```

## Usage

Our [wiki](https://asahilinux.org/docs/sw/m1n1-user-guide/) has more information on how to
use m1n1.

To install on an OS container based on macOS <12.1, use `m1n1.macho`:

```shell
kmutil configure-boot -c m1n1.macho -v <path to your OS volume>
```

To install on an OS container based on macOS >=12.1, use `m1n1.bin`:

```shell
kmutil configure-boot -c m1n1.bin --raw --entry-point 2048 --lowest-virtual-address 0 -v <path to your OS volume>
```

## Payloads

m1n1 supports running payloads by simple concatenation:

```shell
$ cat build/m1n1.macho Image.gz build/dtb/apple-j274.dtb initramfs.cpio.gz > m1n1-payload.macho
$ cat build/m1n1.bin Image.gz build/dtb/apple-j274.dtb initramfs.cpio.gz > m1n1-payload.bin
```

Supported payload file formats:

* Kernel images (or compatible). Must be compressed or last payload.
* Devicetree blobs (FDT). May be uncompressed or compressed.
* Initramfs cpio images. Must be compressed.

Supported compression formats:

* gzip
* xz

## License
m1n1 was made available under the terms of the [MIT license](LICENSE.MIT)
until version 1.9.9. Code present in those releases continues to be available
under that same license. Starting from version 2.0.0, m1n1 is licensed
under the terms of the [GNU General Public License version 2](LICENSE) (or later); any
code checked in thereafter is available under the terms of the GPL exclusively.

* Copyright The Asahi Linux Contributors

Please see the Git history for authorship information.

Portions of m1n1 are based on mini:

* Copyright (C) 2008-2010 Hector Martin "marcan" <marcan@marcan.st>
* Copyright (C) 2008-2010 Sven Peter <sven@svenpeter.dev>
* Copyright (C) 2008-2010 Andre Heider <a.heider@gmail.com>

m1n1 embeds libfdt, which is dual [BSD](3rdparty_licenses/LICENSE.BSD-2.libfdt) and
[GPL-2](3rdparty_licenses/LICENSE.GPL-2) licensed and copyright:

* Copyright (C) 2014 David Gibson <david@gibson.dropbear.id.au>
* Copyright (C) 2018 embedded brains GmbH
* Copyright (C) 2006-2012 David Gibson, IBM Corporation.
* Copyright (C) 2012 David Gibson, IBM Corporation.
* Copyright 2012 Kim Phillips, Freescale Semiconductor.
* Copyright (C) 2016 Free Electrons
* Copyright (C) 2016 NextThing Co.

The ADT code in mini is also based on libfdt and subject to the same license.

m1n1 embeds [minlzma](https://github.com/ionescu007/minlzma), which is
[MIT](3rdparty_licenses/LICENSE.minlzma) licensed and copyright:

* Copyright (c) 2020 Alex Ionescu

m1n1 embeds a slightly modified version of [tinf](https://github.com/jibsen/tinf), which is
[ZLIB](3rdparty_licenses/LICENSE.tinf) licensed and copyright:

* Copyright (c) 2003-2019 Joergen Ibsen

m1n1 embeds portions taken from
[arm-trusted-firmware](https://github.com/ARM-software/arm-trusted-firmware), which is
[BSD](3rdparty_licenses/LICENSE.BSD-3.arm) licensed and copyright:

* Copyright (c) 2013-2020, ARM Limited and Contributors. All rights reserved.

m1n1 embeds [Doug Lea's malloc](ftp://gee.cs.oswego.edu/pub/misc/malloc.c) (dlmalloc), which is in
the public domain ([CC0](3rdparty_licenses/LICENSE.CC0)).

m1n1 embeds portions of [PDCLib](https://github.com/DevSolar/pdclib), which is in the public
domain ([CC0](3rdparty_licenses/LICENSE.CC0)).

m1n1 embeds the [Source Code Pro](https://github.com/adobe-fonts/source-code-pro) font, which is
licensed under the [OFL-1.1](3rdparty_licenses/LICENSE.OFL-1.1) license and copyright:

* Copyright 2010-2019 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'. All Rights Reserved. Source is a trademark of Adobe in the United States and/or other countries.
* This Font Software is licensed under the SIL Open Font License, Version 1.1.

m1n1 embeds portions of the [dwc3 usb linux driver](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/drivers/usb/dwc3/core.h?id=7bc5a6ba369217e0137833f5955cf0b0f08b0712), which was [BSD-or-GPLv2 dual-licensed](3rdparty_licenses/LICENSE.BSD-3.dwc3) and copyright
* Copyright (C) 2010-2011 Texas Instruments Incorporated - http://www.ti.com

m1n1 embeds portions of [musl-libc](https://musl.libc.org/)'s floating point library, which are MIT licensed and copyright
* Copyright (c) 2017-2018, Arm Limited.

m1n1 embeds some rust crates. Licenses can be found in the vendor directory for every crate.
