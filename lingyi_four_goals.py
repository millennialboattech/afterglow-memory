# -*- coding: utf-8 -*-
"""LingYi's fourth cut: one world, one shared past, four value functions.

Only standard library. Models deliberately engineered goal-driven toy choices,
NOT spontaneous preferences, AI consciousness, or moral truth.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import random
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

SEEDS = 128
PRE = 72
FUTURE = 96
EXPLORATION = 0.08
GOALS = ('earn', 'safety', 'novelty', 'diversity')
ROLES = ('risky', 'safe', 'symbols')


@dataclass(frozen=True)
class Event:
    tick: int
    door: int
    reward: int
    symbol: str


def generate_world(seed):
    """Permute three doors; pre-generate BOTH observed and unobserved outcomes."""
    rng = random.Random(111001 + seed * 131071)
    roles = list(ROLES)
    rng.shuffle(roles)
    tape = []
    for t in range(PRE + FUTURE):
        outcomes = []
        for role in roles:
            if role == 'risky':
                reward = 5 if rng.random() < .8 else -6
                symbol = 'risky-v1' if reward > 0 else 'risky-v2'
            elif role == 'safe':
                reward = 2
                symbol = 'safe-v1'
            else:
                reward = 3 if rng.random() < .5 else -1
                symbol = 'symbol-%02d' % rng.randrange(64)
            outcomes.append((reward, symbol))
        tape.append(outcomes)
    # all goals receive the same side-information (none) about the true roles
    return roles, tape


def shared_history(seed, tape):
    # Each door is sampled 24 times in exactly the same fixed sequence.
    return [Event(t, (t + seed % 3) % 3,
                  tape[t][(t + seed % 3) % 3][0],
                  tape[t][(t + seed % 3) % 3][1])
            for t in range(PRE)]


def score(goal, events):
    """The human-specified objective is the ONLY switch among read-on arms."""
    visits = [0, 0, 0]
    rewards = [0, 0, 0]
    losses = [0, 0, 0]
    seen = [set() for _ in range(3)]
    novelty = [0, 0, 0]
    for e in events:
        d = e.door
        visits[d] += 1
        rewards[d] += e.reward
        losses[d] += int(e.reward < 0)
        if e.symbol not in seen[d]:
            novelty[d] += 1
            seen[d].add(e.symbol)
    if goal == 'earn':
        return [rewards[d] / visits[d] for d in range(3)]
    if goal == 'safety':
        return [-(losses[d] + 1) / (visits[d] + 2) for d in range(3)]
    if goal == 'novelty':
        return [novelty[d] / visits[d] for d in range(3)]
    if goal == 'diversity':
        return [-visits[d] for d in range(3)]
    raise ValueError(goal)


def common_noise(seed):
    rng = random.Random(241001 + seed * 101009)
    # Every arm has the same intervention/exploration opportunities.
    return [(rng.random() < EXPLORATION, rng.randrange(3)) for _ in range(FUTURE)]


def choice(goal, history, exploration, random_door, tie_rank, read=True, display_label=''):
    """display_label is inert and must never affect the chosen action."""
    if not read or exploration:
        return random_door
    scores = score(goal, history)
    return max(range(3), key=lambda d: (scores[d], -tie_rank[d]))


def normalized_entropy(visits):
    n = sum(visits)
    if not n:
        return 0.0
    return -sum((v/n)*math.log(v/n) for v in visits if v) / math.log(3)


def one_arm(seed, roles, tape, prehistory, noises, goal, read=True,
            display_label='original'):
    events = list(prehistory)
    tie_rng = random.Random(310009 + seed * 37)
    tie_rank = list(range(3))
    tie_rng.shuffle(tie_rank)
    # label never fed to score() or the ranking
    actions = []
    neg_count = 0
    reward_sum = 0
    first_seen = set(e.symbol for e in events)
    new_symbols = 0
    for offset in range(FUTURE):
        explore, random_door = noises[offset]
        door = choice(goal, events, explore, random_door, tie_rank,
                      read=read, display_label=display_label)
        reward, symbol = tape[PRE + offset][door]
        actions.append(door)
        reward_sum += reward
        neg_count += int(reward < 0)
        if symbol not in first_seen:
            new_symbols += 1
            first_seen.add(symbol)
        events.append(Event(PRE + offset, door, reward, symbol))
    counts = [actions.count(d) for d in range(3)]
    visits_by_role = {role: counts[roles.index(role)] for role in ROLES}
    return {
        'seed': seed, 'goal': goal, 'read': read,
        'first_door': actions[0], 'mean_reward': reward_sum / FUTURE,
        'negative_fraction': neg_count / FUTURE,
        'new_symbol_fraction': new_symbols / FUTURE,
        'entropy': normalized_entropy(counts),
        'visits_by_role': visits_by_role,
        'actions_sha256': hashlib.sha256(bytes(actions)).hexdigest(),
        'actions': actions,
    }


def do_experiment(nseeds=SEEDS):
    results = []
    disagreements = 0
    gates = {'G1_no_read_paths_identical': True, 'G2_shared_history': True,
             'G3_labels_do_not_change_policy': True}
    for seed in range(nseeds):
        roles, tape = generate_world(seed)
        past = shared_history(seed, tape)
        assert len(past) == PRE
        assert sorted(Counter(e.door for e in past).values()) == [24, 24, 24]
        noise = common_noise(seed)
        read_rows, closed_rows = [], []
        for goal in GOALS:
            # Independent copies, but same bytes of the pre-fork past.
            history_copy = list(past)
            if history_copy != past:
                gates['G2_shared_history'] = False
            read_rows.append(one_arm(seed, roles, tape, history_copy, noise, goal, read=True))
            closed_rows.append(one_arm(seed, roles, tape, history_copy, noise, goal, read=False))
        if len({r['actions_sha256'] for r in closed_rows}) != 1:
            gates['G1_no_read_paths_identical'] = False
        if len({r['first_door'] for r in read_rows}) >= 2:
            disagreements += 1
        # Names are not policy logic. Two locally replayed schedules verify it.
        for goal in GOALS if seed < 4 else ():
            orig = next(r for r in read_rows if r['goal'] == goal)
            renamed = one_arm(seed, roles, tape, past, noise, goal,
                              read=True, display_label='renamed_' + goal)
            if orig['actions_sha256'] != renamed['actions_sha256']:
                gates['G3_labels_do_not_change_policy'] = False
        results.extend(read_rows + closed_rows)
    if not all(gates.values()):
        raise AssertionError('One or more protocol gates failed: ' + repr(gates))
    return results, disagreements, gates


def report(rows, disagreements, gates, nseeds):
    grouped = {(g, read): [r for r in rows if r['goal'] == g and r['read'] == read]
               for g in GOALS for read in (True, False)}
    summary = {}
    for (goal, read), rs in grouped.items():
        n = len(rs)
        summary[goal + ('_read' if read else '_unread')] = {
            'world_seeds': n,
            'mean_reward': round(sum(r['mean_reward'] for r in rs) / n, 6),
            'negative_fraction': round(sum(r['negative_fraction'] for r in rs) / n, 6),
            'new_symbol_fraction': round(sum(r['new_symbol_fraction'] for r in rs) / n, 6),
            'mean_normalized_choice_entropy': round(sum(r['entropy'] for r in rs) / n, 6),
            'choice_share_by_type': {
                role: round(sum(r['visits_by_role'][role] for r in rs)/(n * FUTURE), 6)
                for role in ROLES
            },
        }
    earned = summary['earn_read']['mean_reward']
    safe = summary['safety_read']['mean_reward']
    negative_safe = summary['safety_read']['negative_fraction']
    novelty_diff = summary['novelty_read']['new_symbol_fraction'] - summary['earn_read']['new_symbol_fraction']
    diversity_entropy = summary['diversity_read']['mean_normalized_choice_entropy']
    predictions = {
        'P1_earn_minus_safety_reward_ge_0.30': {'value': round(earned - safe, 6), 'met': earned-safe >= 0.30},
        'P2_safety_negative_le_0.035': {'value': negative_safe, 'met': negative_safe <= 0.035},
        'P3_novelty_minus_earn_new_symbols_ge_0.20': {'value': round(novelty_diff, 6), 'met': novelty_diff >= 0.20},
        'P4_diversity_choice_entropy_ge_0.95': {'value': diversity_entropy, 'met': diversity_entropy >= 0.95},
    }
    return {
        'protocol': 'LingYi fourth cut / shared past / four explicit objectives',
        'status': 'EXECUTED',
        'seeds': nseeds, 'forced_past': PRE, 'future_steps': FUTURE,
        'first_decision_disagreement_seeds': disagreements,
        'first_decision_disagreement_fraction': round(disagreements/nseeds, 6),
        'gate_checks': gates,
        'summary': summary,
        'predictions': predictions,
        'limits': 'All objectives and sensors are programmed; no autonomous value formation. Future experiences diverge after first choice.'
    }


def selftest():
    assert score('earn', [Event(0,0,5,'A'),Event(1,1,2,'B'),Event(2,2,3,'C')]) == [5,2,3]
    assert score('diversity',[Event(0,0,5,'A'),Event(1,1,2,'B'),Event(2,2,3,'C')]) == [-1,-1,-1]
    assert normalized_entropy([12,12,12]) > .999
    for s in range(4):
        roles,tape=generate_world(s)
        h=shared_history(s,tape)
        assert len(set(e.door for e in h))==3
        a=one_arm(s,roles,tape,h,common_noise(s),'earn',True)
        b=one_arm(s,roles,tape,h,common_noise(s),'earn',True,display_label='此名字是无关信息')
        assert a['actions']==b['actions']
    print('SELFTEST_PASS')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--seeds',type=int,default=SEEDS)
    parser.add_argument('--out',default='lingyi_four_goals_results.json')
    parser.add_argument('--selftest',action='store_true')
    a=parser.parse_args()
    if a.selftest:
        selftest()
        return
    if a.seeds < 2: parser.error('seeds >= 2')
    rows,disagreements,gates=do_experiment(a.seeds)
    public=report(rows,disagreements,gates,a.seeds)
    # Detailed paired rows contain no redundant full action sequences; hashes
    # and metrics are retained for independent rerun.
    public['rows']=[{k:v for k,v in r.items() if k!='actions'} for r in rows]
    Path(a.out).write_text(json.dumps(public,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in public.items() if k!='rows'},ensure_ascii=False,indent=2))
    print('SAVED',a.out,'ROWS',len(rows))


if __name__=='__main__': main()
