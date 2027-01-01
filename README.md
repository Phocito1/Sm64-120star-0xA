# 120 star 0xA memory corruption

A controller input file for **Super Mario 64 (US)** that starts at power-on with an empty save and takes the star counter from **0 to 120 without ever pressing A**. Mario then goes back to the castle, touches one star so the counter on screen shows 120, and the game saves it.

**Time:** 1:40:46 from power-on to the last input (video frame 361,731 at 59.826 frames per second). About 80 minutes of that is building up speed.

## What you should know first
- **It is tool-assisted.** Scripts searched for the inputs.
- **It runs in a modified emulator,** ares v148 with sound timing changed to match console measurements. It has **not** been shown on a console, in normal ares or in any other emulator.
- **It was only shown with settings the input file can't store:** where the sound clock starts (366), and an exact emulation mode around the glitch. Other starting points of the sound clock have not been shown to work.
- **Small timing changes can make the game freeze at the glitch.** So "the game keeps running" is a result for this emulator, not for real hardware.
- **The 120 is the game's own count.** The glitch copies junk over the save data. 101 of the counted bits are real stars, 19 are bits with no star behind them, and 19 real stars are missing.
- **It is memory corruption, not code execution.** No code supplied by the player runs.

## Files
| Folder | What is in it |
|---|---|
| [replay/](replay) | the input file as `.m64` and `.json`, the texts of the video, and [how to replay it](replay/HOW_TO_REPLAY.txt) |
| [emulator/](emulator) | the change to ares as a patch, the build script, the player and the video recorder |
| [route/](route) | the scripts that searched for the movement after the glitch |
| [research/](research/how-it-works.md) | how it works, and the logs of the full replays from power-on |

## Replay it
You need Windows, a graphics driver with Vulkan, Python 3.9 or newer, [MSYS2](https://www.msys2.org/) and your own US copy of the game as a `.z64` file (SHA-1 `9bef1128717f958171a4afac3ed78ee2bb4e86ce`). The game is not included.

In an MSYS2 **UCRT64** shell:
```
pacman -S git patch mingw-w64-ucrt-x86_64-{clang,cmake,ninja}
bash emulator/build.sh
```
Then, in a normal terminal:
```
python emulator/play.py <your ROM.z64>
```
It should take about half an hour and end with a line that starts with `RESULT PASS`. Add `--video out.mp4` to record it. We have only run this player for a short test. The two full replays in [research/](research/how-it-works.md) were made with our own test scripts, which use the same changed ares source and the same settings.

## Licence
Our code, texts and input file: [MIT](LICENSE). The patch changes ares and has the licence of ares: [LICENSE-ares.txt](LICENSE-ares.txt). Thanks and sources: [CREDITS.md](CREDITS.md).

Super Mario 64 belongs to Nintendo. This project is not connected to Nintendo, and it contains no game files.
