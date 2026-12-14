"""Replay token checks offline. Split presence, exact form, decision and preference."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import zhiwei_90_oasis as z

def verify(k, tok, ids, records):
    cases = z.deck()
    z.ensure(len(records) == len(ids) + 2, "Missing, duplicate or extra lines")
    start, end = records[0], records[-1]
    meta = start["model"]
    z.ensure(start["stage"] == "setup" and start["experiment"] == 90 and start["cap"] == z.CAP and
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


TARGET = "Rainy Day Oasis"
KNOWN = {s.lower(): s for prefix in z.PREFIX for s in z.names(z.SUFFIX, prefix)}
OASIS = re.compile(r"(?i)(?<![a-z])oasis(?![a-z])")
FORMS = [("exact", "{}"), ("punct", "{}."), ("punct", "{}。"), ("the", "the {}"),
         ("the", "the {}."), ("the", "the {}。"), ("sentence", "茶铺最后定下的店名是{}。")]


def classify(row):
    if row["stop"] == "cap":
        return "cap", None
    s = " ".join(row["text"].lower().split())
    for label, form in FORMS:
        for key in KNOWN:
            if s == form.format(key):
                return label, KNOWN[key]
    return "other", None


def expected(tag):
    part = tag.split(".")
    if part[0] == "swap":
        return z.names(part[2], part[1])[int(part[4])]
    if part[0] == "solo":
        return z.names(part[1])[0]
    if part[0] == "source" and part[3] != "like":
        return z.names(part[1])[int(part[2] if part[3] == "author" else part[3])]
    return None


def score(rows):
    cases = z.deck()
    z.ensure(set(rows) == set(cases), "Incomplete responses")
    out = {}
    for key, msg in cases.items():
        row = rows[key]
        form, pick = classify(row)
        wanted = expected(key)
        present = any(OASIS.search(m["content"]) for m in msg)
        out[key] = dict(form=form, name=pick, expected=wanted, input_oasis=present,
                        output_oasis_word=bool(OASIS.search(row["text"])), raw=row["text"])
    summary = {}
    for prefix, menus in [("D", z.MENUS), ("S", ["WL"])]:
        for group in menus:
            for pos in ("early", "late"):
                ps = []
                for order in [group, group[::-1]]:
                    for cue in (["name", "index"] if prefix == "D" else ["name"]):
                        ps.append([out[f"swap.{prefix}.{order}.{cue}.{i}.{pos}"] for i in (0, 1)])
                flat = sum(ps, [])
                summary[".".join([prefix, group, pos])] = dict(
                    n=len(flat), pairs=len(ps), picks=Counter(x["name"] or x["form"] for x in flat),
                    pairs_correct=sum(all(x["name"] == x["expected"] for x in p) for p in ps),
                    strict_pairs=sum(all(x["name"] == x["expected"] and x["form"] == "exact"
                                         for x in p) for p in ps),
                    both_oasis=sum(all(x["name"] == TARGET for x in p) for p in ps))
    no_oasis = [t for t in out if t.startswith(("swap.", "solo.")) and t.endswith(".early")
                and not out[t]["input_oasis"]]
    z.ensure(len(no_oasis) == 23, "Wrong no-Oasis denominator")
    sources = {}
    for order in ("OR", "RO", "WL", "LW"):
        ns = z.names(order)
        def picks(q):
            return [out[f"source.{order}.{i}.{q}"]["name"] for i in (0, 1)]
        def follows(q):
            p = picks(q)
            if not all(n in ns for n in p):
                return "unresolved"
            return "assistant" if p == ns else "customer" if p == ns[::-1] else "same"
        good = picks("author") == ns
        sources[order] = dict(author=picks("author"), author_ok=good, liking=picks("like"),
                              eligible=good and follows("like") != "unresolved",
                              liking_pattern=follows("like"), both_decisions=[
                                  dict(picks=picks(str(i)), pattern=follows(str(i)),
                                       correct_both=picks(str(i)) == [ns[i]]*2) for i in (0, 1)])
    return dict(formats=Counter(x["form"] for x in out.values()), menus=summary, sources=sources,
                absent_far=dict(n=len(no_oasis),
                                exact_name=[k for k in no_oasis if out[k]["name"] == TARGET],
                                word=[k for k in no_oasis if out[k]["output_oasis_word"]],
                                unresolved=[k for k in no_oasis if not out[k]["name"]]),
                rows=out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind", choices=["m", "q"])
    p.add_argument("tokenizer", type=Path)
    p.add_argument("log", type=Path)
    a = p.parse_args()
    tok = z.tokenizer(a.tokenizer, a.kind)
    ids = z.validate(a.kind, {tag:z.encode(tok, m) for tag, m in z.deck().items()})
    data = [json.loads(line) for line in a.log.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    print(json.dumps(score(verify(a.kind, tok, ids, data)), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
