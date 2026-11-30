"""Exact first-disagreement probabilities on unselected shared futures (stdlib)."""
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from itertools import product

import zhiwei_same_tomorrow as game


HORIZON = 8


def pairs():
    for pattern in game.WINDOWS:
        if sum(pattern) != 2:
            continue
        history = list(pattern) * (game.N // game.K)
        left, _ = game.replay(history, ())
        for index in range(game.N - game.K):
            edited = history.copy()
            edited[index] ^= 1
            right, _ = game.replay(edited, ())
            if left != right and game.answers(left) == game.answers(right):
                yield (pattern, left, right), index


@lru_cache(None)
def histogram(pattern, left, right):
    # Counts by FIRST disagreement depth and total noise flips in the 8-bit string.
    counts = Counter()
    for future in product((0, 1), repeat=HORIZON):
        window, a, b = pattern, left, right
        first = None
        for depth, bit in enumerate(future, 1):
            a = game.learn(a, window, bit)
            b = game.learn(b, window, bit)
            window = window[1:] + (bit,)
            if game.mion.predict(a, window, game.K) != game.mion.predict(b, window, game.K):
                first = depth
                break
        flips = sum(bit != pattern[t % game.K] for t, bit in enumerate(future))
        counts[first, flips] += 1
    assert sum(counts.values()) == 2 ** HORIZON
    return counts


def probability(counts, noise, cutoff):
    return sum((n * noise ** flips * (1 - noise) ** (HORIZON - flips)
                for (depth, flips), n in counts.items()
                if depth is not None and depth <= cutoff), Fraction())


def main():
    cases = Counter()
    representative = {}
    for key, index in pairs():
        cases[key] += 1
        representative.setdefault(key, index)
    total = sum(cases.values())
    print(f'horizon={HORIZON} histories={total} distinct_start_triples={len(cases)}')
    print('pattern | example flip index | multiplicity | first disagreement depths 1..8, never (fair bits)')
    for key, repeat in cases.items():
        counts = histogram(*key)
        print(game.bits(key[0]), representative[key], repeat, [sum(n for (d, _), n in counts.items() if d == depth)
                                          for depth in (*range(1, HORIZON + 1), None)])
        # Check the complete histogram against full retraining on one history pair per triple.
        pattern = key[0]
        history = list(pattern) * (game.N // game.K)
        edited = history.copy()
        edited[representative[key]] ^= 1
        replay_counts = Counter()
        @lru_cache(None)
        def disagrees(prefix):
            return game.replay(history, prefix)[1] != game.replay(edited, prefix)[1]
        for future in product((0, 1), repeat=HORIZON):
            first = next((i for i in range(1, HORIZON + 1) if disagrees(future[:i])), None)
            flips = sum(bit != pattern[t % game.K] for t, bit in enumerate(future))
            replay_counts[first, flips] += 1
        assert replay_counts == counts
    print('Full-history replay matched each histogram.')
    print('noise per bit | by 2, 3, 5, 8 (uniform weight per history pair) | by 8 range across triples')
    for noise in map(Fraction, ('0', '1/100', '1/10', '1/2')):
        values = [sum(probability(histogram(*key), noise, d) * mult for key, mult in cases.items())
                  / total for d in (2, 3, 5, 8)]
        by_case = [probability(histogram(*key), noise, HORIZON) for key in cases]
        print(noise, [f'{float(v):.8%}' for v in values], min(by_case), max(by_case),
              'exact_p8=', values[-1])


if __name__ == '__main__':
    main()
