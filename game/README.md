# Patched game PRG

`patch_prg.py` makes `Dragon's Lair FMV v01 RAD.prg` from the original `Dragon's Lair FMV v01.prg`
(by mac of tugcs and daddlerTL, freeware, [CSDb](https://csdb.dk/release/?id=263962)):

```sh
python patch_prg.py "Dragon's Lair FMV v01.prg" "Dragon's Lair FMV v01 RAD.prg"
```

The ready-made PRG is in the release zip. The original game code is not changed except for one `jsr`:

- at `$192F` the call to `warte_auf_taste` (`$17EE`, wait for a key) on the "REU content required" screen now calls
  a new routine appended to the program at `$631C` (156 bytes);
- the routine checks that RAD-DL answers in `$DF1F`, sends `$A5` + part number + SID type, waits for `$5A` (loaded)
  read 32 times in a row, and returns to the game, which reads the REU again;
- if RAD-DL is not there, does not answer within about 30 s, cannot find the file, or the same part is requested
  twice in a row after a successful load, it calls `warte_auf_taste` exactly like the original.

The authors' names and the rest of the program stay as they are, as the game's freeware terms ask.
