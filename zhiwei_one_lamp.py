"""One lamp for every eight doors. Python 3.9+, no dependencies."""
import argparse
from collections import defaultdict
from random import Random
from statistics import median


BLOCKS = 24
SEEDS = 256
POLICIES = ("day_only", "oldest", "follow_up")
WORLDS = ("stable", "day_changes", "night_changes")


def make_deck(seed):
    rng = Random(seed)
    deck = []
    for _ in range(BLOCKS):
        shifts = [0, 1] * 4
        rng.shuffle(shifts)
        # Original expert points correctly 75% of the time in expectation.
        deck.append([(shift, rng.randrange(2), rng.random() < 0.75) for shift in shifts])
    return deck


def choose_shift(policy, last, doubt):
    if policy == "day_only":
        return 0
    # Fixed day tie-break; test a day change as well as its night mirror.
    if policy == "follow_up" and doubt[0] != doubt[1]:
        return int(doubt[1] > doubt[0])
    return int(last[1] < last[0])


def play(deck, world, policy, threshold):
    trusted = [0, 1]  # same informed start as the previous game
    last, doubt = [-1, -1], [0, 0]
    changed_shift = {"stable": None, "day_changes": 0, "night_changes": 1}[world]
    first_correction = 0
    false_switches = hits = 0
    audits = [0, 0]
    for block_no, block in enumerate(deck, 1):
        target = choose_shift(policy, last, doubt)
        lit = False
        for shift, door_a, original_right in block:
            reports = (door_a, 1 - door_a)
            choice = reports[trusted[shift]]
            # The referee's truth is revealed to the traveler only inside the audit.
            expert = 1 - shift if shift == changed_shift else shift
            right = reports[expert if original_right else 1 - expert]
            hits += choice == right
            if lit or shift != target:
                continue
            lit = True
            audits[shift] += 1
            last[shift] = block_no
            doubt[shift] = 0 if choice == right else doubt[shift] + 1
            if doubt[shift] == threshold:
                trusted[shift] = 1 - trusted[shift]
                doubt[shift] = 0
                if trusted[shift] != expert:
                    false_switches += 1
                elif shift == changed_shift and not first_correction:
                    first_correction = block_no
        assert lit
    assert sum(audits) == BLOCKS
    return first_correction, false_switches, hits, audits[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", action="store_true", help="print one CSV row per trajectory")
    raw = parser.parse_args().raw
    results = defaultdict(list)
    if raw:
        print("seed,world,policy,threshold,first_correction_block_0_if_none,false_switches,hits,night_audits")
    for seed in range(SEEDS):
        deck = make_deck(seed)
        for world in WORLDS:
            for policy in POLICIES:
                for threshold in (1, 3):
                    outcome = play(deck, world, policy, threshold)
                    results[world, policy, threshold].append(outcome)
                    if raw:
                        print(seed, world, policy, threshold, *outcome, sep=",")
    if raw:
        return
    print(f"{SEEDS} paired seeds, {BLOCKS} blocks x 8 rounds, exactly 1 light per block")
    print("world policy threshold | first_corrected/256 median_block_among_corrected | games_wrong_switch/256 | all_door_accuracy")
    for (world, policy, threshold), rows in results.items():
        detected = [first for first, _, _, _ in rows if first]
        delay = median(detected) if detected else "-"
        corrected = f"{len(detected)}/{SEEDS} {delay}" if world != "stable" else "n/a -"
        wrong = sum(false > 0 for _, false, _, _ in rows)
        hits = sum(score for _, _, score, _ in rows)
        print(f"{world:14} {policy:10} {threshold} | {corrected:12} | {wrong}/{SEEDS} | {hits/(SEEDS*BLOCKS*8):.2%}")


if __name__ == "__main__":
    main()
