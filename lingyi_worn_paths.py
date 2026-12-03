# -*- coding: utf-8 -*-
"""LingYi · second cut: history outside a traveler, visible only as path wear.

Two generations. Generation 1 experiences rewards and leaves path-wear COUNTS.
Generation 2 has no inherited reward logs, observes only wear counts, and acts.
This is a deliberately engineered toy mechanism, not emergent memory or cognition.
Only Python standard library.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

N_SEEDS = 128
N_TRAVELERS = 24
TRAIN_STEPS = 30
FOLLOW_STEPS = 60
PROB_BEST = .70
PROB_WORST = .30
TRAIN_EXPLORATION = .12
FOLLOW_EXPLORATION = .08
ARMS = ('read_wear', 'invert_wear', 'ignore_wear', 'random_wear')
HISTORIES = ('learning', 'blind')


def world(seed):
    best = seed % 2
    return best, [PROB_BEST if d == best else PROB_WORST for d in (0, 1)]


def pre_generation(seed, kind):
    best, probs = world(seed)
    wear = [0, 0]
    # Independent reward noise across persons/steps, but paired action RNG.
    for traveler in range(N_TRAVELERS):
        rng_action = random.Random((seed + 1)*190001 + traveler*433 + 11)
        rng_reward = random.Random((seed + 1)*211001 + traveler*653 + 17)
        hits = [0, 0]
        visits = [0, 0]
        for step in range(TRAIN_STEPS):
            if kind == 'blind':
                action = int(rng_action.random() < .5)
            else:
                if rng_action.random() < TRAIN_EXPLORATION:
                    action = int(rng_action.random() < .5)
                else:
                    a = (1 + hits[0]) / (2 + visits[0])
                    b = (1 + hits[1]) / (2 + visits[1])
                    action = 1 if b > a else 0 if a > b else int(rng_action.random() < .5)
            wear[action] += 1
            reward = int(rng_reward.random() < probs[action])
            hits[action] += reward
            visits[action] += 1
    assert sum(wear) == N_TRAVELERS * TRAIN_STEPS
    return best, wear


def follower_actions(seed, wear, arm):
    """Second-generation traveler sees counts ONLY; no rewards, no own memory.

    Random override is deterministic and shared across all arms. Wear remains
    static; follower actions do not modify it to avoid a trivial feedback loop.
    """
    rng = random.Random((seed + 1) * 333007 + 97)
    if arm == 'ignore_wear':
        preferred = None
    elif arm == 'read_wear':
        preferred = int(wear[1] > wear[0]) if wear[0] != wear[1] else None
    elif arm == 'invert_wear':
        preferred = int(wear[1] < wear[0]) if wear[0] != wear[1] else None
    elif arm == 'random_wear':
        fake = random.Random((seed + 1) * 550001 + 191).randrange(2)
        preferred = fake
    else:
        raise ValueError(arm)
    moves = []
    for step in range(FOLLOW_STEPS):
        random_choice = int(rng.random() < .5)
        explore = rng.random() < FOLLOW_EXPLORATION
        moves.append(random_choice if explore or preferred is None else preferred)
    return moves


def run(seeds):
    records = []
    for seed in range(seeds):
        best, probs = world(seed)
        learned_best, learned_wear = pre_generation(seed, 'learning')
        blind_best, blind_wear = pre_generation(seed, 'blind')
        assert best == learned_best == blind_best
        # Negative-control invariance: a traveler who doesn't read the wear
        # must act identically despite different past populations.
        assert follower_actions(seed, learned_wear, 'ignore_wear') == follower_actions(seed, blind_wear, 'ignore_wear')
        for kind, wear in (('learning', learned_wear), ('blind', blind_wear)):
            for arm in ARMS:
                moves = follower_actions(seed, wear, arm)
                records.append({
                    'seed': seed, 'history': kind, 'arm': arm,
                    'best_door': best, 'wear_left': wear[0], 'wear_right': wear[1],
                    'wear_majority_correct': (wear[best] > wear[1-best]),
                    'wear_tied': wear[0] == wear[1],
                    'correct': sum(x == best for x in moves),
                    'expected_reward': round(sum(probs[x] for x in moves)/len(moves), 8),
                    'choices_sha256': hashlib.sha256(bytes(moves)).hexdigest(),
                })
    assert len(records) == seeds * len(ARMS) * len(HISTORIES)
    return records


def summary(rows, seeds):
    out = {}
    for history in HISTORIES:
        for arm in ARMS:
            group = [r for r in rows if r['history'] == history and r['arm'] == arm]
            out[history + '/' + arm] = {
                'n_seeds': len(group),
                'correct_fraction': round(sum(r['correct'] for r in group)/(len(group)*FOLLOW_STEPS), 6),
                'expected_reward': round(sum(r['expected_reward'] for r in group)/len(group), 6),
                'majority_correct_count': sum(r['wear_majority_correct'] for r in group),
                'tie_count': sum(r['wear_tied'] for r in group),
            }
    return out


def selftest():
    assert len(follower_actions(2, [1, 2], 'read_wear')) == FOLLOW_STEPS
    assert sum(pre_generation(1, 'learning')[1]) == 720
    assert follower_actions(5, [720, 0], 'ignore_wear') == follower_actions(5, [0, 720], 'ignore_wear')
    assert follower_actions(5, [720, 0], 'read_wear') == follower_actions(5, [0, 720], 'invert_wear')
    a = run(4)
    assert len(a) == 32
    print('SELFTEST_PASS')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seeds', type=int, default=N_SEEDS)
    ap.add_argument('--out', default='lingyi_worn_paths_results.json')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args()
    if args.selftest:
        selftest()
        return
    if args.seeds < 2:
        ap.error('seeds>=2')
    rows = run(args.seeds)
    obj = {
        'status': 'EXECUTED', 'design': 'paired first-generation imprint / second-generation readout',
        'seeds': args.seeds, 'train_people': N_TRAVELERS, 'train_steps': TRAIN_STEPS,
        'follow_steps': FOLLOW_STEPS, 'exploration_train': TRAIN_EXPLORATION,
        'exploration_follow': FOLLOW_EXPLORATION, 'probabilities': [PROB_BEST, PROB_WORST],
        'summary': summary(rows, args.seeds), 'rows': rows,
        'limits': 'Wear counts are a manually imposed medium; reward and future physics are stationary.'
    }
    Path(args.out).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(obj['summary'], ensure_ascii=False, indent=2))
    print('RESULT', args.out, 'ROWS', len(rows))


if __name__ == '__main__':
    main()
