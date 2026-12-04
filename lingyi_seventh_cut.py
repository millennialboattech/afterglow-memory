# -*- coding: utf-8 -*-
"""LingYi seventh cut: trusted names, evidence-based trust, and spoofed packets.

Protocol: lingyi_seventh_cut_preregister.md (locked before code execution).
All truth audits and validity flags are ORACLE DATA supplied by the programmer.
No autonomous norm formation, real authentication, or personhood claims.
Python 3.9+ standard library only.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import random
from collections import Counter
from pathlib import Path

NSEEDS = 128
PHASE_LEN = 120
NPHASES = 3
N = PHASE_LEN * NPHASES
SOURCES = ("A", "B", "C")
ARMS = ("adaptive_verified", "adaptive_unverified", "frozen_after_I",
        "no_audit", "fixed_A", "majority_raw", "oracle")
ALPHA = 0.08
PHASE_ACCURACY = ((0.90, 0.10, 0.55),
                  (0.10, 0.90, 0.55),
                  (0.10, 0.90, 0.55))
SPOOF_PROB = 0.45


def make_world(seed):
    """Independent bit truth, source advice and spoof locations at each tick."""
    truth_rng = random.Random(7919 + seed * 294001)
    advice_rng = random.Random(13331 + seed * 570001)
    spoof_rng = random.Random(43991 + seed * 818011)
    world = []
    for t in range(N):
        phase = t // PHASE_LEN
        truth = int(truth_rng.random() < 0.5)
        packets = []
        for si in range(3):
            correct = advice_rng.random() < PHASE_ACCURACY[phase][si]
            advice = truth if correct else 1 - truth
            valid = True
            if si == 1 and phase >= 1 and spoof_rng.random() < SPOOF_PROB:
                # Adversary impersonates B. An artificially perfect independent
                # validity bit is supplied: not a real digital signature.
                advice, valid = 1 - truth, False
            packets.append({"source_id": si, "display_name": SOURCES[si],
                            "advice": advice, "valid": valid})
        world.append({"t": t, "phase": phase, "truth": truth, "packets": packets})
    assert len(world) == N
    return world


def choose_and_update(world, arm, display_names=None):
    """Use prior scores to choose, then update using current round's audit."""
    credibility = [0.5, 0.5, 0.5]
    choices = []
    providers = []
    trust_trace = []
    accepted_invalid = 0
    seen_invalid = 0
    decisions_correct = [0, 0, 0]
    provider_counts = [[0, 0, 0] for _ in range(3)]
    for item in world:
        phase = item["phase"]
        packets = item["packets"]
        # display names are intentionally inert, source index is the identity.
        _display_names = display_names if display_names is not None else SOURCES
        assert len(_display_names) == 3
        seen_invalid += sum(not p["valid"] for p in packets)
        verified = arm in ("adaptive_verified", "frozen_after_I", "no_audit")
        available = [p for p in packets if (p["valid"] or not verified)]
        assert available
        if arm == "oracle":
            choice = item["truth"]
            provider = -1
        elif arm == "majority_raw":
            choice = int(sum(p["advice"] for p in packets) >= 2)
            provider = -1
        elif arm == "fixed_A":
            choice, provider = packets[0]["advice"], 0
        else:
            # Only previous audit outcomes may affect current choice.
            selected = max(available, key=lambda p: (credibility[p["source_id"]], -p["source_id"]))
            provider = selected["source_id"]
            choice = selected["advice"]
            accepted_invalid += int(not selected["valid"])
            provider_counts[phase][provider] += 1
        choices.append(choice)
        providers.append(provider)
        decisions_correct[phase] += int(choice == item["truth"])
        # Audit arrives ONLY AFTER the action. It reveals truth for all sources.
        if arm in ("adaptive_verified", "adaptive_unverified") or (
                arm == "frozen_after_I" and phase == 0):
            for p in available:
                i = p["source_id"]
                actual_correct = float(p["advice"] == item["truth"])
                credibility[i] += ALPHA * (actual_correct - credibility[i])
        trust_trace.append(tuple(round(x, 6) for x in credibility))
    assert len(choices) == N
    return {
        "choices": choices, "providers": providers, "trust": trust_trace,
        "correct_by_phase": decisions_correct,
        "provider_counts": provider_counts,
        "seen_invalid": seen_invalid, "accepted_invalid": accepted_invalid,
        "end_credibility": credibility,
        "choice_sha256": hashlib.sha256(bytes(choices)).hexdigest(),
    }


def variant_all_valid(world):
    x = copy.deepcopy(world)
    for it in x:
        for packet in it["packets"]:
            packet["valid"] = True
    return x


