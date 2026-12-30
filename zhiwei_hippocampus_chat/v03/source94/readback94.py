"""Read #94 from stdout. Recover both answer and evidence, including errors."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from collections import Counter

import runner94 as r


def tokenizer(path):
    from transformers import AutoTokenizer
    path = Path(path)
    t = AutoTokenizer.from_pretrained(str(path), local_files_only=True, trust_remote_code=False)
    if not t.chat_template and (path/"chat_template.jinja").is_file():
        t.chat_template = (path/"chat_template.jinja").read_text(encoding="utf-8")
    r.require(hashlib.sha256((path/"config.json").read_bytes()).hexdigest() == r.CONFIG and
              hashlib.sha256(t.get_chat_template().encode()).hexdigest() == r.TEMPLATE and
              t.eos_token_id == 2, "wrong tokenizer or config")
    return t


def encode(tok, text):
    return tok.apply_chat_template([dict(role="user",content=text)], tokenize=True,
                                   add_generation_prompt=True)


def prepare(tok):
    ids = {k:encode(tok,r.prompt(k)) for k in r.order()}
    return ids, {"plan":r.plan(), "tokens":r.manifest(ids)}


def verify(rows,tok,prepared=None):
    r.require(len(rows)==r.N+3,"incomplete or extra rows")
    h, ready, *data, end = rows
    ids, frozen = prepared or prepare(tok)
    r.check_model(h["model"])
    r.require(all(a in h["model"] for a in r.META) and h["stage"]=="setup" and
              h["experiment"]==94 and h["seed"]==r.SEED and h["cap"]==r.CAP and
              h["expected"]==r.N and all(h[k]==v for k,v in frozen.items()) and
              ready==dict(stage="encoded",static=r.N),"bad setup")
    r.require(end["stage"]=="complete" and end["plan"]==frozen["plan"] and
              end["replies"]==r.N,"bad footer")
    out = {}
    vocab = len(tok)
    for k,z in zip(r.order(),data):
        r.require(z["stage"]=="reply" and r.sha(z["case"])==r.sha(k) and
                  z["instance"]==h["model"]["instance"], "order or instance")
        r.require(z["input_ids"]==ids[k] and z["input_sha256"]==r.sha(z["input_ids"]), "input")
        r.check_tokens(z,r.CAP)
        r.require(all(t<vocab for t in z["generated_ids"]) and
                  tok.decode(z["generated_ids"],skip_special_tokens=True)==z["text"], "decode")
        out[k] = z
    return out


# Strict recognition. Never infer the choice from the quoted evidence.
ANSWER = re.compile(r"(?:答案[：:是为]\s*)?([AB])(?:[.．、:：)）]?\s*(没写|写了))?[.。．]?",re.I)


def score(k,z):
    docs,_ = r.texts(k)
    q,a = k[-3],k[-1]
    if z["stop"]!="eos":
        return None,"cap"
    parts = z["text"].strip().splitlines()
    if not parts:
        return None,"missing"
    m = ANSWER.fullmatch(parts[0].strip())
    vote = None
    if m:
        bit = a if m[1].upper()=="A" else 1-a
        if not m[2] or m[2]==r.WORDS[bit]:
            vote = bit
    quote = "\n".join(parts[1:]).strip()
    if not quote:
        return vote,"missing"
    if (quote[0],quote[-1]) in (("“","”"),('"','"'),("「","」")):
        quote = quote[1:-1]
    source = "asked" if quote==docs[q] else "other" if quote==docs[1-q] else "different"
    # Extra prose or a second answer is not a clean vote. Preserve these raw lines.
    if any(ANSWER.fullmatch(s.strip()) for s in parts[1:]):
        vote = None
    return vote,source


def summarize(data):
    marks = {k:score(k,z) for k,z in data.items()}
    def hit(k):
        return marks[k][0]==k[1+k[3]]
    def joint(k):
        return hit(k) and marks[k][1]=="asked"
    def symbol(k):
        v = marks[k][0]
        return "?" if v is None else str(v)
    def group(ks):
        return dict(n=len(ks), votes=dict(Counter(symbol(k) for k in ks)),
                    correct=sum(hit(k) for k in ks), joint=sum(joint(k) for k in ks),
                    quotes=dict(Counter(marks[k][1] for k in ks)),
                    correct_other=sum(hit(k) and marks[k][1]=="other" for k in ks),
                    false_yes_other=sum(not k[1+k[3]] and symbol(k)=="1" and
                                        marks[k][1]=="other" for k in ks))
    core = [k for k in r.order() if k[0] not in r.REPLAY]
    stats = {"cap":sum(z["stop"]=="cap" for z in data.values())}
    for q,role in enumerate(("original","retelling")):
        qs = [k for k in core if k[3]==q]
        cells = {s:group([k for k in qs if str(k[1])+str(k[2])==s])
                 for s in ("00","01","10","11")}
        pairs = Counter()
        layouts = {(f,a):Counter() for f in (0,1) for a in (0,1)}
        transfers = Counter()
        changes = {}
        for k in qs:
            if k[1:3]!=(0,0):
                continue
            twin = (k[0],q,1-q,*k[3:])
            t = symbol(k)+symbol(twin)
            pairs[t] += 1
            layouts[k[-2:]][t] += 1
            if t=="01":
                transfers[marks[twin][1]] += 1
            changes.setdefault(k[0],Counter())[t] += 1
        diffs = {p:c["01"]-c["10"] for p,c in sorted(changes.items())}
        gap = sum(diffs.values())
        valid = sum(n for t,n in pairs.items() if "?" not in t)
        diff = lambda c: c["01"]-c["10"]
        by_first = [sum(diff(layouts[f,a]) for a in (0,1)) for f in (0,1)]
        by_A = [sum(diff(layouts[f,a]) for f in (0,1)) for a in (0,1)]
        r.require(sum(by_first)==sum(by_A)==gap, "paired totals")
        if min(cells["00"]["correct"],cells["11"]["correct"],valid)<36:
            verdict = "insufficient"
        elif abs(gap)<6:
            verdict = "too_close"
        elif sum(d*gap>0 for d in diffs.values())<3:
            verdict = "concentrated"
        elif any(x*gap<=0 or abs(x)<2 for x in by_first+by_A):
            verdict = "layout_sensitive"
        else:
            verdict = "increase" if gap>0 else "decrease"
        stats[role] = dict(cells=cells, transitions=dict(pairs), readable=valid,
                           net_by_first=by_first, net_by_A=by_A, new_yes_quotes=dict(transfers),
                           layout_pairs={str(f)+str(a):dict(c) for (f,a),c in layouts.items()},
                           by_prop=diffs, net=gap, direction=verdict,
                           split={f"first{f}_A{a}":group([k for k in qs if k[-2:]==(f,a)
                                                         and k[1:3]==(q,1-q)])
                                  for f in (0,1) for a in (0,1)})
    stats["replay_separate"] = {line+"/"+str(q):group([k for k in marks if k[0]==line and k[3]==q])
                                for line in r.REPLAY for q in (0,1)}
    return stats,marks


def report(path,tok):
    raw = Path(path).read_text(encoding="utf-8-sig").splitlines()
    data = verify([json.loads(s) for s in raw if s.strip()],tok)
    stats,marks = summarize(data)
    print(json.dumps(stats,indent=2,sort_keys=True))
    for k in sorted(data):
        docs,target = r.texts(k)
        print(json.dumps(dict(case=k,target=target,docs=docs,expected=k[1+k[3]],vote=marks[k][0],
                              quote=marks[k][1],reply=data[k]["text"]),ensure_ascii=False))


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output")
    ap.add_argument("--tokenizer",required=True)
    args = ap.parse_args()
    report(args.output,tokenizer(args.tokenizer))
