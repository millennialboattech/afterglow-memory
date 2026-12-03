# -*- coding: utf-8 -*-
"""LingYi: Trace -> read -> decision -> selected future, minimal stdlib sandpit.

The experiment is a deliberately simple behavioral mechanism demonstration, NOT
an AI memory, consciousness or independent-agent claim. All numerical outcomes
come from paired deterministic simulations; no real-world extrapolation.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

N_PRE = 32
N_FUTURE = 80
BOARD_WINDOW = 16
ARMS = ('both', 'internal_only', 'board_only', 'neither', 'stored_unread', 'swapped_initial_labels')


@dataclass(frozen=True)
class Trace:
    step: int
    door: int
    reward: int


def tape_for_seed(seed: int, steps=N_PRE + N_FUTURE):
    """Every arm faces the *same* hidden world and potential outcomes."""
    best = seed % 2
    rng = random.Random(seed * 65537 + 3109)
    probs = (0.70, 0.30) if best == 0 else (0.30, 0.70)
    tape = [tuple(int(rng.random() < probs[door]) for door in (0, 1))
            for _ in range(steps)]
    return best, tape


def observed_events(internal, board, read_internal: bool, read_board: bool):
    """Deduplicate by step; repeated appearances are not independent evidence."""
    visible = {}
    for event in internal if read_internal else ():
        visible[event.step] = event
    for event in board if read_board else ():
        if event.step in visible and visible[event.step] != event:
            raise AssertionError('conflicting records for step %d' % event.step)
        visible[event.step] = event
    return list(visible.values())


def decide(internal, board, read_internal, read_board, seed, step):
    # Explicit pure gate: data can exist and be decoded, yet have no effect when
    # the read channel is closed. Beta(1,1) posterior means, ties default left.
    data = observed_events(internal, board, read_internal, read_board)
    n = [0, 0]
    successes = [0, 0]
    for e in data:
        n[e.door] += 1
        successes[e.door] += e.reward
    means = [(1 + successes[d]) / (2 + n[d]) for d in (0, 1)]
    choice = int(means[1] > means[0])
    # Fixed exploration schedule; independent of reward/arm and RNG state.
    if (seed + step) % 17 == 0:
        choice = 1 - choice
    return choice, len(data), means


def one_arm(seed, arm, board_window=BOARD_WINDOW, n_future=N_FUTURE):
    best, tape = tape_for_seed(seed, N_PRE + n_future)
    # Shared forced history: 16 observations of each door, with no interventions.
    past = [Trace(t, t % 2, tape[t][t % 2]) for t in range(N_PRE)]
    internal = list(past)
    board = list(past[-board_window:])
    if arm == 'internal_only':
        board = []
    if arm == 'board_only':
        internal = []
    if arm == 'neither':
        internal, board = [], []
    if arm == 'stored_unread':
        board = []  # internally stored but policy never accesses it
    if arm == 'swapped_initial_labels':
        # Label intervention only at fork. The *future* outcomes are unchanged.
        internal = [Trace(e.step, 1 - e.door, e.reward) for e in internal]
        board = []
    read_internal = arm in ('both', 'internal_only', 'swapped_initial_labels')
    read_board = arm in ('both', 'board_only')
    store_internal = arm in ('both', 'internal_only', 'stored_unread', 'swapped_initial_labels')
    store_board = arm in ('both', 'board_only')

    choices, rewards, seen = [], [], []
    first_choice, first_visible = None, None
    for offset in range(n_future):
        step = N_PRE + offset
        action, num_visible, means = decide(
            internal, board, read_internal, read_board, seed, step)
        if first_choice is None:
            first_choice, first_visible = action, num_visible
        reward = tape[step][action]
        event = Trace(step, action, reward)
        if store_internal:
            internal.append(event)
        if store_board:
            board.append(event)
            board = board[-board_window:]
        choices.append(action)
        rewards.append(reward)
        seen.append(num_visible)
    return {
        'seed': seed, 'arm': arm, 'best_door': best,
        'first_choice': first_choice, 'first_correct': first_choice == best,
        'first_visible': first_visible, 'correct_choices': sum(a == best for a in choices),
        'reward_sum': sum(rewards),
        'last20_correct': sum(a == best for a in choices[-20:]),
        'actions': choices,
    }


def aggregate(rows):
    grouped = {a: [r for r in rows if r['arm'] == a] for a in ARMS}
    report = {}
    for arm, subset in grouped.items():
        n = len(subset)
        report[arm] = {
            'seeds': n,
            'first_correct': sum(r['first_correct'] for r in subset),
            'mean_correct_fraction': round(sum(r['correct_choices'] for r in subset) / (n * N_FUTURE), 6),
            'mean_last20_correct_fraction': round(sum(r['last20_correct'] for r in subset) / (n * 20), 6),
            'mean_reward': round(sum(r['reward_sum'] for r in subset) / n, 6),
            'first_choice_differs_neither': sum(
                r['first_choice'] != grouped['neither'][i]['first_choice']
                for i, r in enumerate(subset)),
        }
    return report


def run(seeds, board_window=BOARD_WINDOW, n_future=N_FUTURE):
    rows = [one_arm(seed, arm, board_window, n_future)
            for seed in seeds for arm in ARMS]
    by_key = {(r['seed'], r['arm']): r for r in rows}
    # Negative gate: same stored events but read disabled must be IDENTICAL
    # in chosen future to the no-memory/no-board arm.
    for seed in seeds:
        x = by_key[(seed, 'stored_unread')]
        y = by_key[(seed, 'neither')]
        assert x['actions'] == y['actions']
        assert by_key[(seed, 'both')]['actions'] == by_key[(seed, 'internal_only')]['actions']
        assert x['reward_sum'] == y['reward_sum']
        assert by_key[(seed, 'both')]['first_choice'] == by_key[(seed, 'internal_only')]['first_choice']
        assert by_key[(seed, 'internal_only')]['first_visible'] == N_PRE
        assert by_key[(seed, 'board_only')]['first_visible'] == board_window
        assert by_key[(seed, 'stored_unread')]['first_visible'] == 0
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--seeds', type=int, default=128)
    p.add_argument('--board-window', type=int, default=BOARD_WINDOW)
    p.add_argument('--future', type=int, default=N_FUTURE)
    p.add_argument('--out', default='lingyi_trace_choice_results.json')
    a = p.parse_args()
    if a.seeds < 2 or not (1 <= a.board_window <= N_PRE) or a.future < 20:
        p.error('seeds >= 2, board-window 1..32, future >= 20')
    if a.future != N_FUTURE:
        p.error('This preregistered report fixes future=80; do not silently change metric denominator')
    seeds = list(range(a.seeds))
    rows = run(seeds, a.board_window, a.future)
    summary = aggregate(rows)
    result = {
        'status': 'EXECUTED',
        'protocol': 'LingYi zero-round / two doors / paired potential outcomes',
        'seed_count': len(seeds), 'prelude_steps': N_PRE, 'future_steps': N_FUTURE,
        'board_window': a.board_window, 'world_probabilities': [0.7, 0.3],
        'summary': summary,
        'pairs': [
            {k: v for k, v in row.items() if k != 'actions'} for row in rows
        ],
        'limits': 'Toy two-arm Bernoulli world, observed history conditioned on actions, no model/LLM, no generalized cognition claim'
    }
    Path(a.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print('GATES_PASS all %d seeds: stored-unread == neither; internal-only fork == both fork' % len(seeds))
    print('RESULT', a.out)


if __name__ == '__main__':
    main()
