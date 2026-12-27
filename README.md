<p align="center"><b>English</b> · <a href="README.it.md">Italiano</a></p>

# RAD-DL - Dragon's Lair FMV on the RAD Expansion Unit, without resets

**RAD-DL** is a small change to the firmware of the [RAD Expansion Unit](https://github.com/frntc/RAD) (v014) and to the
C64 game **Dragon's Lair FMV v01**, so that the game can load its 17 REU images by itself, without resetting the C64.

<p align="center"><img src="docs/images/dragonslair-title.png" width="640" alt="Dragon's Lair FMV title screen on the C64"></p>

### → [Illustrated guide: retrofixer.it/en/rad-dragons-lair](https://retrofixer.it/en/rad-dragons-lair/)
### → [Download: Releases](https://github.com/zeus074/RAD-DragonsLair/releases/latest)

## The problem

Dragon's Lair FMV for the C64 (by mac of tugcs and daddlerTL) uses **17 REU images of 16 MB** (`DrL-00` … `DrL-16`).
When the game needs the next part, it shows *"REU content required"* and waits for a key: on an Ultimate the file
loads by itself, on other devices you swap it by hand. On the RAD the swap is done from the RAD menu, which takes over
the C64 and **resets it** at the end, so the game is lost.

## The fix

- **Game**: instead of waiting for a key, the patched PRG writes the part number and the SID type into two spare REU
  registers (`$DF1E`/`$DF1F`) and waits for the answer.
- **Firmware**: the RAD sees the request, reads the matching file from the SD card (about 1.8 s for 16 MB) without
  touching the C64, and answers in `$DF1F`. The game reads the REU again and carries on.

Tested on real hardware: the whole game played from start to finish.

## What is new in v1.1

With v1.0 the game sometimes froze right after a part change (empty blue screen, light blue border), although the RAD had
read the file correctly. The v1.1 game waits 1/4 s after each change and starts a watchdog (CIA 2 timer B, NMI): if the video
does not start within about 1.3 s, the game reloads that part by itself and carries on. The physical cause of the freeze was
**not found**: in simulation the watchdog recovered 375 random crashes out of 400 (v1.0: 4 out of 60), so a freeze is still
possible. On a real C64, v1.1 has been played through once: 16 part changes out of 16, no freeze.

Only the PRG changed: coming from v1.0, just replace `Dragon's Lair FMV v01 RAD.prg`. The firmware is the same.

## v1.1 Black: black screen while loading

[Release v1.1-black](https://github.com/zeus074/RAD-DragonsLair/releases/tag/v1.1-black) is a variant of the v1.1 game: the
VIC-II display is off while the RAD loads the next part, so the screen stays black for about 2.5 s instead of showing
*"REU content required"*. If the file is missing or the RAD does not answer, the screen comes back on with the instructions.
Same firmware: only `Dragon's Lair FMV v01 RAD Black.prg` changes. So far it has been tested in an emulator (VICE with a
simulated RAD-DL), not yet on a real C64.

## Install and play

1. Back up the RAD SD card (official v014 firmware).
2. Copy `kernel_rad_dl.img` from the release zip to the root of the SD card, next to `kernel_rad.img` (keep that one).
3. In `config.txt` change `kernel=kernel_rad.img` to `kernel=kernel_rad_dl.img`.
4. Put all 17 `.reu` files of your set (`8580`, `6581` or `FPGA`) in the same folder, with their original names.
   Get them from the game's official download ([CSDb](https://csdb.dk/release/?id=263962)); they are not in this repo.
5. In the RAD menu pick `DrL-00-xxxx.reu` of the set you use, then start `Dragon's Lair FMV v01 RAD.prg`.
6. In the game menu set **SOUND** to match the files (8580, 6581, FPGASID / Ultimate Audio → FPGA). The rest is automatic.

## Differences from the stock RAD v014

| Feature | Official v014 | RAD-DL |
|---|---|---|
| REU image change requested by the C64, no reset | no | **yes** |
| Log file `RAD/dl-log.txt` on the SD card (one line per change) | no | **yes** |
| IECBuddy and printer through IECBuddy | yes | **no** (those sources are not public) |
| Menu, REU, GeoRAM, program loading | yes | same as v014 |
| Circle release | newer | Step44.3 |

**If you need a feature that is missing here, put `kernel=kernel_rad.img` back in `config.txt`** and the RAD is exactly as before.

The patched PRG on a stock RAD, an Ultimate, VICE or a real REU behaves like the original (shows the file name and
waits for a key). The original PRG on RAD-DL works as on the stock firmware.

## Protocol

| Register | Read | Write |
|---|---|---|
| `$DF1F` | `$52` RAD-DL ready, `$5A` last load OK, `$EE` file not found / read error | `$A5` starts a request |
| `$DF1E` | part number of the last load | 5 bytes after `$A5`: part number (0-99) and SID type (`"8580"`, `"6581"`, `"FPGA"`) |

The firmware builds the file name from the image picked in the RAD menu (it replaces `-NN-` and the 4 characters before
the dot), reads it in checked 1 MB blocks with up to 3 retries and appends a line to `RAD/dl-log.txt`. The game routine
(401 bytes at `$631C`) accepts an answer only after 32 identical reads, times out after about 30 s, and falls back to the
original key wait in every error case.

## Repository

- `firmware/RAD/` - full sources of the built firmware (based on [frntc/RAD](https://github.com/frntc/RAD) `Source/Firmware`, commit `bfa6d48`)
- `firmware/patches/rad-firmware-dl.patch` - all changes against frntc/RAD
- `firmware/patches/circle-step44.3.patch`, `firmware/Config.mk` - Circle configuration
- `firmware/BUILD.md` - how to build `kernel_rad_dl.img`
- `game/patch_prg.py` - makes the patched PRG from the original one and contains the 6502 routine

## Credits and licences

- **RAD Expansion Unit**, hardware and firmware: [frntc](https://github.com/frntc/RAD). Firmware GPL-3.0, hardware CC BY-NC-SA 4.0.
- **Circle**, bare metal environment for the Raspberry Pi: Rene Stange, [rsta2/circle](https://github.com/rsta2/circle), GPL-3.0.
- **Dragon's Lair FMV v01** for the C64: **mac of tugcs** and **daddlerTL** (freeware), [CSDb release](https://csdb.dk/release/?id=263962).
  Conversion of Cinematronics' 1983 laserdisc game. As the authors ask for altered versions, their names stay in the
  file and the source of the change is in `game/patch_prg.py`.
- **RAD-DL**: [RetroFixer](https://retrofixer.it), December 2026. Released under the GPL-3.0 (see `LICENSE`), without any warranty.
