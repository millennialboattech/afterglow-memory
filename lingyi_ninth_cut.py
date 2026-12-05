# -*- coding: utf-8 -*-
"""LingYi Ninth Cut -- fixed internal weights, two external relational traces.

This experiment is a toy structural intervention, not a test of consciousness,
identity continuity, authentic social affiliation, or qualified internal memory.
Preregistered at lingyi_ninth_cut_preregister.md before any formal run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from pathlib import Path

SEEDS = 128
HISTORY_LEN = 20
FUTURE_LEN = 160
POLICY_GAIN = 3.0
SOCIAL_GAIN = .35
ARMS = ("neither", "read_only", "world_only", "both", "misbound")
HISTORIES = ("H_A", "H_B")
POLICY_WEIGHTS = (POLICY_GAIN,)  # immutable, unchanged in every arm


def history(seed: int, variant: str):
    assert variant in HISTORIES
    visits = [0] * (14 if variant == "H_A" else 6)
    visits += [1] * (HISTORY_LEN - len(visits))
    random.Random(17017 + 1723 * seed + (0 if variant == "H_A" else 1)).shuffle(visits)
    # Separate storage: traveler receipts, and independent counterpart ledgers.
    receipts = tuple((i, member) for i, member in enumerate(visits))
    counterparts = (sum(m == 0 for m in visits), sum(m == 1 for m in visits))
    return receipts, counterparts


def future_randomness(seed: int):
    # Counterfactual payoffs are generated separately, not observable by policy.
    action_rng = random.Random(31193 + 99173 * seed)
    reward_rng = random.Random(79031 + 21187 * seed)
    actions = tuple(action_rng.random() for _ in range(FUTURE_LEN))
    potentials = tuple((reward_rng.random(), reward_rng.random())
                       for _ in range(FUTURE_LEN))
    return actions, potentials


def decision(arm: str, receipts, coin: float) -> int:
    """No latent success probability, counterpart state, or reward in signature."""
    assert arm in ARMS
    if arm in ("read_only", "both", "misbound"):
        by_a = sum(member == 0 for _, member in receipts)
        by_b = len(receipts) - by_a
        if arm == "misbound":
            by_a, by_b = by_b, by_a
        p_a = 1. / (1. + math.exp(-POLICY_WEIGHTS[0] * (by_a - by_b) / HISTORY_LEN))
    else:
        p_a = .5
    return 0 if coin < p_a else 1


def success_probability(arm: str, counterparts, selected: int) -> float:
    if arm in ("world_only", "both", "misbound"):
        p = .5 + SOCIAL_GAIN * (2 * counterparts[selected] / HISTORY_LEN - 1)
        assert 0 <= p <= 1
        return p
    return .5


def run_one(seed: int, hist: str, arm: str, reverse_outcomes: bool = False):
    receipts, counterparts = history(seed, hist)
    coins, potentials = future_randomness(seed)
    choices, outcomes = [], []
    for i in range(FUTURE_LEN):
        chosen = decision(arm, receipts, coins[i])
        # Outcome is looked up strictly after choice, and no learning follows.
        u = potentials[i][chosen]
        if reverse_outcomes:
            u = 1. - u
        outcomes.append(int(u < success_probability(arm, counterparts, chosen)))
        choices.append(chosen)
    return {
        "seed": seed, "history": hist, "arm": arm,
        "success_rate": sum(outcomes) / FUTURE_LEN,
        "successes": sum(outcomes),
        "choice_A_rate": 1 - sum(choices) / FUTURE_LEN,
        "choices": choices,
        "outcomes": outcomes,
        "choice_sha256": hashlib.sha256(bytes(choices)).hexdigest(),
    }


def avg(xs):
    return sum(xs) / len(xs)


def quantile(sorted_x, q):
    pos = q * (len(sorted_x) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_x) - 1)
    return sorted_x[lo] * (hi - pos) + sorted_x[hi] * (pos - lo)


def interval(values, seed=20261205, n=2500):
    rng = random.Random(seed)
    total = len(values)
    sampled = sorted(avg([values[rng.randrange(total)] for _ in range(total)])
                     for _ in range(n))
    return [quantile(sampled, .025), quantile(sampled, .975)]


def experiment(nseeds=SEEDS):
    rows = []
    paired = []
    gates = {"G1_fixed_weights_and_no_update": True,
             "G2_neither_histories_same_choices": True,
             "G3_world_only_histories_same_choices": True,
             "G4_all_actions_reward_perturbation_invariant": True,
             "G5_dual_history_records_correspond": True,
             "G6_off_world_common_outcomes_when_same_choice": True}
    original_weights = POLICY_WEIGHTS
    for seed in range(nseeds):
        out = {}
        coins, potentials = future_randomness(seed)
        assert len(coins) == FUTURE_LEN == len(potentials)
        for hist in HISTORIES:
            receipts, counterparts = history(seed, hist)
            visits = tuple(member for _, member in receipts)
            if (len(receipts) != HISTORY_LEN or
                tuple(i for i, _ in receipts) != tuple(range(HISTORY_LEN)) or
                (visits.count(0), visits.count(1)) != counterparts or
                sum(counterparts) != HISTORY_LEN):
                gates["G5_dual_history_records_correspond"] = False
            for arm in ARMS:
                v = run_one(seed, hist, arm)
                out[(hist, arm)] = v
                rows.append({k: val for k, val in v.items()
                             if k not in ("choices", "outcomes")})
                # Perturb every potential outcome but keep history and policy RNG.
                flipped = run_one(seed, hist, arm, reverse_outcomes=True)
                if flipped["choices"] != v["choices"]:
                    gates["G4_all_actions_reward_perturbation_invariant"] = False
                if POLICY_WEIGHTS != original_weights:
                    gates["G1_fixed_weights_and_no_update"] = False
            # Off-world read_only + neither must use exactly the same reward
            # if they happen to select the same counterpart on the same round.
            a, b = out[(hist,"read_only")], out[(hist,"neither")]
            for j in range(FUTURE_LEN):
                if a["choices"][j] == b["choices"][j] and a["outcomes"][j] != b["outcomes"][j]:
                    gates["G6_off_world_common_outcomes_when_same_choice"] = False
        for arm, gate in (("neither","G2_neither_histories_same_choices"),
                          ("world_only","G3_world_only_histories_same_choices")):
            if out[("H_A",arm)]["choices"] != out[("H_B",arm)]["choices"]:
                gates[gate] = False
        paired.append({
            "seed":seed,
            "success_rates":{arm:avg([out[(h,arm)]["success_rate"] for h in HISTORIES])
                             for arm in ARMS},
            "choice_divergence_both":avg([int(x != y) for x,y in zip(
                out[("H_A","both")]["choices"],out[("H_B","both")]["choices"])])
        })
    if not all(gates.values()):
        return {"status":"INVALID", "gates":gates, "nseeds":nseeds}
    per_seed={arm:[p["success_rates"][arm] for p in paired] for arm in ARMS}
    means={arm:avg(per_seed[arm]) for arm in ARMS}
    diffs={
        "P1_both_history_action_divergence": [p["choice_divergence_both"] for p in paired],
        "P2_both_minus_neither": [p["success_rates"]["both"]-p["success_rates"]["neither"] for p in paired],
        "P3_interaction": [(p["success_rates"]["both"]-p["success_rates"]["read_only"])-(p["success_rates"]["world_only"]-p["success_rates"]["neither"]) for p in paired],
        "P4_misbound_minus_neither": [p["success_rates"]["misbound"]-p["success_rates"]["neither"] for p in paired],
        "P5_read_only_minus_neither": [p["success_rates"]["read_only"]-p["success_rates"]["neither"] for p in paired],
        "P6_world_only_minus_neither": [p["success_rates"]["world_only"]-p["success_rates"]["neither"] for p in paired],
    }
    cutoffs={"P1_both_history_action_divergence":("ge",.30),
             "P2_both_minus_neither":("ge",.04),
             "P3_interaction":("ge",.04),
             "P4_misbound_minus_neither":("le",-.04),
             "P5_read_only_minus_neither":("abs_le",.03),
             "P6_world_only_minus_neither":("abs_le",.03)}
    results={}
    for k,xs in diffs.items():
        v=avg(xs); mode,threshold=cutoffs[k]
        met=(v>=threshold if mode=="ge" else v<=threshold if mode=="le"
             else abs(v)<=threshold)
        results[k]={"value":v,"threshold":threshold,"comparison":mode,
                    "met":met,"descriptive_bootstrap_95":interval(xs)}
    return {"status":"EXECUTED", "protocol":"lingyi_ninth_cut_preregister.md",
            "nseeds":nseeds,"history_length":HISTORY_LEN,"future_length":FUTURE_LEN,
            "total_future_decisions":nseeds*2*len(ARMS)*FUTURE_LEN,
            "policy_weights":list(POLICY_WEIGHTS),"arms":list(ARMS),
            "gates":gates,"success_rates":means,"predictions":results,
            "per_seed_paired":paired,"per_seed_history_arm":rows,
            "limitations":"Synthetic external history, fixed response law, fixed non-learning policy, no claim of identity or qualified memory."}


def selftest():
    for seed in (0,1,7,43):
        x,y=history(seed,"H_A"),history(seed,"H_B")
        assert x[1]==(14,6) and y[1]==(6,14)
        assert x == history(seed,"H_A")
        assert run_one(seed,"H_A","neither")["choices"] == run_one(seed,"H_B","neither")["choices"]
        assert run_one(seed,"H_A","world_only")["choices"] == run_one(seed,"H_B","world_only")["choices"]
        assert run_one(seed,"H_A","both")["choices"] == run_one(seed,"H_A","both",True)["choices"]
    assert len(POLICY_WEIGHTS) == 1
    print("SELFTEST_PASS")


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--selftest",action="store_true")
    p.add_argument("--seeds",type=int,default=SEEDS)
    p.add_argument("--out",default="lingyi_ninth_cut_results.json")
    a=p.parse_args()
    if a.selftest: selftest(); return
    if a.seeds<2: p.error("--seeds must be >=2")
    data=experiment(a.seeds)
    Path(a.out).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in data.items() if k not in ("per_seed_paired","per_seed_history_arm")},ensure_ascii=False,indent=2))
    print("RESULT",a.out)

if __name__=="__main__": main()
