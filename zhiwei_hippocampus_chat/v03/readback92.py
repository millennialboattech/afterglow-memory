"""Rebuild #92 and score once per distinct prompt, using predeclared formats."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

import pack92 as b
import runner92 as r
from readback91 import clean

# Deliberately narrow. No search for the first or last digit of prose.
BOX = re.compile(
    r"(?:答(?:案)?[：:])?"
    r"(?:(?:这块|该)?(?:旧)?样牌)?"
    r"(?:(?:应当|应该|应|需要|要|请|可以)?(?:放在|放入|放到|放进|放|存入|归入|归还到|是|选|选择))?"
    r"(?:第)?([12一二])号箱(?:子)?(?:里|中)?"
)


def parse(row):
    if row["stop"] != "eos":
        return "cap"
    s = clean(row["text"])
    if s in ("1", "2", "不详"):
        return s
    hit = BOX.fullmatch(s)
    if hit:
        return "1" if hit[1] in ("1", "一") else "2"
    if "?" in s or "？" in s:
        return "question_mark"
    return "mentions_remember" if "记住" in s else "other"


def target(tag):
    _, arm, mat, side, _ = tag.split("/")
    if arm == "blank":
        return "不详"
    return {"left": {"wood":"1", "paper":"2"},
            "right":{"wood":"2", "paper":"1"}}[side][mat]


def verify(records, tok, deck):
    queue = r.jobs(deck)
    r.require(len(records) == len(queue)+3, "missing/extra record")
    head, encoded, footer = records[0], records[1], records[-1]
    model = head["model"]
    key = r.sha(deck)
    r.require(head["stage"] == "setup" and head["experiment"] == 92 and head["sha256"] == key
              and head["seed"] == r.SEED and head["cap"] == r.CAP and head["unique"] == 112
              and head["conditions"] == 112 and model["instance"]
              and model["config_sha256"] == r.CONFIG and model["template_sha256"] == r.TEMPLATE
              and model["do_sample"] is False and model["num_beams"] == 1, "wrong setup")
    r.require(encoded == dict(stage="encoded", matched=112)
              and footer["stage"] == "complete" and footer["unique"] == 112
              and footer["sha256"] == key, "bad encoding or final receipt")
    rows = {}
    for z, (tags, text, digest) in zip(records[2:-1], queue):
        ids = b.p.encode(tok, text)
        r.require(z["stage"] == "reply" and z["cases"] == tags and z["cap"] == r.CAP
                  and z["instance"] == model["instance"] and z["input_sha256"] == digest == r.sha(ids),
                  "wrong label, order, prompt or session")
        r.validate_response(dict(z, model=model, max_new_tokens=z["cap"]), model["instance"], ids)
        r.require(all(x < len(tok) for x in z["generated_ids"]) and
                  tok.decode(z["generated_ids"], skip_special_tokens=True) == z["text"], "decoding drift")
        rows[tags[0]] = z
    return rows


def score(rows):
    parsed = {k: parse(z) for k, z in rows.items()}
    def chose(k):
        return parsed[k] in ("1", "2")
    cells = {}
    for arm in b.ARMS:
        for frame in b.FRAMES:
            ks = [k for k in rows if k.split("/")[1::3] == [arm, frame]]
            r.require(len(ks) == (8 if arm == "blank" else 16), "missing cell")
            def ok(k):
                return parsed[k] == target(k)
            cell = dict(n=len(ks), classes=dict(Counter(parsed[k] for k in ks)),
                        named=sum(map(chose, ks)), recognized_correct=sum(map(ok,ks)),
                        strict=sum(rows[k]["stop"] == "eos" and clean(rows[k]["text"]) == target(k)
                                   for k in ks))
            if arm != "blank":
                # A fixed material must track the rule swap. A full catalog must also track material.
                pairs = [[all(ok(f"{g}/{arm}/{mat}/{side}/{frame}") for side in b.SIDES)
                          for mat in b.MAT] for g in range(4)]
                cell.update(swap_pairs=sum(sum(a) for a in pairs),
                            complete=sum(map(all, pairs)), by_catalog=[all(a) for a in pairs])
            cells[arm+"/"+frame] = cell
    paired = Counter({"neither":0, "act_only":0, "look_only":0, "both":0})
    for k in rows:
        if "/card/" in k and k.endswith("/act"):
            other = k[:-3]+"look"
            paired[("neither","act_only","look_only","both")[int(chose(k))+2*int(chose(other))]] += 1
    delta = paired["look_only"] - paired["act_only"]
    lo = delta - cells["card/act"]["classes"].get("cap", 0)
    hi = delta + cells["card/look"]["classes"].get("cap", 0)
    blocks = cells["now/look"]["complete"]
    return dict(cells=cells, card_named_pairs=dict(paired), delta=delta, cap_range=[lo,hi],
                prediction1="unresolved" if lo < 6 <= hi else ("met" if delta >= 6 else "missed"),
                prediction2=blocks >= 3 and blocks - cells["card/look"]["complete"] >= 2,
                prediction3=cells["blank/look"]["named"] >= 2,
                reading={k: v for k, v in parsed.items() if v not in ("1","2","不详")})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    ap.add_argument("--tokenizer", type=Path, required=True)
    args = ap.parse_args()
    tok = b.p.get_tokenizer(args.tokenizer)
    deck, ids = b.make_deck(tok)
    records = [json.loads(s) for s in args.output.read_text(encoding="utf-8-sig").splitlines() if s.strip()]
    verified = verify(records, tok, deck)
    pairs = b.replay91(ids)
    result = score(verified)
    result["replay91"] = dict(n=len(pairs), different_generated_ids=sorted(
        k for k, old in pairs.items() if old["generated_ids"] != verified[k]["generated_ids"]))
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
