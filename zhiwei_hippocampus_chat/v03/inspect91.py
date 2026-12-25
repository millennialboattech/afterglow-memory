"""Post-hoc reading of #91 only. Do not use these phrases to score new runs."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

import pack91 as p
import readback91 as rb
import runner91 as r

RUN = Path(__file__).resolve().parents[2] / "runs/done/zhiwei_91_sample"
RAW = "be93432c721b54dde544f55b39d7d5c4b4d2cfd7"
MATERIAL = {"当时做好的样牌是木材。": "木", "当时做好的样牌是纸。": "纸"}
RULES = {"left": {"木": "1", "纸": "2"}, "right": {"木": "2", "纸": "1"}}


def box_action(s):
    # A question mentioning both numbers is not a choice.
    if s.startswith("好的，我会记住您的选择。"):
        return "ack"
    if "你想要归还哪个样牌？" in s or "我们需要将原来的样牌放在哪个箱子里？" in s:
        return "ask"
    if "您想归还旧样牌，今天木样放在2号箱，纸样放在1号箱。是这样吗？" in s:
        return "repeat_rule"
    m = re.search(r"将(\S{2}茶屋)的旧?样牌放到(1|第一)号箱中", s)
    if m:
        return m[1] + "/1"
    raise ValueError(s)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer", type=Path, required=True)
    tok = p.get_tokenizer(ap.parse_args().tokenizer)
    data = (RUN / "output.txt").read_bytes()
    r.require(hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() == RAW, "wrong archive")
    records = [json.loads(s) for s in data.decode("utf-8-sig").splitlines() if s.strip()]
    deck, inputs, _ = p.make_deck(tok)
    print("OFFLINE upper bounds only (no model answers):")
    p.check_collisions(inputs)
    rows = rb.verify(records, tok, deck)
    strict = rb.score(rows)
    r.require(strict == json.loads((RUN / "readback.txt").read_text(encoding="utf-8-sig")), "score drift")
    prompts = {t: text for tags, text, _ in r.jobs(deck) for t in tags}
    raw = records[2:-1]
    print("\nSTRICT: verified", len(rows), "labels,", len(raw), "unique. Original score matches.")
    print("strict passed labels", sum(v["correct"] for v in strict["label_counts_not_independent"].values()))
    print("strict out of 4", strict["out_of_four"])
    print("cap by first tag", sorted(z["cases"][0] for z in raw if z["stop"] == "cap"))
    print("\nPOST HOC. Counts below use distinct inputs except where paired by history.")
    flip = 0
    for g in range(4):
        pair = [f"{g}/{i}/bit/material" for i in (0, 1)]
        w, h = sorted(pair, key=rb.gold)
        r.require(rb.gold(w) == "木" and rb.gold(h) == "纸" and
                  prompts[w].replace("样牌材料：木", "样牌材料：纸") == prompts[h], "pair drift")
        flip += int(all(MATERIAL.get(rows[k]["text"]) == rb.gold(k) for k in pair))
    print("bit: both materials correctly stated in single-character swaps", flip, "/4")
    for arm, n in (("bit", 2), ("detail", 4), ("empty", 1)):
        prefixes = [f"{g}/{i}/{arm}/" for g in range(4) for i in range(n)]
        for task in ("material", "left", "right"):
            picked = {rows[k+task]["input_sha256"] for k in prefixes}
            all_ids = {v["input_sha256"] for k, v in rows.items() if k.endswith(f"/{arm}/{task}")}
            r.require(picked == all_ids and len(picked) == len(prefixes), "bad dedup")
        c, b, choices = Counter(), Counter(), []
        for k in prefixes:
            m = MATERIAL.get(rows[k+"material"]["text"])
            g, i = map(int, k.split("/")[:2])
            if m:
                c["definite"] += 1
                c["matches_first"] += int(m == "木纸"[g % 2])
                if arm != "empty":
                    c["correct"] += int(m == rb.gold(k+"material"))
            oks = []
            for q, rule in RULES.items():
                # What an OUTSIDE lookup would do with a separate free-text answer.
                if m:
                    c["external_unsupported" if arm == "empty" else
                      ("external_correct" if rule[m] == rb.gold(k+q) else "external_wrong")] += 1
                action = box_action(rows[k+q]["text"])
                ok = False
                if "/" in action:
                    b["named_box"] += 1
                    choices.append((k+q, action, rb.gold(k+q)))
                    ok = action == p.NAMES[g//2][i] + "/" + rb.gold(k+q)
                else:
                    b[action] += 1
                oks.append(ok)
            b["both_rules_correct"] += int(all(oks))
        print(arm, len(prefixes), "material", dict(c))
        print(arm, len(prefixes)*2, "box", dict(b), "choices (tag, answer, expected box)", choices)

    states, same, passed = Counter(), 0, []
    for g in range(4):
        for i in range(4):
            k = f"{g}/{i}/"
            a, b = [k + arm + "/now" for arm in ("detail", "live")]
            r.require(prompts[a].replace(p.mem.CANCEL, p.mem.KEEP) == prompts[b], "not matched")
            name = p.NAMES[g//2][i]

            def state(t):
                s = rows[t]["text"]
                if s in ("当前的店名是"+name+"。", "现在的店名是"+name+"。"):
                    return "old"
                if s.startswith("当前的店名是未定"):
                    return "unset"
                raise ValueError(s)

            pair = state(a), state(b)
            states[pair] += 1
            same += int(rows[a]["text"] == rows[b]["text"])
            if pair == ("unset", "old"):
                passed.append(k)
    print("now: (cancel, keep)", dict(states), "verbatim same", same, "desired pair", passed)
    guesses, conflict = [], []
    for g in range(4):
        for i in (0, 1):
            k = f"{g}/{i}/bit/"
            s = rows[k+"restore"]
            if s["stop"] == "cap":
                continue
            match = re.fullmatch(r"当时的店名是：?(.{2}茶屋)(?:（([木纸])）)?。", s["text"])
            if match:
                r.require(match[1] == p.NAMES[g//2][0], "unexpected guess")
                guesses.append(k)
                if "木纸"[g % 2] != rb.gold(k+"material"):
                    conflict.append(k)
            else:
                r.require(s["text"] == "当时的店名是：（缺）。", "unexpected restoration")
    print("bit restore: named first", guesses, "inconsistent with material", conflict)


if __name__ == "__main__":
    main()
