"""Can identical answers today separate after a shared tomorrow? Run with Python 3."""
import itertools
import platform
from collections import Counter, deque
from functools import lru_cache

import mion_mem_text_vs_state_v27 as mion


K = 5
N = 180
LIMIT = 8
WINDOWS = tuple(itertools.product((0, 1), repeat=K))


@lru_cache(None)
def answers(weights):
    return tuple(mion.predict(weights, window, K) for window in WINDOWS)


def learn(weights, window, bit):
    error = bit - mion.predict(weights, window, K)
    return tuple(w + mion.LR * error * x for w, x in zip(weights, window))


@lru_cache(None)
def first_split(left, right, tail):
    """Fewest shared new bits before the next prediction differs on the actual tail."""
    queue = deque([(left, right, tail, ())])
    seen = set()
    while queue:
        a, b, window, prefix = queue.popleft()
        state = (a, b, window)
        if state in seen:
            continue
        seen.add(state)
        if mion.predict(a, window, K) != mion.predict(b, window, K):
            return prefix
        if len(prefix) < LIMIT:
            for bit in (0, 1):
                queue.append((learn(a, window, bit), learn(b, window, bit),
                              window[1:] + (bit,), prefix + (bit,)))
    return None


def replay(history, future):
    extended = list(history) + list(future)
    weights = tuple(mion.train(extended, K))
    return weights, mion.predict(weights, extended, K)


def bits(sequence):
    return "".join(map(str, sequence))


def main():
    total = Counter()
    depths = Counter()
    example = None
    print("Python", platform.python_version(), platform.platform(),
          "| stdlib | seed: none (exhaustive clean patterns) | checkpoint: none")
    print("k=5 n=180 early_indices=0..174 periodic_probe=40 max_shared_steps=8")
    print("pattern   same_weights   periodic_diff   other_window_only   all_answers_same_weights_differ")
    for pattern in WINDOWS:
        if sum(pattern) != 2:
            continue
        sequence = list(pattern) * 44
        history, probe = sequence[:N], sequence[N:]
        tail = tuple(history[-K:])
        w, _ = replay(history, ())
        base = mion.probe_pred(w, history, K, probe)
        row = Counter()
        for i in range(N - K):
            edited = history.copy()
            edited[i] ^= 1
            v, _ = replay(edited, ())
            if w == v:
                row["same_weights"] += 1
            elif mion.probe_pred(v, edited, K, probe) != base:
                row["periodic_diff"] += 1
            elif answers(w) != answers(v):
                row["other_window_only"] += 1
            else:
                row["latent"] += 1
                prefix = first_split(w, v, tail)
                if prefix is None:
                    depths["unseen"] += 1
                    continue
                depths[len(prefix)] += 1
                left, a = replay(history, prefix)
                right, b = replay(edited, prefix)
                assert a != b
                if example is None:
                    example = (bits(pattern), i, w, v, bits(tail), bits(prefix), left, right, a, b)
        labels = ("same_weights", "periodic_diff", "other_window_only", "latent")
        print(bits(pattern), *(row[label] for label in labels), sep="   ")
        assert sum(row.values()) == N - K
        total.update(row)
    print("totals", dict(total))
    print("shortest shared continuation length (latent cases only):", dict(depths))
    print("first witness (pattern, flip index, initial weights A/B, tail, common future,"
          " final weights A/B, next answers A/B):")
    print(example)


if __name__ == "__main__":
    main()
