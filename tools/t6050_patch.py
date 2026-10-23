#!/usr/bin/env python3
"""Apply the t6050 (M5 Max, J714c) bring-up changes to this m1n1 tree.

1. dapf: skip dart-aop / dart-isp0 on t605x (DAPF writes SError, Exclave-owned).
2. kboot: reserve the MTP firmware segments (like DCP/SIO) via alias "mtp".
3. kboot: on t605x append "applefb=... earlycon=efifb" for the early fb console.
4. main: on t605x wait a few seconds for a USB proxy before booting a payload.
Run from the m1n1 tree root. Idempotent; output is clang-formatted.
"""
import pathlib

def patch(path, old, new, marker):
    p = pathlib.Path(path)
    s = p.read_text()
    if marker in s:
        print(f"{path}: already patched")
        return
    assert s.count(old) == 1, (path, old[:60])
    p.write_text(s.replace(old, new))
    print(f"{path}: patched")

# 0. chip ids (T6050/T6051) for dapf.c and main.c, keeping includes sorted
patch("src/dapf.c", '#include "pmgr.h"\n#include "string.h"\n',
      '#include "pmgr.h"\n#include "soc.h"\n#include "string.h"\n', '#include "soc.h"')
patch("src/main.c", '#include "smp.h"\n#include "string.h"\n',
      '#include "smp.h"\n#include "soc.h"\n#include "string.h"\n', '#include "soc.h"')

# 0b. smaller .bss: iBoot does not start raw images larger than 0x4D0000 here
patch("src/smp_asm.h", "#define MAX_CPUS     32\n",
      "/*\n * t6050 has 18 CPUs. 24 (not 32) keeps the raw m1n1 image at or below 0x4D0000\n"
      " * bytes: larger raw boot objects are not started by iBoot on this machine.\n */\n"
      "#define MAX_CPUS     24\n", "#define MAX_CPUS     24")

# 1. DAPF
patch("src/dapf.c",
"""    while (entry->path != NULL) {
        if (adt_path_offset(adt, entry->path) < 0) {
            entry++;
            continue;
        }""",
"""    while (entry->path != NULL) {
        if (adt_path_offset(adt, entry->path) < 0) {
            entry++;
            continue;
        }
        /* t605x: these DAPFs belong to Exclave-owned blocks, writing them SErrors */
        if ((chip_id == T6050 || chip_id == T6051) && (!strcmp(entry->path, "/arm-io/dart-aop") ||
                                                       !strcmp(entry->path, "/arm-io/dart-isp0"))) {
            printf("dapf: skipping %s on t605x\\n", entry->path);
            entry++;
            continue;
        }""", "skipping %s on t605x")

# 2 + 3. kboot
patch("src/kboot.c",
"""    if (!cpu_features->apple_sysregs_unlocked) {
        /*
         * M4 and later lose architectural state in WFI and WFIT. Add the""",
"""    if ((chip_id == T6050 || chip_id == T6051) && cur_boot_args.video.base) {
        /*
         * t605x bring-up: describe the notchless framebuffer for the
         * applefb= + earlycon=efifb early console, unless already given.
         */
        const char *args = fdt_getprop(dt, node, "bootargs", NULL);
        if (!args || !strstr(args, "applefb=")) {
            u64 fb_base, fb_height;
            char to_append[96];
            int oldlen, newlen;
            void *prop_data;

            get_notchless_fb(&fb_base, &fb_height);
            snprintf(to_append, sizeof(to_append), " applefb=%lx,%lu,%lu,%lu earlycon=efifb",
                     fb_base, cur_boot_args.video.width, fb_height, cur_boot_args.video.stride);
            printf("FDT: appending to bootargs:%s\\n", to_append);

            if (!fdt_get_property(dt, node, "bootargs", &oldlen) || oldlen < 1)
                oldlen = 1;
            newlen = oldlen + strlen(to_append);
            if (fdt_setprop_placeholder(dt, node, "bootargs", newlen, &prop_data))
                bail("FDT: failed to append to 'bootargs' property\\n");
            memcpy(prop_data + oldlen - 1, to_append, strlen(to_append) + 1);
        }
    }

    if (!cpu_features->apple_sysregs_unlocked) {
        /*
         * M4 and later lose architectural state in WFI and WFIT. Add the""", "t605x bring-up: describe the notchless")

patch("src/kboot.c",
"""    if (dt_reserve_asc_firmware("/arm-io/isp", "/arm-io/isp0", "isp", false, isp_iova_base()))
        return -1;""",
"""    if (dt_reserve_asc_firmware("/arm-io/isp", "/arm-io/isp0", "isp", false, isp_iova_base()))
        return -1;
    /* t605x: MTP (keyboard/trackpad) keeps its OS log in DRAM, reserve all segments */
    if ((chip_id == T6050 || chip_id == T6051) && fdt_get_alias(dt, "mtp") &&
        dt_reserve_asc_firmware("/arm-io/mtp", NULL, "mtp", false, 0))
        return -1;""", "MTP (keyboard/trackpad) keeps its OS log")

# 4. proxy window before payload
patch("src/main.c",
"""    printf("Checking for payloads...\\n");
""",
"""#ifndef BRINGUP
    if ((chip_id == T6050 || chip_id == T6051) && !usb_up) {
        /* t605x bring-up: give a PC a short window to take over via the proxy */
        usb_init();
        usb_iodev_init();
        usb_up = true;

        printf("Waiting 5 s for a proxy connection (t605x)... ");
        for (int i = 0; i < 500; i++) {
            for (int j = 0; j < USB_IODEV_COUNT; j++) {
                iodev_id_t iodev = IODEV_USB0 + j;

                if (!(iodev_get_usage(iodev) & USAGE_UARTPROXY))
                    continue;

                usb_iodev_vuart_setup(iodev);
                iodev_handle_events(iodev);
                if (iodev_can_write(iodev) || iodev_can_write(IODEV_USB_VUART)) {
                    printf(" Connected!\\n");
                    uartproxy_run(NULL);
                    return;
                }
            }
            mdelay(10);
        }
        printf(" none\\n");
    }
#endif

    printf("Checking for payloads...\\n");
""", "Waiting 5 s for a proxy connection (t605x)")
