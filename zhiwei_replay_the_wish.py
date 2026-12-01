"""Can a known choice rule recover yesterday's intention from public history?"""
from collections import Counter, defaultdict
from random import Random


def preferred(history, rule):
    if rule == "last5":
        scores = []
        for door in (0, 1):
            obs = [lit for d, lit in history[-5:] if d == door]
            scores.append(sum(obs) / len(obs) if obs else 0)
    else:
        # Smoothed success rate. Each of the five newest observations has
        # twice the weight of each of the preceding fifteen. One new vote of
        # curiosity is added to the score of a door absent from the last five.
        recent = history[-5:]
        scores = []
        for door in (0, 1):
            old = [lit for d, lit in history[-20:-5] if d == door]
            new = [lit for d, lit in recent if d == door]
            scores.append((1 + sum(old) + 2 * sum(new) + int(not new)) /
                          (2 + len(old) + 2 * len(new)))
    return int(scores[1] > scores[0])


def run(rule, epsilon):
    hits = Counter()
    collisions = defaultdict(Counter)
    for seed in range(240):
        world, private = Random(2 * seed), Random(2 * seed + 1)
        history = []
        for t in range(1, 97):
            guide = world.randrange(2)
            lamps = (world.random() < 0.6, world.random() < 0.4)
            explore, tossed_door = private.random(), private.randrange(2)
            default = preferred(history, rule)
            wish = tossed_door if explore < epsilon else default
            guided = t % 4 == 0
            walked = guide if guided else wish
            if guided:
                hits["guided"] += 1
                hits["full"] += default == wish
                hits["cut"] += preferred(history[-5:], rule) == wish
                # Allow even the later reader to know the turn and the current receipt.
                key = (t, tuple(history[-5:]), walked, lamps[walked])
                collisions[key][wish] += 1
            history.append((walked, lamps[walked]))
    unavoidable = sum(min(c[0], c[1]) for c in collisions.values())
    if not epsilon:
        assert hits["guided"] == hits["full"]
    return hits["guided"], hits["full"], hits["cut"], unavoidable


if __name__ == "__main__":
    print("rule epsilon guided full_history_hits last5_replay_hits conflicting_min_errors_on_this_ledger")
    for rule in ("last5", "mixed20"):
        for epsilon in (0, 0.08):
            print(rule, epsilon, *run(rule, epsilon))
