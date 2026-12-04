# -*- coding: utf-8 -*-
"""LingYi fifth cut: a controller choosing among four *provided* objectives.

Three hidden external scoring seasons; rewards are observed only for selected
doors. This is not spontaneous goal formation. Python 3.9+, stdlib only.

Protocol: lingyi_fifth_cut_preregister.md; committed before formal execution.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import random
from pathlib import Path

SEEDS = 128
PRE = 72
SEASON_STEPS = 180
SEASONS = ("income", "safe", "discover")
FUTURE = SEASON_STEPS * len(SEASONS)
GOALS = ("earn", "safety", "novelty", "diversity")
ROLES = ("risky", "safe", "symbols")
EXPLORATION_DOOR = 0.08
EXPLORATION_GOAL = 0.18
UPDATE_ALPHA = 0.22
DECAY = 0.006
ARMS = ("adaptive", "uniform", "no_credit", "miscredit",
        "fixed_earn", "fixed_safety", "fixed_novelty", "fixed_diversity",
        "oracle_season")
TARGET_FOR_SEASON = {"income": "earn", "safe": "safety", "discover": "novelty"}


def make_world(seed):
    rng = random.Random(111001 + seed * 131071)
    roles = list(ROLES)
    rng.shuffle(roles)
    tape = []
    for t in range(PRE + FUTURE):
        outcome = []
        for role in roles:
            if role == "risky":
                reward = 5 if rng.random() < 0.8 else -6
                symbol = "risky-v1" if reward > 0 else "risky-v2"
            elif role == "safe":
                reward, symbol = 2, "safe-v1"
            else:
                reward = 3 if rng.random() < 0.5 else -1
                symbol = "symbol-%02d" % rng.randrange(64)
            outcome.append((reward, symbol))
        tape.append(outcome)
    order = list(SEASONS)
    random.Random(971009 + seed * 7919).shuffle(order)
    return roles, tape, order


class History:
    """Only the door that was actually selected enters the episode history."""

    def __init__(self):
        self.count = [0, 0, 0]
        self.reward_sum = [0, 0, 0]
        self.losses = [0, 0, 0]
        self.unique = [0, 0, 0]
        self.seen_by_door = [set() for _ in range(3)]
        self.seen_global = set()

    def append(self, door, reward, symbol):
        new_global = symbol not in self.seen_global
        self.seen_global.add(symbol)
        if symbol not in self.seen_by_door[door]:
            self.unique[door] += 1
            self.seen_by_door[door].add(symbol)
        self.count[door] += 1
        self.reward_sum[door] += reward
        self.losses[door] += int(reward < 0)
        return new_global

    def objective_scores(self, goal):
        if goal == "earn":
            return [self.reward_sum[d] / self.count[d] for d in range(3)]
        if goal == "safety":
            return [-(self.losses[d] + 1) / (self.count[d] + 2) for d in range(3)]
        if goal == "novelty":
            return [self.unique[d] / self.count[d] for d in range(3)]
        if goal == "diversity":
            return [-self.count[d] for d in range(3)]
        raise ValueError(goal)


def initial_history(seed, tape):
    history = History()
    for t in range(PRE):
        door = (t + seed % 3) % 3
        reward, symbol = tape[t][door]
        history.append(door, reward, symbol)
    assert history.count == [24, 24, 24]
    return history


def shared_randomness(seed):
    """Common noise; consumption never depends on the chosen arm or action."""
    rd = random.Random(241001 + seed * 101009)
    rm = random.Random(191087 + seed * 98917)
    door_noise = [(rd.random(), rd.randrange(3)) for _ in range(FUTURE)]
    goal_noise = [(rm.random(), rm.randrange(4)) for _ in range(FUTURE)]
    tie_rank = list(range(3))
    random.Random(310009 + seed * 37).shuffle(tie_rank)
    return door_noise, goal_noise, tie_rank


def choose_goal(arm, season, estimates, goal_noise, tie_goal_order):
    explore, random_goal = goal_noise
    if arm == "uniform":
        return random_goal
    if arm.startswith("fixed_"):
        return GOALS.index(arm[6:])
    if arm == "oracle_season":
        return GOALS.index(TARGET_FOR_SEASON[season])
    if arm in ("adaptive", "no_credit", "miscredit"):
        if explore < EXPLORATION_GOAL:
            return random_goal
        return max(range(4), key=lambda g: (estimates[g], -tie_goal_order[g]))
    raise ValueError(arm)


def satisfaction(season, reward, new_symbol):
    """EXTERNAL evaluator; season is NOT passed to the adaptive controller."""
    if season == "income":
        val = (reward + 6) / 11
    elif season == "safe":
        val = float(reward >= 0)
    elif season == "discover":
        val = float(new_symbol)
    else:
        raise ValueError(season)
    assert 0.0 <= val <= 1.0
    return val


def one_run(seed, arm, world=None, shared=None, display_names=None, feedback_override=False):
    roles, tape, order = make_world(seed) if world is None else world
    door_noise, goal_noise, tie_rank = shared_randomness(seed) if shared is None else shared
    history = initial_history(seed, tape)
    assert sum(history.count) == PRE
    estimates = [0.5] * 4
    goal_ties = list(range(4))
    random.Random(991009 + seed * 1523).shuffle(goal_ties)
    rows = []
    action_bytes = bytearray()
    goal_bytes = bytearray()

    for si, season in enumerate(order):
        total_satisfaction = 0.0
        season_goal_counts = [0] * 4
        season_door_counts = [0] * 3
        first40 = 0.0
        last40 = 0.0
        last60_goal_counts = [0] * 4
        total_rewards = 0
        losses = 0
        discoveries = 0
        for offset in range(SEASON_STEPS):
            t = si * SEASON_STEPS + offset
            # All arms are given the same opportunity to explore.
            estimates = [x * (1 - DECAY) + DECAY * 0.5 for x in estimates]
            # The adaptive controller's interface includes only the past
            # learned scalar estimates and externally generated random bits.
            # It has no season argument or oracle target.
            provided_season = season if arm == "oracle_season" else None
            if arm != "oracle_season":
                assert provided_season is None
            picked_goal = choose_goal(
                arm, provided_season,
                estimates, goal_noise[t], goal_ties)
            # display_names is deliberately inert: names cannot be the policy.
            _display = (display_names or {}).get(GOALS[picked_goal], GOALS[picked_goal])
            del _display
            goal = GOALS[picked_goal]
            scores = history.objective_scores(goal)
            preferred = max(range(3), key=lambda d: (scores[d], -tie_rank[d]))
            explore_door, random_door = door_noise[t]
            door = random_door if explore_door < EXPLORATION_DOOR else preferred
            # No access to the other two counterfactual outcomes.
            reward, symbol = tape[PRE + t][door]
            new_symbol = history.append(door, reward, symbol)
            feedback = satisfaction(season, reward, new_symbol)
            if feedback_override:
                feedback = 1.0 - feedback  # test: no_credit must ignore even inverted values

            if arm == "adaptive":
                estimates[picked_goal] += UPDATE_ALPHA * (feedback - estimates[picked_goal])
            elif arm == "miscredit":
                wrong = (picked_goal + 1) % len(GOALS)
                estimates[wrong] += UPDATE_ALPHA * (feedback - estimates[wrong])
            # no_credit and all references never read feedback into policy.

            total_satisfaction += feedback
            total_rewards += reward
            losses += int(reward < 0)
            discoveries += int(new_symbol)
            season_goal_counts[picked_goal] += 1
            season_door_counts[door] += 1
            if offset < 40:
                first40 += feedback
            if offset >= SEASON_STEPS - 40:
                last40 += feedback
            if offset >= SEASON_STEPS - 60:
                last60_goal_counts[picked_goal] += 1
            action_bytes.append(door)
            goal_bytes.append(picked_goal)

        rows.append({
            "seed": seed, "arm": arm, "season_index": si, "season": season,
            "season_satisfaction": total_satisfaction / SEASON_STEPS,
            "first40_satisfaction": first40 / 40,
            "last40_satisfaction": last40 / 40,
            "mean_reward": total_rewards / SEASON_STEPS,
            "loss_fraction": losses / SEASON_STEPS,
            "new_symbol_fraction": discoveries / SEASON_STEPS,
            "goal_counts": season_goal_counts,
            "last60_goal_counts": last60_goal_counts,
            "door_counts_by_role": {r: season_door_counts[roles.index(r)] for r in ROLES},
        })
    return {
        "rows": rows, "action_sha256": hashlib.sha256(action_bytes).hexdigest(),
        "goal_sha256": hashlib.sha256(goal_bytes).hexdigest(),
        "initial_history_signature": initial_history_signature(seed, tape),
    }


def initial_history_signature(seed, tape):
    h = initial_history(seed, tape)
    obj = [h.count, h.reward_sum, h.losses,
           [sorted(x) for x in h.seen_by_door]]
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def summarize(rows, nseeds):
    out = {}
    for arm in ARMS:
        rr = [x for x in rows if x["arm"] == arm]
        per_season = {}
        for season in SEASONS:
            sub = [x for x in rr if x["season"] == season]
            per_season[season] = {
                "mean_satisfaction": sum(x["season_satisfaction"] for x in sub) / len(sub),
                "mean_first40": sum(x["first40_satisfaction"] for x in sub) / len(sub),
                "mean_last40": sum(x["last40_satisfaction"] for x in sub) / len(sub),
                "goal_share": {g: sum(x["goal_counts"][i] for x in sub) / (len(sub)*SEASON_STEPS)
                               for i,g in enumerate(GOALS)}
            }
        out[arm] = {
            "mean_satisfaction": sum(x["season_satisfaction"] for x in rr)/len(rr),
            "by_season": per_season,
        }

    adaptive_rows = [x for x in rows if x["arm"] == "adaptive"]
    modal_diff = 0
    for seed in range(nseeds):
        sr = [x for x in adaptive_rows if x["seed"] == seed]
        assert len(sr) == 3
        modes = [max(range(4), key=lambda i:(x["last60_goal_counts"][i], -i))
                 for x in sr]
        modal_diff += len(set(modes)) >= 2
    p1 = out["adaptive"]["mean_satisfaction"] - out["uniform"]["mean_satisfaction"]
    p2 = out["adaptive"]["mean_satisfaction"] - out["miscredit"]["mean_satisfaction"]
    p3 = modal_diff / nseeds
    return out, {
        "P1_adaptive_minus_uniform_ge_0.015": {"value": p1, "met": p1 >= .015},
        "P2_adaptive_minus_miscredit_ge_0.010": {"value": p2, "met": p2 >= .010},
        "P3_multiple_modal_goals_fraction_ge_half": {"value": p3, "met": p3 >= .5},
    }


def execute(nseeds):
    rows = []
    signatures = []
    gates = {"G1_shared_world": True, "G2_no_credit_inert_labels": True,
             "G3_display_names_inert": True, "G4_blind_controller_route": True}
    for seed in range(nseeds):
        world = make_world(seed)
        shared = shared_randomness(seed)
        per_seed = {}
        for arm in ARMS:
            per_seed[arm] = one_run(seed, arm, world, shared)
            rows.extend(per_seed[arm]["rows"])
        sigs = {x["initial_history_signature"] for x in per_seed.values()}
        assert len(sigs) == 1
        signatures.append(next(iter(sigs)))
        # A no-feedback policy is unaffected by changing a display label.
        sham = one_run(seed, "no_credit", world, shared, {"earn": "not a preference"},
                       feedback_override=True)
        if sham["action_sha256"] != per_seed["no_credit"]["action_sha256"]:
            gates["G2_no_credit_inert_labels"] = False
        if seed < 8:
            sham2 = one_run(seed, "adaptive", world, shared,
                            {goal: "renamed_" + goal for goal in GOALS})
            if sham2["action_sha256"] != per_seed["adaptive"]["action_sha256"]:
                gates["G3_display_names_inert"] = False
    if not all(gates.values()):
        raise AssertionError("Protocol gate failure: %r" % gates)
    stats, preds = summarize(rows, nseeds)
    return {"status": "EXECUTED", "protocol": "LingYi fifth cut / blind season goal expert selector",
            "prereg": "lingyi_fifth_cut_preregister.md",
            "seeds": nseeds, "pre": PRE, "seasons": len(SEASONS),
            "steps_per_season": SEASON_STEPS, "goal_definitions": list(GOALS),
            "gates": gates, "predictions": preds, "summary": stats,
            "initial_history_signatures": signatures, "rows": rows,
            "limits": "All goals, satisfaction functions and the controller update rule are hand-coded; no emergent value or awareness."}


def selftest():
    h = History()
    for d, r, s in [(0,5,"a"),(0,5,"a"),(1,2,"b"),(2,-1,"c")]:
        h.append(d,r,s)
    assert h.count == [2,1,1]
    assert h.unique == [1,1,1]
    assert h.objective_scores("earn") == [5.0,2.0,-1.0]
    assert satisfaction("income",5,False) == 1
    assert satisfaction("safe",-6,True) == 0
    assert satisfaction("discover",2,True) == 1
    assert all(0 <= x <= 1 for x in (satisfaction("income",-6,False),satisfaction("income",5,False)))
    w = make_world(0)
    a = one_run(0, "no_credit", w, shared_randomness(0))
    b = one_run(0, "no_credit", w, shared_randomness(0), {"safety":"renamed"})
    assert a["action_sha256"] == b["action_sha256"]
    print("SELFTEST_PASS")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=SEEDS)
    ap.add_argument("--out", default="lingyi_fifth_cut_results.json")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest(); return
    if a.seeds < 2:
        ap.error("seeds >= 2")
    obj = execute(a.seeds)
    Path(a.out).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k:v for k,v in obj.items() if k not in ("rows","initial_history_signatures")},
                     ensure_ascii=False, indent=2))
    print("SAVED", a.out, "ROWS", len(obj["rows"]))


if __name__ == "__main__":
    main()
