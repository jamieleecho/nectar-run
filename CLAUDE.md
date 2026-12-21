# Nectar Run — Development Guide

An original single-screen arcade game for the CoCo 3 on DynoSprite. The
engine, the build scripts and the `coco-dev` wrapper came across from
`../pinball` (which got them from `../space-bandits`); that project's
CLAUDE.md is the long-form record of engine gotchas, and nearly all of it
applies here.

## Layout

- `scripts/gen-assets.py` — **the single source of truth for everything
  visual and audible**: palette, meadow, sprite sheets and descriptors, the
  level JSON and its object list, splash screens, sound effects, and
  `game/objects/meadow_data.h` (hive mouth, the wasps' no-go zone, the field
  bounds, wasp nests). Never hand-edit generated files under `game/`; change
  the script and rerun it.
- `game/objects/` — one object type per C file, numbered the same as its
  sprite group:
  - `01-bee` — the player, **and the game's state machine**: new game,
    sipping, delivering, the new-day bonus, stings, game over, restart, BREAK.
  - `02-wasp` — three instances; how many are out depends on the day.
  - `03-flower` — bud → bloom → wilt cycle. Its state struct lives in
    `object_info.h` because the bee reads and writes it.
  - `04-hud` — opaque, no-erase read-out cells drawn twice (once per
    buffer) and then left alone until they change. That depends on the
    camera never moving.
  - `05-banner` — GAME OVER / NEW DAY! / PRESS FIRE.
- `game/levels/01-meadow.c` — fixed camera, plus the two-voice tune via
  `game/shared/sequencer.h`.
- `scripts/playtest.lua` — MAME autopilot (nearest bloom → hive, dodge wasps)
  that traces `GameGlobals` and snapshots on every state change.

## Things to keep in step

- **`GameGlobals` offsets** are hand-copied into `playtest.lua`. Reorder the
  struct and the trace lies without complaint.
- **`DynospriteObject_DataSize`** in each `.h` must be at least the size of the
  state struct; an overrun corrupts the next object.
- **Sprite indices** in `object_info.h` follow the order the generator writes
  them into each JSON.
- **Byte-aligned sprites** (flowers, HUD, banners) must sit on even x. The
  generator places all of them.
- **Menu rows**: `engine/menu.asm` has `MenuShowControl` and `MenuShowMusic`
  both on (four rows), and `MENU_ROWS` in gen-assets.py draws the black box
  for four rows. Change one, change the other.
- Groups in the object list are in draw order: HUD, flowers, bee, wasps,
  banners.

## Hardware budget

The game runs at about 30 game ticks a second (measured by the playtest:
28–32). All motion is per tick in sixteenths of a pixel, so a slower frame
rate slows the game down rather than making it skip. The meadow is 140
unique tiles.

## Building and testing

```sh
python3 scripts/gen-assets.py --preview
./coco-dev make all [RELEASE=1] [CPU=6309]
scripts/playtest.sh 300 [6309]
```

`playtest.sh` sets `SDL_VIDEODRIVER=dummy`. Without it MAME cannot start
from a sandboxed shell, even with `-video none`.

Never build two CPU targets in one tree without `make clean` between them:
the intermediate sprite files are not named per CPU. `make clean` deletes the
disk image too, so copy it aside first.

## CI

Three workflows, modelled on the sibling projects (minus their Mac jobs):
`build.yml` (asset check, both CPU builds, a headless playtest per CPU),
`make-release.yml` (both disks plus `NECT*-listings.tgz` onto a draft
release) and `bump-version.yml` (bumps `package.json`, tags, starts the
release).

- The container tag is pinned in `coco-dev` and in every workflow; keep them
  in step.
- `check-assets.py` compares PNGs by pixels, not bytes: the image's Pillow
  re-encodes the same picture differently from a Mac's. Running the
  generator in the container therefore dirties every PNG with no real change;
  `git checkout -- game/` puts them back.
- CI fetches only `coco3.zip` and copies it to `coco3h.zip`: the 6309
  machine runs the same two ROM images but MAME looks for them under its own
  name.
- The playtest asserts the shape of a game, not a score, and the tick rate is
  timed from the first game tick, so level loading does not count against it.
  Typical: ~32 ticks/s on 6809, ~39 on 6309, day 5-6 in five minutes.
