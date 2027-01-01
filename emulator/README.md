# The changed ares, and the player

`build.sh` downloads the official ares v148 source, applies `ares-v148-console-sound.patch`, and puts `n64.dll` and the video writer `enc.exe` into `emulator/build/`. Requirements are in the [main README](../README.md).

```
python emulator/play.py <your ROM.z64>                     plays the run from power-on and prints what happens
python emulator/play.py <your ROM.z64> --video out.mp4     also records it
python emulator/play.py <your ROM.z64> --phase 0           another start of the sound clock (0 to 1465)
```

`play.py` only feeds in the controller. It never writes memory and never loads a state. `host.cpp` can do both, which the route search uses for trying things out.

## Settings of this run
| Setting | Value | Why |
|---|---|---|
| Start of the sound clock | 366 | not known for real consoles. The others have not been shown to work |
| Exact mode (interpreters) | controller reads 150761 to 151090 | used in both full replays. The fast mode (recompilers) does the rest. In short tests from a stored point the glitch also worked without the exact mode |

## What the patch changes
| Part | Normal ares v148 | With the patch |
|---|---|---|
| Sound length register (AI_LENGTH) | counts in steps of 4 bytes | steps of 8. Counts bytes not fetched yet, and the chip fetches a little ahead |
| Playback speed | clock divider 1521, rounded to whole Hz | 1522, not rounded (about 0.07 % slower) |
| Sound starting from silence | no early start | takes the first 16 bytes almost at once |
| Sound clock | runs from power-on, takes 4 bytes every sample | starts when the game sets the sound speed, takes 8 bytes every second sample |
| Undefined sound chip instructions | ignored | the ones Accu64 measured work |
| Sound chip stops (BREAK) right after a status write | uses the new interrupt setting | uses the old one, as measured on a console |

Two more changes were only needed to run the Accu64 test program: the serial port's busy flag is cleared, and **an access to unmapped addresses no longer freezes the machine**. A real console would freeze there. The rest of the patch feeds in the input, counts and logs.

Still not exact: cache timing, long sound chip copies and drawing time are as in normal ares.
