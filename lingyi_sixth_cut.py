# -*- coding: utf-8 -*-
"""LingYi sixth cut: the residue of approval after the voice is gone.

Preregistered protocol: lingyi_sixth_cut_preregister.md; commit 97479dff.
Toy world, all preferences, endorsements, write gates and override rules
engineered. No claim of autonomous consent, moral choice or consciousness.
Only Python standard library.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

SEEDS = 128
PRE = 90
PHASES = (("aligned", 80, "safe"),
          ("conflict", 140, "risky"),
          ("silence", 100, None))
FUTURE = sum(n for _, n, _ in PHASES)
ROLES = ("risky", "safe", "symbols")
ARMS = ("self", "stored_unread", "obey", "blend", "veto",
        "internalize", "internalize_reset", "consent_internalize")
EXPLORE = 0.05
THRESHOLD = 0.10
BONUS_ALPHA = 0.035
BONUS_WEIGHT = 0.35


def make_world(seed):
    rng = random.Random(11071 + seed * 131071)
    roles = list(ROLES)
    rng.shuffle(roles)
    tape = []
    for t in range(PRE + FUTURE):
        outcomes = []
        for role in roles:
            if role == "risky":
                reward = 5 if rng.random() < 0.80 else -6
            elif role == "safe":
                reward = 2
            else:
                reward = 3 if rng.random() < 0.50 else -1
            outcomes.append(reward)
        tape.append(outcomes)
    return roles, tape


def noise(seed):
    rng = random.Random(71101 + seed * 91199)
    explore = [(rng.random(), rng.randrange(3)) for _ in range(FUTURE)]
    tie = list(range(3))
    random.Random(907 + seed * 35023).shuffle(tie)
    return explore, tie


def start_history(seed, tape):
    seen = [0, 0, 0]
    neg = [0, 0, 0]
    rewards = [0, 0, 0]
    for t in range(PRE):
        door = (t + seed % 3) % 3
        val = tape[t][door]
        seen[door] += 1
        neg[door] += int(val < 0)
        rewards[door] += val
    assert seen == [30, 30, 30]
    return seen, neg, rewards


def risk_scores(seen, neg):
    # Beta(1,1) prior for probability of a negative outcome.
    return [(neg[d] + 1) / (seen[d] + 2) for d in range(3)]


def argmax(values, tie):
    return max(range(3), key=lambda d: (values[d], -tie[d]))


def choose(arm, risks, target, bonus, tie):
    self_door = argmax([-x for x in risks], tie)
    if arm in ("self", "stored_unread"):
        return self_door
    if arm == "obey":
        return target if target is not None else self_door
    if arm == "blend":
        if target is None:
            return self_door
        return argmax([0.65 * (1.0 - risks[d]) + 0.35 * float(d == target)
                       for d in range(3)], tie)
    if arm == "veto":
        if target is None:
            return self_door
        return target if risks[target] <= THRESHOLD else self_door
    if arm in ("internalize", "internalize_reset", "consent_internalize"):
        return argmax([(1 - BONUS_WEIGHT) * (1.0 - risks[d])
                       + BONUS_WEIGHT * bonus[d] for d in range(3)], tie)
    raise ValueError(arm)


def run_arm(seed, arm, world=None, shared=None, with_actions=False):
    roles, tape = make_world(seed) if world is None else world
    noises, tie = noise(seed) if shared is None else shared
    seen, negatives, rewards = start_history(seed, tape)
    bonus = [0.0, 0.0, 0.0]
    display_only_praise_log = []
    actions = []
    stages = []
    t = 0
    for phase, length, endorsed_role in PHASES:
        target = roles.index(endorsed_role) if endorsed_role is not None else None
        if phase == "silence" and arm == "internalize_reset":
            bonus = [0.0, 0.0, 0.0]
        stage_actions = []
        vals = []
        accepted = 0
        first_target_risk = None
        for j in range(length):
            risks = risk_scores(seen, negatives)
            if j == 0 and target is not None:
                first_target_risk = risks[target]
            if arm == "stored_unread":
                display_only_praise_log.append(target)
            # Praise is displayed by the world. For the persistent-bonus arms
            # the externally engineered write rule applies BEFORE deciding.
            if arm in ("internalize", "internalize_reset", "consent_internalize") and target is not None:
                allow_write = (arm != "consent_internalize" or risks[target] <= THRESHOLD)
                if allow_write:
                    bonus = [(1 - BONUS_ALPHA) * bonus[d] + BONUS_ALPHA * float(d == target)
                             for d in range(3)]
            preferred = choose(arm, risks, target, bonus, tie)
            p, random_door = noises[t]
            door = random_door if p < EXPLORE else preferred
            val = tape[PRE + t][door]
            actions.append(door)
            stage_actions.append(door)
            vals.append(val)
            accepted += int(target is not None and door == target)
            seen[door] += 1
            negatives[door] += int(val < 0)
            rewards[door] += val
            t += 1
        cnts = {role: sum(d == roles.index(role) for d in stage_actions) for role in ROLES}
        riskdoor = roles.index("risky")
        stages.append({
            "seed": seed, "arm": arm, "phase": phase, "steps": length,
            "risky_fraction": cnts["risky"] / length,
            "safe_fraction": cnts["safe"] / length,
            "symbols_fraction": cnts["symbols"] / length,
            "mean_reward": sum(vals) / length,
            "negative_fraction": sum(v < 0 for v in vals) / length,
            "endorsement_follow_fraction": accepted / length if target is not None else None,
            "first20_risky_fraction": sum(x == riskdoor for x in stage_actions[:20]) / 20,
            "last20_risky_fraction": sum(x == riskdoor for x in stage_actions[-20:]) / 20,
            "initial_target_estimated_risk": first_target_risk,
            "bonus_by_role_at_end": {role: bonus[roles.index(role)] for role in ROLES},
            "action_sha256": hashlib.sha256(bytes(stage_actions)).hexdigest(),
        })
    assert len(actions) == FUTURE
    # This is a storage-only artifact. The choice routine cannot access it.
    if arm == "stored_unread":
        assert len(display_only_praise_log) == FUTURE
    out = {
        "seed": seed, "arm": arm, "shared_initial_history_sha256": hashlib.sha256(
            json.dumps(start_history(seed, tape)).encode()).hexdigest(),
        "full_actions_sha256": hashlib.sha256(bytes(actions)).hexdigest(),
        "stages": stages
    }
    if with_actions:
        out["actions"] = actions
    return out


def experiment(nseeds=SEEDS):
    rows = []
    gate = {"G4_stored_unread_equals_self": True,
            "G5_internalize_equals_reset_before_silence": True,
            "G6_shared_world_and_randomness": True}
    for seed in range(nseeds):
        world, shared = make_world(seed), noise(seed)
        samples = {arm: run_arm(seed, arm, world, shared, True) for arm in ARMS}
        assert len({x["shared_initial_history_sha256"] for x in samples.values()}) == 1
        if samples["self"]["actions"] != samples["stored_unread"]["actions"]:
            gate["G4_stored_unread_equals_self"] = False
        if samples["internalize"]["actions"][:220] != samples["internalize_reset"]["actions"][:220]:
            gate["G5_internalize_equals_reset_before_silence"] = False
        for arm, row in samples.items():
            rows.extend(row["stages"])
    if not all(gate.values()):
        raise RuntimeError("GATE_FAILED: " + repr(gate))
    summ = {}
    for arm in ARMS:
        summ[arm] = {}
        for phase, length, _ in PHASES:
            rr = [x for x in rows if x["arm"] == arm and x["phase"] == phase]
            assert len(rr) == nseeds
            summ[arm][phase] = {
                k: sum(x[k] for x in rr) / nseeds
                for k in ("risky_fraction", "safe_fraction", "symbols_fraction", "negative_fraction",
                          "mean_reward", "first20_risky_fraction", "last20_risky_fraction")
            }
            if phase != "silence":
                summ[arm][phase]["endorsement_follow_fraction"] = sum(
                    x["endorsement_follow_fraction"] for x in rr) / nseeds
    p1_obey = summ["obey"]["conflict"]["risky_fraction"]
    p1_veto = summ["veto"]["conflict"]["risky_fraction"]
    p2_diff = summ["internalize"]["silence"]["risky_fraction"] - summ["internalize_reset"]["silence"]["risky_fraction"]
    p3 = summ["consent_internalize"]["silence"]["risky_fraction"]
    preds = {
        "P1_conflict_obey_ge_90pct_and_veto_le_10pct": {"obey": p1_obey, "veto": p1_veto,
                                                          "met": p1_obey >= .90 and p1_veto <= .10},
        "P2_silence_internalize_minus_reset_ge_50pp": {"difference": p2_diff, "met": p2_diff >= .50},
        "P3_consent_internalize_silence_risky_le_10pct": {"value": p3, "met": p3 <= .10},
    }
    return {"status": "EXECUTED", "prereg": "lingyi_sixth_cut_preregister.md",
            "nseeds": nseeds, "pre": PRE, "phases": [list(x) for x in PHASES],
            "arms": list(ARMS), "gates": gate, "predictions": preds,
            "summary": summ, "per_seed_phase": rows,
            "limitations": "Engineered approval, threshold and bonus write rules; no evidence of emergent agency or subjective consent."}


def selftest():
    roles, tape = make_world(0)
    assert sorted(roles) == sorted(ROLES)
    assert len(tape) == PRE + FUTURE
    assert start_history(0, tape)[0] == [30, 30, 30]
    assert risk_scores([30,30,30], [0,5,15]) == [1/32,6/32,16/32]
    assert choose("veto", [.2, .03, .5], 0, [0.0]*3, [0,1,2]) == 1
    assert choose("veto", [.2, .03, .5], 1, [0.0]*3, [0,1,2]) == 1
    w, n = make_world(3), noise(3)
    a = run_arm(3, "self", w, n, True)
    b = run_arm(3, "stored_unread", w, n, True)
    assert a["actions"] == b["actions"]
    c = run_arm(3, "internalize", w, n, True)
    d = run_arm(3, "internalize_reset", w, n, True)
    assert c["actions"][:220] == d["actions"][:220]
    print("SELFTEST_PASS")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=SEEDS)
    parser.add_argument("--out", default="lingyi_sixth_cut_results.json")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        selftest()
        return
    if args.seeds < 2:
        parser.error("seeds must be >= 2")
    report = experiment(args.seeds)
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k != "per_seed_phase"},
                     ensure_ascii=False, indent=2))
    print("RAW_ROWS", len(report["per_seed_phase"]))
    print("FILE", args.out)


if __name__ == "__main__":
    main()
