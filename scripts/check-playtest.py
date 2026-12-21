#!/usr/bin/env python3
"""Judge a headless playtest run: did the game actually play?

scripts/playtest.sh boots the disk in MAME, lets the autopilot in
scripts/playtest.lua fly the bee, and prints the game's own globals every half
second.  This reads that trace and insists the run got through the whole shape
of a game, so CI fails on "the bee never sipped anything" rather than only on
"the build broke".

The assertions stop at the shape of a game -- sipped, delivered, finished a
day, got stung, ran out of bees, started again.  Pinning an exact score would
turn any MAME or timing change into a red build for no good reason.

    scripts/check-playtest.py [build/playtest/log.txt]
"""

import re
import sys

LINE = re.compile(
    r"f=(?P<frame>\d+) state=(?P<state>\d+) lives=(?P<lives>\d+) "
    r"score=(?P<score>[0-9a-f]{6}) hi=(?P<hi>[0-9a-f]{6}) day=(?P<day>\d+) "
    r"load=(?P<load>\d+) deliv=(?P<deliv>\d+) .*?"
    r"\| sips=(?P<sips>\d+) deliveries=(?P<deliveries>\d+) "
    r"stings=(?P<stings>\d+) overs=(?P<overs>\d+)"
)
RATE = re.compile(r"game ticks per second: (?P<rate>[\d.]+)")

STATE_NAMES = {1: "playing", 2: "stung", 3: "new day", 4: "game over"}

# Motion is per tick, so the game slows down rather than skipping when the
# frame rate drops.  It runs at about 30 on a 6809 and 37 on a 6309; below
# this it would feel like a different game.
MIN_TICKS_PER_SECOND = 24


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "build/playtest/log.txt"
    try:
        text = open(path).read()
    except OSError as err:
        print(f"FAIL: cannot read the playtest trace: {err}")
        return 1

    samples = [{k: v for k, v in m.groupdict().items()} for m in LINE.finditer(text)]
    if not samples:
        print(f"FAIL: {path} has no game state in it -- the level never loaded.")
        print("\n".join(text.splitlines()[-15:]))
        return 1

    states = [int(s["state"]) for s in samples]
    last = samples[-1]
    best = max(int(s["score"], 16) for s in samples)
    high = max(int(s["hi"], 16) for s in samples)
    top_day = max(int(s["day"]) for s in samples)
    rates = [float(m.group("rate")) for m in RATE.finditer(text)]

    print(f"{len(samples)} samples, states seen: "
          + ", ".join(STATE_NAMES.get(s, str(s)) for s in sorted(set(states))))
    print(f"best score {best:06x}, high score {high:06x}, reached day {top_day}")
    print(f"sips {last['sips']}, deliveries {last['deliveries']}, "
          f"stings {last['stings']}, games over {last['overs']}")
    if rates:
        print(f"game ticks per second: {rates[-1]:.1f}")

    failures = []
    if int(last["sips"]) == 0:
        failures.append("the bee never sipped from a flower")
    if int(last["deliveries"]) == 0:
        failures.append("the bee never delivered nectar to the hive")
    if best == 0:
        failures.append("nothing was ever scored")
    if top_day < 2 or 3 not in states:
        failures.append("no day was ever finished")
    if 2 not in states:
        failures.append("the bee was never stung")
    if 4 not in states:
        failures.append("the game never ended (run it for longer?)")
    else:
        if high == 0:
            failures.append("a game ended but the high score stayed at zero")
        over = states.index(4)
        if 1 not in states[over:]:
            failures.append("the game never restarted after GAME OVER")
    if not rates:
        failures.append("the driver never reported the game's tick rate")
    elif rates[-1] < MIN_TICKS_PER_SECOND:
        failures.append(
            f"the game ran at {rates[-1]:.1f} ticks a second, below "
            f"{MIN_TICKS_PER_SECOND}")

    for f in failures:
        print(f"FAIL: {f}")
    if failures:
        return 1
    print("PASS: the bee sipped, delivered, finished a day, was stung, "
          "lost the game and started another.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
