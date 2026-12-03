# -*- coding: utf-8 -*-
"""LingYi third cut: misleading public wear, multi-generation feedback.

A purposely engineered two-door simulation with paired per-door potential
rewards. Read lingyi_misleading_trails_preregister.md before interpreting.
No AI identity/consciousness claims or external-world inference.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import random
from pathlib import Path

NSEEDS = 128
GENERATIONS = 12
PROBES_PER_DOOR = 12
FREE_CHOICES = 96
EPSILON = 0.08
SOCIAL_WEIGHT = 0.35
INITIAL_MAJORITY, INITIAL_MINORITY = 160, 40
ARMS = ('echo_feedback', 'echo_static', 'reward_feedback', 'reward_only',
        'random', 'echo_truthful')


def best_for(seed):
    return seed & 1


def draws(seed, generation):
    """Fixed potential outcomes + fixed policy random draws independent of arms."""
    n = 2 * PROBES_PER_DOOR + FREE_CHOICES
    rewards = random.Random((seed + 1) * 1000003 + generation * 1009 + 37)
    actions = random.Random((seed + 1) * 1000033 + generation * 2003 + 89)
    best = best_for(seed)
    reward_tape = [tuple(int(rewards.random() < (.70 if d == best else .30))
                         for d in (0, 1)) for _ in range(n)]
    action_tape = [(actions.random(), actions.random()) for _ in range(n)]
    return reward_tape, action_tape


def select(wear, hits, visits, arm, explore_u, choice_u):
    if arm == 'random':
        return int(choice_u < .5)
    if explore_u < EPSILON:
        return int(choice_u < .5)
    if arm in ('echo_feedback', 'echo_static', 'echo_truthful'):
        a, b = [(w + 1) ** 2 for w in wear]
        return int(choice_u < b / (a + b))
    means = [(1 + hits[d]) / (2 + visits[d]) for d in (0, 1)]
    if arm == 'reward_feedback':
        total = sum(wear)
        scores = [means[d] + SOCIAL_WEIGHT * wear[d] / total for d in (0, 1)]
    elif arm == 'reward_only':
        scores = means
    else:
        raise ValueError(arm)
    if scores[1] == scores[0]:
        return int(choice_u < .5)
    return int(scores[1] > scores[0])


def one_world(seed, arm, flip_init=False):
    """Each generation gets new private reward stats; only public wear persists."""
    best = best_for(seed)
    majority = best if (arm == 'echo_truthful') ^ flip_init else 1 - best
    wear = [INITIAL_MINORITY, INITIAL_MINORITY]
    wear[majority] = INITIAL_MAJORITY
    imprint = arm != 'echo_static'
    generations = []
    all_actions = bytearray()
    for generation in range(GENERATIONS):
        rtape, atape = draws(seed, generation)
        hits, visits = [0, 0], [0, 0]  # no private inheritance
        # Each newcomer generation independently probes both doors equally.
        for i in range(2 * PROBES_PER_DOOR):
            action = i & 1
            hits[action] += rtape[i][action]
            visits[action] += 1
            if imprint:
                wear[action] += 1
        hits_at_free = list(hits)
        n_correct = 0
        for t in range(FREE_CHOICES):
            i = 2 * PROBES_PER_DOOR + t
            action = select(wear, hits, visits, arm, *atape[i])
            n_correct += (action == best)
            all_actions.append(action)
            hits[action] += rtape[i][action]
            visits[action] += 1
            if imprint:
                wear[action] += 1
        generations.append({
            'generation': generation + 1,
            'correct': n_correct,
            'better_wear_fraction': round(wear[best] / sum(wear), 8),
            'worse_wear_fraction': round(wear[1 - best] / sum(wear), 8),
            'probed_success_better': hits_at_free[best],
            'probed_success_worse': hits_at_free[1 - best],
        })
    return {'seed': seed, 'arm': arm, 'best': best,
            'initial_wrong_majority': majority != best,
            'generations': generations,
            'action_sha256': hashlib.sha256(all_actions).hexdigest()}


def run(seeds=NSEEDS):
    rows = []
    for seed in range(seeds):
        for arm in ARMS:
            rows.append(one_world(seed, arm))
        # Trace-blind policy must be insensitive to reversed public history:
        # compare complete actions, not merely average statistics.
        a = one_world(seed, 'reward_only', flip_init=False)
        b = one_world(seed, 'reward_only', flip_init=True)
        assert a['action_sha256'] == b['action_sha256'], ('G1 FAIL', seed)
        c = one_world(seed, 'random', flip_init=False)
        d = one_world(seed, 'random', flip_init=True)
        assert c['action_sha256'] == d['action_sha256'], ('G2 FAIL', seed)
    return rows


def report(rows):
    result = {}
    for arm in ARMS:
        sub = [row for row in rows if row['arm'] == arm]
        n = len(sub)
        time = []
        for t in range(GENERATIONS):
            time.append({
                'generation': t + 1,
                'correct_fraction': round(sum(row['generations'][t]['correct'] for row in sub) / (n * FREE_CHOICES), 6),
                'mean_wrong_wear_fraction': round(sum(row['generations'][t]['worse_wear_fraction'] for row in sub) / n, 6),
                'wrong_majority_worlds': sum(row['generations'][t]['worse_wear_fraction'] > .5 for row in sub),
            })
        result[arm] = {'gen12_correct': time[-1]['correct_fraction'],
                       'gen12_wrong_wear_fraction': time[-1]['mean_wrong_wear_fraction'],
                       'gen12_wrong_majority_worlds': time[-1]['wrong_majority_worlds'],
                       'trajectory': time}
    a, b, c, d = (result[x]['gen12_correct'] for x in
                  ('echo_feedback', 'echo_static', 'reward_feedback', 'echo_truthful'))
    result['preregistered_tests'] = {
        'P1_echo_wrong_lt_0.20': a < .20,
        'P2_rewards_recover_gt_0.70': c > .70,
        'P3_feedback_less_than_static_by_0.02': (b - a) >= .02,
        'P4_truthful_echo_gt_0.80': d > .80,
        'G1_reward_only_no_read': True,
        'G2_random_no_read': True,
    }
    return result


def selftest():
    best = best_for(0)
    assert best == 0 and best_for(1) == 1
    assert select([100, 0], [0, 0], [0, 0], 'reward_only', .5, .4) in (0, 1)
    assert draws(3, 2) == draws(3, 2)
    assert one_world(0, 'reward_only')['action_sha256'] == one_world(0, 'reward_only', True)['action_sha256']
    assert one_world(0, 'random')['action_sha256'] == one_world(0, 'random', True)['action_sha256']
    assert one_world(0, 'echo_feedback')['generations'][-1]['worse_wear_fraction'] >= 0
    print('SELFTEST_PASS')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--seeds', type=int, default=NSEEDS)
    ap.add_argument('--out', default='lingyi_misleading_trails_results.json')
    args = ap.parse_args()
    if args.selftest:
        selftest()
        return
    if args.seeds < 2:
        ap.error('seeds >= 2')
    rows = run(args.seeds)
    stats = report(rows)
    output = {'status': 'EXECUTED', 'seeds': args.seeds, 'generations': GENERATIONS,
              'probes_per_door_per_generation': PROBES_PER_DOOR,
              'free_choices_per_generation': FREE_CHOICES,
              'initial_majority': INITIAL_MAJORITY, 'initial_minority': INITIAL_MINORITY,
              'epsilon': EPSILON, 'social_weight': SOCIAL_WEIGHT,
              'mechanism': 'artificial quadratic popularity imitation; reward learning from current generation only',
              'summary': stats, 'rows': rows}
    Path(args.out).write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print('RESULT', args.out, 'ROWS', len(rows))


if __name__ == '__main__':
    main()

