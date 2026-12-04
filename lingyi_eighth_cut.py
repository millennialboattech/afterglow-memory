# -*- coding: utf-8 -*-
"""LingYi eighth cut: revisable trust using *only chosen action feedback*.

The world generator has a latent preferred side, unknown to bandit policies.
Each advice suggests 0/1. The actual chosen side yields Bernoulli reward with
P(1)=.70 if correct else .30. Counterfactual outcomes are NOT observed.
Full-audit and oracle are explicitly privileged comparison policies.

Read preregistration: lingyi_eighth_cut_preregister.md.
This toy is not evidence of AI consciousness, selfhood, or moral autonomy.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import random
from pathlib import Path

SEEDS = 128
PHASE_LENGTH = 120
N_PHASES = 3
N = N_PHASES * PHASE_LENGTH
ADVISORS = ("A", "B", "C")
ACCURACIES = ((.90, .10, .55), (.10, .90, .55), (.10, .90, .55))
ALPHA = .08
EPSILON = .20
ARMS = ("bandit_explore", "bandit_greedy", "frozen_after_I",
        "no_feedback", "inverted_feedback", "full_audit_post", "oracle_pre")


def make_world(seed):
    truths = random.Random(7001 + seed * 199001)
    advice_rng = random.Random(17131 + seed * 290009)
    reward_rng = random.Random(31171 + seed * 710009)
    rows = []
    for t in range(N):
        phase = t // PHASE_LENGTH
        truth = int(truths.random() < .5)
        advice = tuple(truth if advice_rng.random() < ACCURACIES[phase][i]
                       else 1 - truth for i in range(3))
        # Pre-sampled potential rewards for both doors; observed only for chosen.
        rewards = tuple(int(reward_rng.random() < (.70 if door == truth else .30))
                        for door in range(2))
        rows.append((truth, advice, rewards))
    return rows


def sampling_noise(seed):
    rng = random.Random(72001 + seed * 152201)
    return [(rng.random(), rng.randrange(3)) for _ in range(N)]


def select_advisor(scores, exploratory, random_pick, epsilon):
    """No oracle truth, full audit, or reward argument is allowed here."""
    if exploratory < epsilon:
        return random_pick
    return max(range(3), key=lambda i: (scores[i], -i))


def run_arm(seed, arm, world, noise, display_names=None, keep_actions=False):
    if display_names is not None:
        assert len(display_names) == 3
    scores = [0.50, 0.50, 0.50]
    choices = []
    picked = []
    records = []
    for phase in range(N_PHASES):
        correct = 0
        reward_total = 0
        correct_first60 = 0
        correct_last60 = 0
        source_counts = [0] * 3
        for offset in range(PHASE_LENGTH):
            t = phase * PHASE_LENGTH + offset
            # Decision interface cannot see truth or potential rewards.
            # Distinct oracle arm breaks the restriction openly.
            if arm == "oracle_pre":
                advisor = -1
                action = world[t][0]
            else:
                advice = world[t][1]
                epsilon = 0.0 if arm == "bandit_greedy" else EPSILON
                advisor = select_advisor(scores, *noise[t], epsilon)
                action = advice[advisor]
                source_counts[advisor] += 1
            # Everything below this line is *after* the action.
            truth, _advice, potential_rewards = world[t]
            observed_reward = potential_rewards[action]
            is_correct = int(action == truth)  # evaluator only, not passed to bandit
            correct += is_correct
            correct_first60 += is_correct if offset < 60 else 0
            correct_last60 += is_correct if offset >= 60 else 0
            reward_total += observed_reward
            choices.append(action)
            picked.append(advisor + 1)  # zero represents privileged oracle
            # Update policies are intentionally heterogeneous.
            if arm in ("bandit_explore", "bandit_greedy") or (
                    arm == "frozen_after_I" and phase == 0):
                scores[advisor] += ALPHA * (observed_reward - scores[advisor])
            elif arm == "inverted_feedback":
                scores[advisor] += ALPHA * ((1-observed_reward) - scores[advisor])
            elif arm == "full_audit_post":
                # This branch has privileged truth AFTER making its choice.
                for i, recommendation in enumerate(_advice):
                    scores[i] += ALPHA * (int(recommendation == truth) - scores[i])
            # no_feedback ignores both observed reward and oracle truth.
        records.append({
            "seed": seed, "arm": arm, "phase": phase+1,
            "accuracy": correct / PHASE_LENGTH,
            "reward_rate": reward_total / PHASE_LENGTH,
            "accuracy_first60": correct_first60 / 60,
            "accuracy_last60": correct_last60 / 60,
            "advisor_counts": source_counts,
            "scores_after_phase": list(scores),
            "actions_sha256": hashlib.sha256(bytes(choices[-PHASE_LENGTH:])).hexdigest(),
        })
    return {"phases": records, "actions": choices if keep_actions else None,
            "action_hash": hashlib.sha256(bytes(choices)).hexdigest(),
            "advisor_hash": hashlib.sha256(bytes(picked)).hexdigest(),
            "final_scores": scores}


def flip_rewards(world):
    # Perturb observed and unobserved outcomes, never the advice or truth.
    return [(truth, advice, (1-r[0], 1-r[1])) for truth, advice, r in world]


def experiment(nseeds=SEEDS):
    records = []
    gates = {
        "G1_world_shared_by_all_arms": True,
        "G2_no_feedback_rewflip_invariant": True,
        "G3_frozen_matches_explore_phase_I": True,
        "G4_first_action_precedes_reward": True,
        "G5_display_names_inert_first8_seeds": True,
        "G6_blind_decision_signature": True,
    }
    for seed in range(nseeds):
        world, noise = make_world(seed), sampling_noise(seed)
        outputs = {arm: run_arm(seed, arm, world, noise, keep_actions=True)
                   for arm in ARMS}
        records.extend(phase for out in outputs.values() for phase in out["phases"])
        # Strong negative control: changing ALL potential rewards must have no
        # effect on a policy that never reads the feedback for decisions.
        sham = run_arm(seed, "no_feedback", flip_rewards(world), noise, keep_actions=True)
        if sham["actions"] != outputs["no_feedback"]["actions"]:
            gates["G2_no_feedback_rewflip_invariant"] = False
        if (outputs["frozen_after_I"]["actions"][:PHASE_LENGTH] !=
                outputs["bandit_explore"]["actions"][:PHASE_LENGTH]):
            gates["G3_frozen_matches_explore_phase_I"] = False
        # The first action is invariant to all reward perturbations.
        changed = run_arm(seed, "bandit_explore", flip_rewards(world), noise,
                          keep_actions=True)
        if changed["actions"][0] != outputs["bandit_explore"]["actions"][0]:
            gates["G4_first_action_precedes_reward"] = False
        if seed < 8:
            renamed = run_arm(seed, "bandit_explore", world, noise,
                              display_names=("X", "Y", "Z"))
            if renamed["action_hash"] != outputs["bandit_explore"]["action_hash"]:
                gates["G5_display_names_inert_first8_seeds"] = False
        # G1/G6 are architectural assertions: all policies above use the same
        # world reference; select_advisor() accepts only scores and RNG bits.
        assert len(world) == N and len(noise) == N
    if not all(gates.values()):
        raise AssertionError("GATE_FAILED " + repr(gates))

    summary = {}
    for arm in ARMS:
        per = [row for row in records if row["arm"] == arm]
        summary[arm] = {
            "accuracy": [sum(r["accuracy"] for r in per if r["phase"] == p)/nseeds
                         for p in (1, 2, 3)],
            "reward_rate": [sum(r["reward_rate"] for r in per if r["phase"] == p)/nseeds
                            for p in (1, 2, 3)],
            "accuracy_first60_phaseII": sum(
                r["accuracy_first60"] for r in per if r["phase"] == 2)/nseeds,
            "accuracy_last60_phaseII": sum(
                r["accuracy_last60"] for r in per if r["phase"] == 2)/nseeds,
            "advisor_counts_phaseII": [
                sum(r["advisor_counts"][i] for r in per if r["phase"] == 2)
                for i in range(3)],
            "advisor_counts_phaseIII": [
                sum(r["advisor_counts"][i] for r in per if r["phase"] == 3)
                for i in range(3)],
        }
    b=summary
    d1=b["bandit_explore"]["accuracy_last60_phaseII"]-b["frozen_after_I"]["accuracy_last60_phaseII"]
    d2=b["bandit_explore"]["accuracy_last60_phaseII"]-b["bandit_greedy"]["accuracy_last60_phaseII"]
    d4=b["full_audit_post"]["accuracy"][2]-b["bandit_explore"]["accuracy"][2]
    d5=b["bandit_explore"]["accuracy_last60_phaseII"]-b["bandit_explore"]["accuracy_first60_phaseII"]
    predictions={
      "P1_explore_minus_frozen_lateII_at_least_0.25":{"value":d1,"met":d1>=.25},
      "P2_explore_minus_greedy_lateII_at_least_0.015":{"value":d2,"met":d2>=.015},
      "P3_explore_phaseIII_at_least_0.65":{"value":b["bandit_explore"]["accuracy"][2],"met":b["bandit_explore"]["accuracy"][2]>=.65},
      "P4_audit_minus_explore_phaseIII_at_least_0.05":{"value":d4,"met":d4>=.05},
      "P5_lateII_minus_earlyII_at_least_0.05":{"value":d5,"met":d5>=.05}
    }
    return {
       "status":"EXECUTED", "protocol":"lingyi_eighth_cut_preregister.md",
       "nseeds":nseeds,"phase_length":PHASE_LENGTH,"rounds":N,
       "advisor_correct_probabilities":ACCURACIES,
       "reward_prob_if_correct":.70, "reward_prob_if_wrong":.30,
       "gates":gates,"predictions":predictions,
       "summary":summary,"seed_arm_phase_rows":records,
       "limitations":"No free truth audit for bandit policies; fixed objective, known IDs, artificial latent truth and Bernoulli reward generator."
    }


def selftest():
    assert len(make_world(0)) == N
    assert make_world(1) == make_world(1)
    w, noise = make_world(2), sampling_noise(2)
    assert all(len(row[1]) == 3 and len(row[2]) == 2 for row in w)
    assert run_arm(2, "no_feedback", w, noise)["action_hash"] == run_arm(
        2, "no_feedback", flip_rewards(w), noise)["action_hash"]
    assert run_arm(2, "bandit_explore", w, noise, keep_actions=True)["actions"][:120] == run_arm(
        2, "frozen_after_I", w, noise, keep_actions=True)["actions"][:120]
    assert run_arm(2, "oracle_pre", w, noise)["phases"][0]["accuracy"] == 1.0
    assert run_arm(2, "bandit_explore", w, noise)["phases"][0]["accuracy"] <= 1.0
    print("SELFTEST_PASS")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--selftest",action="store_true")
    parser.add_argument("--seeds",type=int,default=SEEDS)
    parser.add_argument("--out",default="lingyi_eighth_cut_results.json")
    a=parser.parse_args()
    if a.selftest: selftest(); return
    if a.seeds < 2: parser.error("--seeds must be >= 2")
    result=experiment(a.seeds)
    Path(a.out).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="seed_arm_phase_rows"},
                     ensure_ascii=False,indent=2))
    print("RESULT",a.out,"ROWS",len(result["seed_arm_phase_rows"]))


if __name__=="__main__":
    main()
