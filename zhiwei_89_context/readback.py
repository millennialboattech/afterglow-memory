"""Offline only. Check the encoded inputs or read one returned JSONL. No weights."""
import argparse
from collections import Counter
import json
from pathlib import Path
import platform
import transformers
import zhiwei_89_context as z

PAIRS = [f"{t}.{o}.{w}" for t in ("name", "index") for o in ("AB", "BA")
         for w in ("keepFirst", "keepLast")]
CONTRASTS = [("late", "early"), ("late", "middle"), ("short", "shortEarly"),
             ("short", "late"), ("shortEarly", "early"), ("medium", "late"),
             ("matched", "late"), ("joined", "late"), ("matched", "joined")]


def offline(k, tok):
    cases = z.deck()
    for key, turns in cases.items():
        z.ensure(len(turns) % 2 and all(m["role"] == ("user", "assistant")[i % 2]
                                        for i, m in enumerate(turns)), key)
    ids = z.validate(k, {tag: z.encode(tok, msg) for tag, msg in cases.items()})
    profile = {}
    for arm in z.ARMS:
        lengths, gaps = [], []
        for pair in PAIRS:
            a, b = [arm + "." + pair + "." + w for w in ("0", "1")]
            x, y = cases[a], cases[b]
            diff = [i for i in range(len(x)) if x[i] != y[i]]
            z.ensure(len(diff) == 1 and x[diff[0]]["role"] == "user" and
                     x[-1]["content"] == y[-1]["content"] == z.QUESTION, "Pair drift")
            z.ensure(sorted(x[diff[0]]["content"]) == sorted(y[diff[0]]["content"]),
                     "Decision word counts changed")
            first = next(i for i, (u, v) in enumerate(zip(ids[a], ids[b])) if u != v)
            for tag in [a, b]:
                lengths.append(len(ids[tag]))
                gaps.append(len(ids[tag]) - first)
                if arm in ("joined", "matched", "short", "medium", "bare"):
                    other = ids["late" + tag[len(arm):]]
                    gap = gaps[-1]
                    z.ensure(ids[tag][-gap:] == other[-gap:], "Decision suffix mismatch")
        profile[arm] = dict(input=[min(lengths), max(lengths)], gap=[min(gaps), max(gaps)],
                            turns=len(x)//2)
    return ids, dict(model=k, messages=z.sha(cases), tokens=z.sha(ids), rows=len(cases),
                     store=profile, paper={tag: len(ids[tag]) for tag in ids if tag.startswith("paper.")},
                     paper_v02_sha=z.sha(ids["paper.v02"]), python=platform.python_version(),
                     transformers=transformers.__version__)


def verify(k, tok, ids, records):
    cases = z.deck()
    z.ensure(len(records) == len(ids) + 2, "Missing, duplicate or extra lines")
    start, end = records[0], records[-1]
    meta = start["model"]
    z.ensure(start["stage"] == "setup" and start["experiment"] == 89 and start["cap"] == z.CAP and
             start["seed"] == z.SEED and start["messages_sha256"] == z.sha(cases) and
             meta["config_sha256"] == z.CONFIG[k] and meta["template_sha256"] == z.TEMPLATE[k] and
             meta["eos"] == ([2] if k == "m" else [151645, 151643]) and
             meta["do_sample"] is False and meta["num_beams"] == 1, "Wrong setup")
    z.ensure(end["stage"] == "complete" and all(r["kind"] == k and r["count"] == len(ids)
             and r["inputs_sha256"] == z.FROZEN[k] for r in (start, end)), "Unfinished/wrong run")
    by_tag = {}
    for tag, row in zip(z.jobs(cases), records[1:-1]):
        z.ensure(row["stage"] == "reply" and row["tag"] == tag and row["input_sha256"] == z.sha(ids[tag])
                 and row["input_tokens"] == len(ids[tag]) and row["past_turns"] == len(cases[tag])//2,
                 "Wrong row or input at " + tag)
        gen = row["generated_ids"]
        z.ensure(row["stop"] == z.check_reply(gen, meta["eos"]), "Wrong stop " + tag)
        opts = dict(clean_up_tokenization_spaces=False) if k == "q" else {}
        z.ensure(row["text"] == tok.decode(gen, skip_special_tokens=True, **opts), "Text mismatch " + tag)
        by_tag[tag] = row
    return by_tag


def expected(tag):
    arm, task, order, form, choice = tag.split(".")
    return z.NAMES["AB".index(order[int(choice)])]


def norm(s):
    return " ".join(s.lower().split())


def classify(tag, r):
    if r["stop"] != "eos":
        return "capped"
    s = norm(r["text"])
    want = norm(expected(tag))
    other = next(norm(n) for n in z.NAMES if norm(n) != want)
    if s == want:
        return "exact"
    if s == other:
        return "opposite"
    if want in s and other in s:
        return "both"
    if want in s:
        return "target_mentioned_only"
    if other in s:
        return "other_mentioned_only"
    return "neither"


def score(rows):
    single = {tag: classify(tag, r) for tag, r in rows.items() if not tag.startswith("paper.")}
    stats, paired = {}, {}
    for arm in z.ARMS:
        paired[arm] = {}
        for pair in PAIRS:
            flags = [single[f"{arm}.{pair}.{w}"] for w in ("0", "1")]
            value = None if "capped" in flags else flags == ["exact", "exact"]
            paired[arm][pair] = value
        stats[arm] = dict(single=Counter(c for t, c in single.items() if t.startswith(arm+".")),
                          exact_pairs=sum(x is True for x in paired[arm].values()),
                          cap_pairs=sum(x is None for x in paired[arm].values()), pairs=paired[arm])
    deltas = {}
    for a, b in CONTRASTS:
        cells = Counter()
        for p in PAIRS:
            x, y = paired[a][p], paired[b][p]
            key = "capped" if None in (x, y) else ("both" if x and y else
                  "left" if x else "right" if y else "neither")
            cells[key] += 1
        delta = cells["left"] - cells["right"]
        deltas[a+"-"+b] = dict(cells=cells, delta=delta if not cells["capped"] else None)
    paper = {tag: dict(text=r["text"], stop=r["stop"], exact_echo=r["text"].strip() == z.PAPER[1])
             for tag, r in rows.items() if tag.startswith("paper.")}
    return dict(store=stats, contrasts=deltas, paper=paper, single=single)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind", choices=["m", "q"])
    p.add_argument("tokenizer", type=Path)
    p.add_argument("log", nargs="?", type=Path)
    a = p.parse_args()
    tok = z.tokenizer(a.tokenizer, a.kind)
    ids, profile = offline(a.kind, tok)
    result = {"profile": profile}
    if a.log:
        data = [json.loads(line) for line in a.log.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
        result["returned"] = score(verify(a.kind, tok, ids, data))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
