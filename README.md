# Nectar Run — CoCo 3

An original arcade game for the Tandy Color Computer 3, built on the
[DynoSprite](https://github.com/richard42/dynosprite) engine.

You are a bee in a summer meadow. Flowers come into bloom, and a bloom
nobody visits wilts. Sip from the blooms — you can carry three sips — and
fly the nectar home to the hive under the oak. Wasps hunt you. They turn
slowly, so a sharp change of direction shakes them off, and they will not
follow you into the oak's shade around the hive. Deliver nine sips and the
day is done: the meadow starts over, and the wasps come back faster and
more numerous.

## Playing

```
LOADM"NECTAR":EXEC
```

| Control | |
|---|---|
| Arrow keys / joystick | fly (diagonals work on the keyboard too) |
| SPACE, Z or fire | start again after GAME OVER |
| BREAK | back to the title screen |

The title menu has monitor (RGB or composite), keyboard or joystick, sound
output, and music on or off.

| Scoring | |
|---|---|
| A sip | 10 |
| Home with 1 / 2 / 3 sips | 50 / 150 / 300 |
| Finishing a day | 10 × the new day number |

You start with three bees. An extra bee arrives on every odd day, up to
five. Day 1 has one wasp, day 2 two, and day 3 onward three. They get faster
every day until day 7, and blooms get shorter until day 8.

## Building

The toolchain (lwasm, CMOC, ToolShed, ffmpeg) is the `jamieleecho/coco-dev`
Docker image:

```sh
./coco-dev make all                 # build/NECT6809.DSK
./coco-dev make all CPU=6309        # build/NECT6309.DSK (make clean first!)
./coco-dev make all RELEASE=1       # no bounds checks, no SWI traps
make test                           # run it in MAME with a window
```

All of the art, sound and level data is generated, not drawn:

```sh
scripts/gen-assets.py --preview     # regenerate game/{tiles,sprites,levels,images,sounds}
scripts/playtest.sh 300 [6309]      # headless MAME run, autopilot, screenshots
```

## Credits

DynoSprite (C) 2013-2014 Richard Goedeken. The engine, build scripts and
MAME harness are taken from the sibling `pinball` project, which took them
from `space-bandits`. Game code, art, sound and music are original to this
project.

## CI and releases

- **Build** (`.github/workflows/build.yml`, every push to `main` and every
  pull request): checks that the committed assets match
  `scripts/gen-assets.py`, builds both disk images, and plays five minutes in
  headless MAME on each CPU. `scripts/check-playtest.py` then requires the
  autopilot to have sipped, delivered, finished a day, been stung, lost a
  game and started another. Disk images, screenshots and the state trace are
  attached to the run.
- **Bump and Tag Version** (run by hand from the Actions tab): bumps the
  minor version in `package.json`, tags it, and starts *Make a New Release*.
- **Make a New Release**: builds both disks from the tag and puts them on a
  draft GitHub release with their assembler listings. A crash in the field
  is a PC in an SWI dump, and only the listing from that exact build can name
  the line.
