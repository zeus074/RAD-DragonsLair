# Patched game PRG

`patch_prg.py` makes `Dragon's Lair FMV v01 RAD.prg` from the original `Dragon's Lair FMV v01.prg`
(by mac of tugcs and daddlerTL, freeware, [CSDb](https://csdb.dk/release/?id=263962)):

```sh
python patch_prg.py "Dragon's Lair FMV v01.prg" "Dragon's Lair FMV v01 RAD.prg"
```

The ready-made PRG is in the release zip. The original game code is not changed except for one `jsr`:

- at `$192F` the call to `warte_auf_taste` (`$17EE`, wait for a key) on the "REU content required" screen now calls
  a new routine appended to the program at `$631C` (401 bytes);
- the routine checks that RAD-DL answers in `$DF1F`, sends `$A5` + part number + SID type, waits for `$5A` (loaded)
  read 32 times in a row, and returns to the game, which reads the REU again;
- if RAD-DL is not there, does not answer within about 30 s, cannot find the file, or the same part is requested
  twice in a row after a successful load, it calls `warte_auf_taste` exactly like the original.

Since v1.1 the routine also guards the moment after the change, where a real C64 sometimes froze:

- the raster interrupt is off during the change, and the routine waits about 1/4 s before the game reads the REU again;
- CIA 2 timer B raises NMIs: if the player has not started within about 1.3 s, the routine restores the game variables
  (`$54`-`$7C`, saved at `$6700`) and reloads the part, up to 5 times. The player itself turns the watchdog off when it starts;
- after a recovery the next request carries `$01`, PC low, PC high and the number of recoveries instead of the SID type.
  RAD-DL keeps the type in use and the bytes end up in `RAD/dl-log.txt`.

## Black variant

`patch_prg_black.py` makes `Dragon's Lair FMV v01 RAD Black.prg` (v1.1 Black) from the same original PRG:

- the hook is at `$185A` instead of `$192F`, so the request is sent before the game writes the "REU content required" text;
  on success the routine (426 bytes) jumps straight to the REU check at `$0939`, in every other case the game draws the
  screen and waits for a key as usual;
- the display stays off (`$D011` bit 4 = 0, black border) from `$5C2E` until the video starts;
- `warte_auf_taste` turns the display on again, so every message that waits for a key is visible.

The authors' names and the rest of the program stay as they are, as the game's freeware terms ask.