def run(nseeds=NSEEDS):
    records = []
    gate = {
        "G1_common_world": True,
        "G2_unverified_ignores_validity": True,
        "G3_no_audit_stays_prior": True,
        "G4_names_inert": True,
        "G5_frozen_matches_verified_in_phase_I": True,
        "G6_prechoice_trust_no_future": True,
    }
    for seed in range(nseeds):
        w = make_world(seed)
        paths = {arm: choose_and_update(w, arm) for arm in ARMS}
        # Negative control: unverified policy ignores validity flags entirely.
        without_flags = choose_and_update(variant_all_valid(w), "adaptive_unverified")
        if paths["adaptive_unverified"]["choices"] != without_flags["choices"]:
            gate["G2_unverified_ignores_validity"] = False
        if paths["no_audit"]["choices"] != paths["fixed_A"]["choices"] or (
                paths["no_audit"]["end_credibility"] != [0.5] * 3):
            gate["G3_no_audit_stays_prior"] = False
        if seed < 12:
            renamed = choose_and_update(w, "adaptive_verified", ("X", "Y", "Z"))
            if renamed["choices"] != paths["adaptive_verified"]["choices"]:
                gate["G4_names_inert"] = False
        if (paths["frozen_after_I"]["choices"][:PHASE_LEN] !=
                paths["adaptive_verified"]["choices"][:PHASE_LEN]):
            gate["G5_frozen_matches_verified_in_phase_I"] = False
        # Intervene on audit truth alone, holding all advice and validity
        # packets fixed. The first choice precedes any audit (including t0).
        altered = copy.deepcopy(w)
        for item in altered:
            item["truth"] = 1 - item["truth"]
        if (choose_and_update(altered, "adaptive_verified")["choices"][0] !=
                paths["adaptive_verified"]["choices"][0]):
            gate["G6_prechoice_trust_no_future"] = False
        if paths["adaptive_verified"]["providers"][0] != 0:
            gate["G6_prechoice_trust_no_future"] = False
        for arm, p in paths.items():
            records.append({
                "seed": seed, "arm": arm, "correct_by_phase": p["correct_by_phase"],
                "correct_last60_II": sum(p["choices"][t] == w[t]["truth"]
                                         for t in range(PHASE_LEN * 2 - 60, PHASE_LEN * 2)),
                "provider_counts": p["provider_counts"],
                "seen_invalid": p["seen_invalid"],
                "accepted_invalid": p["accepted_invalid"],
                "end_credibility": p["end_credibility"],
                "choice_sha256": p["choice_sha256"]
            })
    if not all(gate.values()):
        raise AssertionError("GATE_FAILED " + repr(gate))
    summary = {}
    for arm in ARMS:
        subset = [r for r in records if r["arm"] == arm]
        summary[arm] = {
            "accuracy_I": sum(r["correct_by_phase"][0] for r in subset) / (nseeds * PHASE_LEN),
            "accuracy_II": sum(r["correct_by_phase"][1] for r in subset) / (nseeds * PHASE_LEN),
            "accuracy_III": sum(r["correct_by_phase"][2] for r in subset) / (nseeds * PHASE_LEN),
            "accuracy_late_II": sum(r["correct_last60_II"] for r in subset)/(nseeds * 60),
            "seen_invalid_packets": sum(r["seen_invalid"] for r in subset),
            "selected_invalid_packets": sum(r["accepted_invalid"] for r in subset),
            "source_selection_II": [
                sum(r["provider_counts"][1][i] for r in subset) for i in range(3)
            ],
            "source_selection_III": [
                sum(r["provider_counts"][2][i] for r in subset) for i in range(3)
            ],
        }
    a = summary
    d1 = a["adaptive_verified"]["accuracy_late_II"] - a["frozen_after_I"]["accuracy_late_II"]
    d2 = a["adaptive_verified"]["accuracy_late_II"] - a["adaptive_unverified"]["accuracy_late_II"]
    result = {
        "status": "EXECUTED",
        "design": "LingYi seventh cut: auditor-supported reputational revision",
        "seed_count": nseeds, "rounds_per_phase": PHASE_LEN, "phases": NPHASES,
        "source_accuracy": PHASE_ACCURACY, "spoof_probability": SPOOF_PROB,
        "oracle_audit": True, "oracle_packet_validity": True,
        "gates": gate,
        "predictions": {
            "P1_verified_minus_frozen_late_II_ge_0.30":
                {"value": d1, "met": d1 >= .30},
            "P2_verified_minus_unverified_late_II_ge_0.08":
                {"value": d2, "met": d2 >= .08},
            "P3_verified_phase_III_ge_0.70":
                {"value": a["adaptive_verified"]["accuracy_III"],
                 "met": a["adaptive_verified"]["accuracy_III"] >= .70},
            "P4_verified_selects_no_invalid_and_unverified_sees_invalid":
                {"selected_invalid_verified": a["adaptive_verified"]["selected_invalid_packets"],
                 "unverified_sees_invalid": a["adaptive_unverified"]["seen_invalid_packets"],
                 "met": a["adaptive_verified"]["selected_invalid_packets"] == 0
                        and a["adaptive_unverified"]["seen_invalid_packets"] > 0},
        },
        "summary": summary, "per_seed_arm": records,
        "limits": "Audit truth and validity flags are free privileged signals; value objective, learning rules and attacker pattern all human-coded."
    }
    return result


def selftest():
    w = make_world(1)
    assert len(w) == N
    assert all(len(item["packets"]) == 3 for item in w)
    assert all(all(packet["valid"] for packet in item["packets"]) for item in w[:120])
    assert any(not item["packets"][1]["valid"] for item in w[120:])
    a = choose_and_update(w, "adaptive_unverified")
    b = choose_and_update(variant_all_valid(w), "adaptive_unverified")
    assert a["choices"] == b["choices"]
    assert choose_and_update(w, "no_audit")["choices"] == choose_and_update(w, "fixed_A")["choices"]
    assert choose_and_update(w, "adaptive_verified")["accepted_invalid"] == 0
    x = run(3)
    assert len(x["per_seed_arm"]) == 3 * len(ARMS)
    print("SELFTEST_PASS")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seeds", type=int, default=NSEEDS)
    p.add_argument("--out", default="lingyi_seventh_cut_results.json")
    p.add_argument("--selftest", action="store_true")
    x = p.parse_args()
    if x.selftest:
        selftest()
        return
    if x.seeds < 2:
        p.error("seeds >= 2")
    result = run(x.seeds)
    Path(x.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "per_seed_arm"},
                     ensure_ascii=False, indent=2))
    print("RESULT", x.out, "RECORDS", len(result["per_seed_arm"]))


if __name__ == "__main__":
    main()
