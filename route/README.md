# The route search

These scripts found the movement after the glitch. Each one tries many short pieces of input in the real game, keeps the best and goes on from there. They need Python 3.9 or newer, the built emulator, your ROM as `route/work/baserom.us.z64` (or its path in `SM64_ROM`), and the level triangles from your own copy of the decompilation. Save states are used only for trying things out.

**Movement without A:** at speed 29 or more, B starts a dive. Pressing B again in the first frame of the slide makes Mario roll out and land running. Repeated, that averages about 48 units per frame. Running gives 32.

```
cd route
python export_tris.py <decomp folder>
python start.py                       plays the first 99 minutes of the run and stores the landing in the lake
```

| Leg | Command |
|---|---|
| Lake to castle door | `race.py lake.pkl R.1.pkl castle_grounds.1.tri 0,803,-3050 60 -81 3 5 80 end:1320,1321 slk:7` |
| Door | `wait.py R.1.pkl R.2.pkl 6` |
| Lobby | `race.py R.2.pkl R.3.pkl castle_inside.1.tri -3300,205,-800 60 none 3 5 38 end:1320,1321 slk:8` |
| Door | `wait.py R.3.pkl R.4.pkl 6` |
| Painting | `race.py R.4.pkl R.5.pkl castle_inside.1.tri -5500,307,-440 60 none 2 6 42 end:1300 slk:6` |
| Level start | `wait.py R.5.pkl R.6.pkl 9` |
| First hidden warp | `race.py R.6.pkl R.7.pkl bob.1.tri 1980,768,6618 60 none 3 6 72 end:1336 stop slk:6` |
| Warp | `wait.py R.7.pkl R.8.pkl 9` |
| Run-up to the coins | `race.py R.8.pkl R.8b.pkl bob.1.tri -6190,1024,-4650 110 none 3 7 25 slk:5` |
| Eight coins | `coinrace.py R.8b.pkl R.9.pkl bob.1.tri 583,2683,-5387 6 7 55 -6190,1024,-4700` |
| Second hidden warp | `race.py R.9.pkl R.10.pkl bob.1.tri 583,2683,-5387 60 none 3 7 290 end:1336 stop slk:7` |
| Warp | `wait.py R.10.pkl R.11.pkl 9` |
| Summit | `race.py R.11.pkl R.12.pkl bob.1.tri 2700,4293,-4650 230 none 2 7 88 via:1460,3790,-5850,70 slk:6` |
| King Bob-omb | `fight.py R.12.pkl R.13.pkl 8 150 3 7` |
| Star | `starend.py R.13.pkl.all R.14.pkl 8 95` |
| Save menu, write the file | `fin.py R.14.pkl ../my_run.json` |
| Play it from power-on | `../emulator/play.py <your ROM.z64> ../my_run.json` |

The searches stop after a time limit, so another computer can find a slightly different route. Our search used a build that loads states faster, so allow more time than the limits above. `noa_check.py` refuses any file with an A press.

The scripts that built up the speed and aimed the glitch are not included. [how-it-works.md](../research/how-it-works.md) explains that part.
