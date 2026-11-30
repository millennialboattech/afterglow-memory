# -*- coding: utf-8 -*-
"""LingYi | afterglow-memory | #38: shadow memory refresh probe.

Put this file next to lingyi_lost_ticket.py and run:
  python lingyi_ticket_shadow_lock_probe.py

Only Python standard library. Pure replay, no files written, no network.
We independently trace the original traveller and shadow, and cross-check
shadow_diff/shadow_tail with the untouched original one_world() for every seed.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

import lingyi_lost_ticket as L

N = 240


@dataclass
class Trace:
    shadow_diff: int
    shadow_tail: int
    forgotten_door_visits: int
    visited_twice: bool
    memory_identical_after_second_visit: bool
    exploration_turns: int


def trace(mode: str, seed: int, config: L.Config) -> Trace:
    wr = random.Random(1000003 * seed + 7181)
    rewards = []
    for t in range(config.steps):
        p = L.probabilities(mode, t, config)
        rewards.append((int(wr.random() < p[0]), int(wr.random() < p[1])))

    ar = random.Random(1000033 * seed + 9173)
    cues = [(ar.random() < config.epsilon, ar.randrange(2))
            for _ in range(config.steps)]

    original = L.Traveller(config.window)
    for t in range(config.warmup):
        d = t % 2
        original.see(L.Event(t, d, rewards[t][d]))

    fr = random.Random(1000211 * seed + 3701)
    forgotten = fr.choice(original.events)
    shadow = original.clone()
    shadow.forget(forgotten)

    diffs = 0
    tail_diffs = 0
    visits_to_forgotten_door = 0
    identical_after_second = True
    exploration_turns = 0
    for t in range(config.warmup, config.steps):
        explore, explore_door = cues[t]
        exploration_turns += int(explore)
        base_door = original.choose(explore, explore_door)
        shadow_door = shadow.choose(explore, explore_door)
        if explore:
            assert base_door == shadow_door, "Shared exploration must align actions"
        if base_door != shadow_door:
            diffs += 1
            if t >= config.steps - 40:
                tail_diffs += 1
        event = L.Event(t, base_door, rewards[t][base_door])
        original.see(event)
        shadow.see(event)
        if base_door == forgotten.door:
            visits_to_forgotten_door += 1
        if visits_to_forgotten_door >= config.window:
            identical_after_second &= (original.events == shadow.events)

    ref = L.one_world(mode, seed, config)
    assert diffs == ref["shadow_diff"], (mode, seed, diffs, ref["shadow_diff"])
    assert tail_diffs == ref["shadow_tail"], (mode, seed, tail_diffs, ref["shadow_tail"])
    assert identical_after_second, "Memory states should resynchronize after window visits"
    return Trace(diffs, tail_diffs, visits_to_forgotten_door,
                 visits_to_forgotten_door >= config.window,
                 identical_after_second, exploration_turns)


def report():
    print("LingYi #38 | The shadow that could not revisit the forgotten door")
    print("240 deterministic synthetic seeds; unmodified original one_world() as oracle")
    for mode in ("STABLE", "REVERSAL"):
        for epsilon in (0.0, 0.08):
            cfg = L.Config(epsilon=epsilon, window=2)
            rows = [trace(mode, s, cfg) for s in range(N)]
            all_diffs = sum(x.shadow_diff for x in rows)
            unrefreshed = [x for x in rows if x.forgotten_door_visits < 2]
            contrib = sum(x.shadow_diff for x in unrefreshed)
            never = sum(x.forgotten_door_visits == 0 for x in rows)
            tail_pos = sum(x.shadow_tail > 0 for x in rows)
            print("%s eps=%.2f win=2: shadow_total=%d avg=%.3f; "
                  "unrefreshed=%d/240 (never=%d), "
                  "their_diff=%d (%.1f%%), tail_positive=%d" % (
                      mode, epsilon, all_diffs, all_diffs / N,
                      len(unrefreshed), never, contrib,
                      100 * contrib / all_diffs if all_diffs else 0.0, tail_pos))
            assert all(x.memory_identical_after_second_visit for x in rows)
    print("\nWhat I did NOT test:")
    print("- Other memory sizes, action policies, random streams, or natural histories.")
    print("- An exact causal decomposition of reduced disagreement when epsilon rises.")
    print("- General claims about real memory or identity.")


if __name__ == "__main__":
    report()
