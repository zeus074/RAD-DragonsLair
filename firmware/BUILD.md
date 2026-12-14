# Building kernel_rad_dl.img

The firmware is the RAD v014 firmware from [frntc/RAD](https://github.com/frntc/RAD) (`Source/Firmware`, commit `bfa6d48`)
with the changes in `patches/rad-firmware-dl.patch`, built with [Circle](https://github.com/rsta2/circle) Step44.3.

## Changes to the RAD firmware

- `rad_reu.cpp`: writes to the REU registers `$DF1E`/`$DF1F` (request `$A5` + 5 bytes) are stored; a complete request
  makes the REU loop return to `rad_main.cpp`, like the menu button does.
- `rad_main.cpp`: `reuSwapLoad()` builds the file name from the image picked in the menu, mounts the SD card (up to
  3 tries), reads the file in checked 1 MB blocks (up to 3 tries), writes `RAD/dl-log.txt` and answers in `$DF1F`
  (`$5A` loaded, `$EE` error; `$52` = ready).
- `rad_iecdevice_stub.cpp`: IECBuddy / printer are stubbed out, because their sources are not public.
- `dirscan.cpp`, `rad_hijack.cpp` (`#include <ctype.h>`), `rad_reu.h` (`reuUsingPolling(int step = 0)`), `Makefile`
  (adds the stub): small fixes needed to build.

The REU loop `reuUsingPolling` grows from 0x1768 to 0x17F0 bytes and still fits in the 0x1A00 bytes that are preloaded
into the cache; no extra stack accesses.

## Steps

Toolchain used: `gcc-arm-10.3-2021.07` `aarch64-none-elf` (Windows, with GNU make).

```sh
git clone https://github.com/rsta2/circle && cd circle && git checkout Step44.3
git apply ../RAD-DragonsLair/firmware/patches/circle-step44.3.patch
cp ../RAD-DragonsLair/firmware/Config.mk .          # AARCH 64, RASPPI 3

# build the Circle libraries the RAD links against
for d in lib lib/fs lib/sched addon/SDCard addon/fatfs addon/linux; do (cd $d && make) ; done

cp -r ../RAD-DragonsLair/firmware/RAD app/RAD
cd app/RAD && make                                  # -> kernel8.img
cp kernel8.img kernel_rad_dl.img
```

`circle-step44.3.patch` sets 64-bit / Raspberry Pi 3 in `Rules.mk`, takes `app/Rules.mk` and the `sysconfig.h`
options (`REALTIME`, `NO_USB_SOF_INTR`, kernel size…) from the RAD repository, and enables relative paths in FatFs
(`FF_FS_RPATH 1`).
