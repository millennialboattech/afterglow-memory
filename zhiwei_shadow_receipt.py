"""A shadow recalls its wish, its footsteps and the lamp it witnessed.

Run with Python 3.9+; add --raw for the generated trial ledger.
"""
import csv
import random
import sys
from collections import Counter, defaultdict
from typing import NamedTuple


class Event(NamedTuple):
    seed: int
    turn: int
    wish: int
    guided: bool
    walked: int
    seen: int
    other: int  # scorer only, never supplied to the traveler or recall reader


def walk(seed):
    rng = random.Random(seed)
    history = []
    for turn in range(1, 97):
        recent = history[-5:]
        def estimate(door):
            lights = [light for visited, light in recent if visited == door]
            return sum(lights) / len(lights) if lights else 0
        wish = int(estimate(1) > estimate(0))
        if rng.random() < 0.08:
            wish = rng.randrange(2)
        guided = turn % 4 == 0
        guide_choice = rng.randrange(2)
        walked = guide_choice if guided else wish
        lamps = (int(rng.random() < 0.6), int(rng.random() < 0.4))
        history.append((walked, lamps[walked]))
        yield Event(seed, turn, wish, guided, walked, lamps[walked], lamps[1-walked])


def compact(e):
    return (e.walked, e.seen)


def recall(receipt, differed):
    walked, seen = receipt
    wish = 1 - walked if differed else walked
    return wish, walked, seen, None if differed else seen


def main():
    episodes = [list(walk(seed)) for seed in range(240)]
    if "--raw" in sys.argv:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(Event._fields)
        for episode in episodes:
            writer.writerows(episode)
        return

    groups = defaultdict(Counter)
    examples = {}
    total = missed = coincidence = kept = 0
    for episode in episodes:
        # Keep an exception list alongside the ordered mini-receipts. No
        # knowledge of the unvisited lamp is used to build either record.
        exceptions = {e.turn for e in episode if e.wish != e.walked}
        kept += len(exceptions)
        for e in episode:
            short = compact(e)
            groups[short][e.wish] += 1
            examples.setdefault((e.guided, *short, e.wish), (e.seed, e.turn))
            recovered = recall(short, e.turn in exceptions)
            assert recovered[:3] == (e.wish, e.walked, e.seen)
            assert recovered[3] == (e.seen if e.wish == e.walked else None)
            total += 1
            if e.wish != e.walked:
                missed += 1
                coincidence += e.other == e.seen
    assert missed == kept
    print("seeds=240, turns=96, every fourth turn is guided")
    print("turns:", total, "guided:", total // 4)
    print("wish=walked:", total-missed, "wish!=walked:", missed)
    print("guided disagreement fraction:", f"{missed/(total//4):.2%}")
    print("copy visited lamp to unvisited wished door: unsupported answers", missed,
          "of which coincidentally true", coincidence)
    print("best possible correct wish count on this ledger, per-ticket reader")
    for short, counts in sorted(groups.items()):
        print(" walked,seen", short, "wish L/R", counts[0], counts[1])
    print("four-key majority ceiling:", sum(max(c.values()) for c in groups.values()), "/", total)
    print("exception indices stored:", kept, "exact recoveries:", total)
    for wish in (0, 1):
        print("guided, walked R, light ON, wish", "LR"[wish],
              ": seed/turn", examples[(True, 1, 1, wish)])


if __name__ == "__main__":
    main()
