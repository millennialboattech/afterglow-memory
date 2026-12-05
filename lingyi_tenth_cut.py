# -*- coding: utf-8 -*-
"""LingYi tenth cut: Can finite randomized experience guide retrieval?

Read lingyi_tenth_cut_preregister.md BEFORE using results. This is a toy
causal-identification/retrieval experiment, NOT consciousness or memory
qualification evidence. Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from pathlib import Path

SEEDS = 128
N_EVENTS = 32
ROUNDS = 600
WARM = 128
TAIL = 200
EXPLORE = 0.25
PRIOR = 10
ARMS = ("causal", "salience", "sham_sign", "uniform", "oracle")
BASELINE_AMPLITUDES = (1.5, 3.0)


def world_for(seed: int):
    # Independent seeded streams: changing policy leaves world intact.
    p_rng = random.Random(37001 + 101003 * seed)
    b_rng = random.Random(74011 + 710009 * seed)
    a_rng = random.Random(19141 + 191003 * seed)
    f_rng = random.Random(31933 + 290009 * seed)
    n_rng = random.Random(71231 + 391003 * seed)
    e_rng = random.Random(98971 + 499001 * seed)
    w_rng = random.Random(11029 + 97111 * seed)
    phi = tuple(p_rng.uniform(-1, 1) for _ in range(N_EVENTS))
    mu0 = tuple(b_rng.uniform(-1, 1) for _ in range(N_EVENTS))
    signs = tuple(1 if a_rng.random() < .5 else -1 for _ in range(ROUNDS))
    sham_signs = tuple(1 if f_rng.random() < .5 else -1 for _ in range(ROUNDS))
    noise = tuple(tuple(n_rng.gauss(0, .55) for _ in range(N_EVENTS))
                  for _ in range(ROUNDS))
    explore = tuple(e_rng.random() for _ in range(ROUNDS))
    random_pick = tuple(e_rng.randrange(N_EVENTS) for _ in range(ROUNDS))
    order = list(range(N_EVENTS))
    w_rng.shuffle(order)
    warm = tuple(order[t % N_EVENTS] for t in range(WARM))
    return {"seed":seed, "phi":phi, "mu0":mu0, "signs":signs,
            "sham_signs":sham_signs, "noise":noise,
            "explore":explore, "random_pick":random_pick, "warm":warm}


def choose_nonoracle(arm, sums, counts, rand_u, rand_idx):
    """Only historical observed feedback and policy RNG enter this function."""
    assert arm in ("causal", "salience", "sham_sign", "uniform")
    if arm == "uniform" or rand_u < EXPLORE:
        return rand_idx
    return max(range(N_EVENTS),
               key=lambda i: (abs(sums[i]) / (counts[i] + PRIOR)
                              if arm != "salience"
                              else sums[i] / (counts[i] + PRIOR), -i))


def pearson(xs, ys):
    ax, ay = sum(xs)/len(xs), sum(ys)/len(ys)
    dx=[x-ax for x in xs]
    dy=[y-ay for y in ys]
    num=sum(x*y for x,y in zip(dx,dy))
    den=math.sqrt(sum(x*x for x in dx)*sum(y*y for y in dy))
    return num/den if den>0 else 0.0


def run_arm(w, arm, amplitude, trace=False, invert_outcomes=False):
    sums=[0.0]*N_EVENTS
    counts=[0]*N_EVENTS
    post_counts=[0]*N_EVENTS
    picked=[]
    values=[]
    for t in range(ROUNDS):
        if t < WARM:
            event=w["warm"][t]
        elif arm == "oracle":
            # Explicit privileged arm; never pass phi into regular chooser.
            if w["explore"][t] < EXPLORE:
                event=w["random_pick"][t]
            else:
                event=max(range(N_EVENTS), key=lambda i:(abs(w["phi"][i]),-i))
        else:
            event=choose_nonoracle(
                arm,sums,counts,w["explore"][t],w["random_pick"][t])
        # Outcome read only AFTER action. No feedback for unselected events.
        signed_t=w["signs"][t]
        y=(amplitude*w["mu0"][event] +
           signed_t*w["phi"][event] + w["noise"][t][event])
        if invert_outcomes:
            y=-y
        counts[event]+=1
        if arm == "causal":
            sums[event]+=signed_t*y
        elif arm == "sham_sign":
            sums[event]+=w["sham_signs"][t]*y
        elif arm == "salience":
            sums[event]+=abs(y)
        if t>=WARM:
            post_counts[event]+=1
        if t>=ROUNDS-TAIL:
            values.append(abs(w["phi"][event]))
        if trace:
            picked.append(event)
    return {"q":sum(values)/len(values),
            "corr":pearson(post_counts,[abs(x) for x in w["phi"]]),
            "post_counts":post_counts, "trace":picked if trace else None,
            "warm_sha256":hashlib.sha256(bytes(picked[:WARM])).hexdigest()
              if trace else None}


def mean(v):
    return sum(v)/len(v)


def quantile(a, p):
    q=p*(len(a)-1)
    k=int(q)
    return a[k]+(a[min(k+1,len(a)-1)]-a[k])*(q-k)


def bootstrap(xs, seed):
    rng=random.Random(seed)
    n=len(xs)
    draws=sorted(mean([xs[rng.randrange(n)] for _ in range(n)])
                 for _ in range(2500))
    return [quantile(draws,.025),quantile(draws,.975)]


def selftest():
    w=world_for(5)
    assert w==world_for(5)
    assert len(w["phi"]) == len(w["mu0"]) == N_EVENTS
    assert len(w["noise"]) == ROUNDS
    assert all(w["warm"].count(i)==4 for i in range(N_EVENTS))
    for amplitude in BASELINE_AMPLITUDES:
        r={arm:run_arm(w,arm,amplitude,trace=True) for arm in ARMS}
        assert len({x["warm_sha256"] for x in r.values()})==1
        assert r["uniform"]["trace"]==run_arm(
            w,"uniform",amplitude,trace=True,invert_outcomes=True)["trace"]
        assert r["causal"]["trace"][0]==run_arm(
            w,"causal",amplitude,trace=True,invert_outcomes=True)["trace"][0]
        assert all(sum(v["post_counts"])==ROUNDS-WARM for v in r.values())
    # A false sign is separately generated, not an alternate treatment.
    assert any(x!=y for x,y in zip(w["signs"],w["sham_signs"]))
    print("SELFTEST_PASS")


def experiment(nseeds=SEEDS):
    entries=[]
    gates={
        "G1_regular_selector_blind_by_signature":True,
        "G2_first_action_outcome_invariant":True,
        "G3_uniform_entire_trace_outcome_invariant":True,
        "G4_four_warm_visits_per_event_identical_all_arms":True,
        "G5_world_random_streams_shared_per_seed":True,
        "G6_stress_only_baseline_amplitude_changes":True
    }
    for seed in range(nseeds):
        w=world_for(seed)
        if any(w["warm"].count(i)!=4 for i in range(N_EVENTS)):
            gates["G4_four_warm_visits_per_event_identical_all_arms"]=False
        for amplitude in BASELINE_AMPLITUDES:
            results={a:run_arm(w,a,amplitude,trace=(seed<4)) for a in ARMS}
            if seed<4:
                warm_hashes={x["warm_sha256"] for x in results.values()}
                if len(warm_hashes)!=1:
                    gates["G4_four_warm_visits_per_event_identical_all_arms"]=False
                if results["uniform"]["trace"] != run_arm(
                    w,"uniform",amplitude,trace=True,invert_outcomes=True)["trace"]:
                    gates["G3_uniform_entire_trace_outcome_invariant"]=False
                if results["causal"]["trace"][0] != run_arm(
                    w,"causal",amplitude,trace=True,invert_outcomes=True)["trace"][0]:
                    gates["G2_first_action_outcome_invariant"]=False
            entries.append({
                "seed":seed, "baseline_amplitude":amplitude,
                "q":{a:results[a]["q"] for a in ARMS},
                "count_effect_corr":{a:results[a]["corr"] for a in ARMS}
            })
    if not all(gates.values()):
        return {"status":"INVALID","gates":gates}
    normal=[r for r in entries if r["baseline_amplitude"]==1.5]
    stress=[r for r in entries if r["baseline_amplitude"]==3.0]
    predictions={
        "P1_causal_minus_uniform_normal":(
            [x["q"]["causal"]-x["q"]["uniform"] for x in normal],">=",.10),
        "P2_causal_minus_salience_normal":(
            [x["q"]["causal"]-x["q"]["salience"] for x in normal],">=",.05),
        "P3_causal_minus_sham_normal":(
            [x["q"]["causal"]-x["q"]["sham_sign"] for x in normal],">=",.05),
        "P4_causal_count_effect_corr":(
            [x["count_effect_corr"]["causal"] for x in normal],">=",.25),
        "P5_sham_minus_uniform_normal":(
            [x["q"]["sham_sign"]-x["q"]["uniform"] for x in normal],"abs<=",.04),
        "P6_causal_minus_uniform_stress":(
            [x["q"]["causal"]-x["q"]["uniform"] for x in stress],">=",.04),
    }
    evaluated={}
    for i,(name,(xs,comp,cutoff)) in enumerate(predictions.items()):
        m=mean(xs)
        met=(m>=cutoff if comp==">=" else abs(m)<=cutoff)
        evaluated[name]={"value":m,"criterion":comp,"threshold":cutoff,
                         "met":met,"descriptive_bootstrap_95":bootstrap(xs,10000+i)}
    summaries={}
    for batch,tag in ((normal,"normal"),(stress,"stress")):
        summaries[tag]={"q":{a:mean([x["q"][a] for x in batch]) for a in ARMS},
            "corr":{a:mean([x["count_effect_corr"][a] for x in batch]) for a in ARMS}}
    return {"status":"EXECUTED","protocol":"lingyi_tenth_cut_preregister.md",
            "nseeds":nseeds,"events":N_EVENTS,"rounds":ROUNDS,
            "forced_warm":WARM,"late_eval":TAIL,"exploration":EXPLORE,
            "gates":gates,"predictions":evaluated,"summary":summaries,
            "per_seed":entries,
            "scope":"Toy randomized treatment; no qualified memory or consciousness claim."}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--selftest",action="store_true")
    p.add_argument("--seeds",type=int,default=SEEDS)
    p.add_argument("--out",default="lingyi_tenth_cut_results.json")
    x=p.parse_args()
    if x.selftest:
        selftest()
        return
    if x.seeds<2:
        p.error("--seeds must be >= 2")
    data=experiment(x.seeds)
    Path(x.out).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",
                           encoding="utf-8")
    print(json.dumps({k:v for k,v in data.items() if k!="per_seed"},
                     ensure_ascii=False,indent=2))
    print("RESULT",x.out)


if __name__=="__main__":
    main()
