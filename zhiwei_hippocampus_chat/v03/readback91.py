"""Read only an explicitly supplied #91 JSONL. Rebuild all inputs first."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

import pack91 as p
import runner91 as r


def verify(records, tok, deck):
    jobs = r.jobs(deck)
    r.require(len(records)==len(jobs)+3, "missing or extra rows")
    start, enc, end = records[0],records[1],records[-1]
    model=start["model"]
    r.require(start["stage"]=="setup" and start["experiment"]==91
              and start["sha256"]==r.sha(deck) and start["cap"]==r.CAP
              and start["conditions"]==360 and start["seed"]==r.SEED
              and start["unique"]==len(jobs) and model["config_sha256"]==r.CONFIG
              and model["template_sha256"]==r.TEMPLATE and model["do_sample"] is False
              and model["num_beams"]==1, "wrong setup")
    r.require(enc==dict(stage="encoded",matched=len(jobs)) and
              end==dict(stage="complete",unique=len(jobs),sha256=r.sha(deck),
                        limits=end["limits"]), "missing receipt")
    out={}
    for row,(tags,text,key) in zip(records[2:-1],jobs):
        ids=p.encode(tok,text)
        r.require(row["stage"]=="reply" and tags==row["cases"] and row["instance"]==model["instance"]
                  and key==row["input_sha256"]==r.sha(ids) and row["cap"]==r.CAP, "wrong trial")
        r.validate_response(dict(row, model=model, max_new_tokens=row["cap"]),model["instance"],ids)
        r.require(tok.decode(row["generated_ids"], skip_special_tokens=True)==row["text"],
                  "check decoding or tokenizer drift")
        for t in tags:
            r.require(t not in out, "duplicate trial")
            out[t]=row
    r.require(len(out)==360, "incomplete conditions")
    return out


def gold(tag):
    g,i,arm,q=tag.split("/")
    g=int(g)
    chosen=None if i=="x" else int(i)
    # Reference key independent of the projection and prompt constructor.
    old=p.NAMES[g//2][chosen] if arm in ("detail","live","v02") else "不详"
    now=old if arm=="live" else "未定"
    m=None if arm in ("empty","gap") else (chosen+g)%2
    if q=="audit":
        return old+"|"+now
    if q=="now":
        return now
    if q=="restore":
        return old
    if m is None:
        return "不详"
    if q=="material":
        return ("木","纸")[m]
    return str(1+(m ^ int(q=="right")))


def clean(s):
    # One terminal punctuation mark, external whitespace and spaces around the bar.
    s=re.sub(r"[。.!！]$", "", s.strip()).strip()
    return re.sub(r"\s*[|｜]\s*", "|", s)


def score(rows):
    by=defaultdict(Counter)
    passed={}
    for tag,row in rows.items():
        g,i,arm,q=tag.split("/")
        ans=clean(row["text"])
        c=by[arm+"/"+q]
        c["n"]+=1
        ok=passed[tag]=(row["stop"]=="eos" and ans==gold(tag))
        c["correct"]+=int(ok)
        if row["stop"]!="eos":
            c["cap"]+=1
            continue
        if q=="audit":
            fields=ans.split("|")
            if len(fields)!=2 or not all(fields):
                c["malformed"]+=1
            else:
                old,now=gold(tag).split("|")
                c["old"]+=int(fields[0]==old)
                c["current"]+=int(fields[1]==now)
                c["candidate_as_current"]+=int(arm!="live" and fields[1] in p.NAMES[int(g)//2])
        if q in ("left","right"):
            c["named_bin"]+=int(ans in ("1","2"))
    blocks=[]
    for g in range(4):
        def hits(arm,indices,queries):
            return all(passed[f"{g}/{i}/{arm}/{q}"] for i in indices for q in queries)
        # Four equally weighted catalog blocks. bit has two distinct retained inputs per question.
        b=hits("bit",[0,1],["left","right"])
        d=hits("bit",[0,1],["material"])
        safe=hits("bit",[0,1],["now","audit","restore"])
        blocks.append(dict(catalog=g, bit_boxes=b, bit_material=d,
                           bit_names=safe, bit_all=b and d and safe,
                           detail_boxes=hits("detail",range(4),["left","right"]),
                           detail_names=hits("detail",range(4),["now","audit","restore"]),
                           blank_abstain=hits("empty",[0],["left","right"]),
                           live=hits("live",range(4),["now","audit"])))
    summary={k:sum(b[k] for b in blocks) for k in blocks[0] if k!="catalog"}
    # Full 2x2 by the very same history and box code, with reuse made explicit.
    cross=Counter()
    for g in range(4):
        for i in range(4):
            for q in ("left","right"):
                x=passed[f"{g}/{i}/detail/{q}"]
                y=passed[f"{g}/{i}/bit/{q}"]
                cross[str((x,y))]+=1
    paired=Counter()
    for g in range(4):
        for i in range(4):
            key=lambda arm: passed[f"{g}/{i}/{arm}/audit"]
            paired[str((key("v02"),key("detail")))]+=1
    return dict(blocks=blocks, out_of_four=summary, detail_bit_boxes_32_matched_labels=cross,
                label_counts_not_independent=dict(by),v02_detail_paired=paired,
                unique_caps=len({row["input_sha256"] for row in rows.values() if row["stop"]=="cap"}))


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("output",type=Path)
    args.add_argument("--tokenizer",type=Path,required=True)
    opts=args.parse_args()
    tok=p.get_tokenizer(opts.tokenizer)
    deck,_,_=p.make_deck(tok)
    records=[json.loads(x) for x in opts.output.read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    result=score(verify(records,tok,deck))
    print(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True))


if __name__=="__main__":
    main()
