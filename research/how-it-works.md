# How it works

Times are controller reads (30 per second of game) and video frames (59.826 per second).

| Read | Video frame | What happens |
|---|---|---|
| 0 | 0 | power-on, empty save. Sound option set to Headset, file A opened, all with B |
| 2,715 | 5,834 | first short visit to Bob-omb Battlefield, to switch the camera to Fixed |
| 3,690 | 7,886 | into the pond north-west of the castle |
| 3,873 | 8,252 | Mario stands on the steep wall under the water and starts to gain speed |
| 149,363 | | end of the speed build-up |
| 150,772 | 302,049 | **the glitch: star count 0 to 120** |
| 177,217 | | back in the real map, into the castle lake |
| 178,504 | 357,588 | eighth coin |
| 180,199 | 360,978 | the star. Counter on screen: 0 to 120 |
| 180,540 | 361,701 | the game saves and clears its "save changed" mark |
| 180,552 | 361,731 | last input |

## 1. Speed without A
Mario can normally not walk on a slope this steep, he slides. In a thin layer just under the water surface the game lets him walk anyway. Each step there takes about 3.63 off his speed, and nothing limits how far below zero it can go. Soon each step would leave the map, so the game refuses it. Mario stays on the spot and the speed keeps growing. Building speed this way is known in the SM64 community as [hyperspeed walking](https://ukikipedia.net/wiki/Moat_Door_Skip).

## 2. Far away from the camera
At a speed of about half a million, one step carries him onto a repeated copy of the map, because positions wrap around in the collision check. The camera stays behind, so for a moment one of Mario's sounds is extremely far to the camera's left.

## 3. The sound glitch
1. The stereo position of that sound falls below 0. The game does not limit it.
2. In Headset mode the game turns it into a table index, which is now negative. It reads a number from outside the table, far too large.
3. That number is used as a length. The sound chip copies far more than fits into its 4,096 bytes of memory. The copy wraps around and overwrites the chip's own command list.
4. The chip loses its place and takes other data for commands. One of them copies 80 bytes over the save data in the console's memory.

The game counts 120 stars in those bytes. 101 are real stars, 19 are bits that no star uses. With Mono or Stereo sound the glitch does not happen.

## 4. Getting home
The speed has to go down again until one step fits back into the real map, above the lake. From there he goes to Bob-omb Battlefield with dives and rollouts.

## 5. Why a star and eight coins
The counter on screen only changes when Mario touches a star. And the game only writes the save if something in it changed. The glitch left the coin record of the level at 7, so 8 coins are a change. King Bob-omb's star was already marked as collected.

## Evidence
| Claim | Shown by |
|---|---|
| The whole run from power-on, in one piece, controller input only | [proof-replay.txt](proof-replay.txt) |
| The same a second time, with the coins and the game's "save changed" mark set and cleared | [proof-recording.txt](proof-recording.txt), the log of the video recording, which is also one piece from power-on |
| A is never pressed | all 180,552 reads checked. `play.py` refuses a file with A |

The two logs come from our own test scripts, which use the same changed ares source and settings as `emulator/`. The content of the save chip itself was only checked for an earlier version of the run, from a stored point.

**Not shown:** a console, normal ares, another emulator, or another start of the sound clock. In tests from a stored point, 20 extra clocks on every cache fill (ares uses 40 for data) made the game freeze at the glitch. 10 extra clocks did not.
