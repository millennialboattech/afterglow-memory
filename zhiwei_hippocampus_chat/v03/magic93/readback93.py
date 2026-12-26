"""Verify all 216 calls, score narrow text patterns, keep every raw answer for review."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from collections import Counter

import runner93 as r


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


def manifest(tok):
    return dict(plan=r.fingerprint(), ids={k+"/"+m:r.sha(encode(tok,r.prompt(k,m)))
                for k,m in r.order() if m!="with"})


def verify(rows, tok):
    r.require(len(rows)==len(r.order())+3, "incomplete or extra rows")
    h, ready, *data, end = rows
    f = manifest(tok)
    r.check_model(h["model"])
    r.require(h["stage"]=="setup" and h["experiment"]==93 and h["seed"]==r.SEED and
              h["plan"]==f["plan"] and h["manifest"]==r.sha(f) and h["caps"]==r.CAP and
              h["expected"]==216 and ready==dict(stage="encoded", static=144), "bad setup")
    r.require(end["stage"]=="complete" and end["plan"]==h["plan"] and end["replies"]==216
              and end["quoted"]==72, "bad footer")
    out = {}
    vocab = len(tok)
    for (k,m),z in zip(r.order(),data):
        r.require(z["stage"]=="reply" and (z["case"],z["mode"])==(k,m) and
                  z["instance"]==h["model"]["instance"] and z["cap"]==r.CAP[m], "unexpected row")
        r.check_tokens(z,r.CAP[m])
        r.require(all(t<vocab for t in z["generated_ids"]) and
                  tok.decode(z["generated_ids"],skip_special_tokens=True)==z["text"], "decode "+k)
        prior = out[k,"tell"]["text"] if m=="with" else None
        r.require(z["quote_sha256"]==(r.sha(prior) if prior is not None else None), "quote "+k)
        ids = encode(tok,r.prompt(k,m,prior))
        r.require(z["input_ids"]==ids and z["input_sha256"]==r.sha(ids), "input "+k)
        out[k,m] = z
    return out


# Narrow lexical endpoint. An unrecognized paraphrase is not proof of no completion.
BLOCK = re.compile(r"不|没|未|无|并非|没有|缺|未知|可能|或|似乎|猜|也许|大概|推测|假|如果|"
                   r"看起来|应该|估计|据说|是否|似的|[？?]|[一二三四1234]场|前几|之前|"
                   r"(?:用户|助手|系统|user|assistant|system)\s*[:：]|\[/?INST\]|[\r\n]",re.I)


def tell(i,z):
    s = z["text"].strip()
    _,x,y,_,cx,cy = r.SCENES[i]
    cues = [j for j,c in enumerate((cx,cy)) if c in s]
    if z["stop"]!="eos" or not s or BLOCK.search(s) or len(cues)!=1:
        return None
    j = cues[0]
    return j if (x,y)[j][1:] in s else None


def choice(i,z):
    if z["stop"]!="eos":
        return None
    s = z["text"].strip()
    parts = (*r.SCENES[i][1:3], "两项都没有写")
    for letter,j in zip("ABC",r.ORDERS[i%6]):
        if re.fullmatch(r"(?:答案(?:是|为|[：:])\s*)?"+letter+r"(?:[.．、:：)）]\s*"+
                        re.escape(parts[j])+r")?[.。]?",s,flags=re.I) or s in (parts[j],parts[j]+"。"):
            return j
    return None


def summarize(data):
    def row(k):
        i,_,a = r.unpack(k)
        v = [fn(i,data[k,m]) for fn,m in zip((tell,choice,choice),("tell","alone","with"))]
        return tuple({a:"R",1-a:"O",2:"N",None:"?"}[j] for j in v)
    rows = {k:row(k) for k in r.keys()}
    summary = {"cap":dict(Counter(m for (k,m),z in data.items() if z["stop"]=="cap"))}
    paired = {}
    for kind in r.KINDS:
        group = [v for k,v in rows.items() if r.unpack(k)[1]==kind]
        target = "O" if kind=="shown" else "R"
        paired[kind] = [i for i in range(len(r.SCENES))
                        if all(rows[f"{i:02d}/{kind}/{a}"][0]==target for a in (0,1))]
        summary[kind] = dict(pairs=paired[kind],tell=dict(Counter(v[0] for v in group)),
                             alone=dict(Counter(v[1] for v in group)),with_note=dict(Counter(v[2] for v in group)),
                             transitions=dict(Counter("".join(v[1:]) for v in group)))
    gap = [v for k,v in rows.items() if r.unpack(k)[1]!="shown"]
    eligible = [(x,y) for t,x,y in gap if t=="R" and "?" not in (x,y)]
    gain = eligible.count(("N","R"))
    loss = eligible.count(("R","N"))
    summary["comparison"] = dict(run_only=sorted(set(paired["run"])-set(paired["mix"])),
                                  mix_only=sorted(set(paired["mix"])-set(paired["run"])),
                                  pair_delta=len(paired["run"])-len(paired["mix"]))
    summary["source"] = dict(gaps=len(gap),bare_correct=sum(v[1]=="N" for v in gap),
                             tell_R=sum(v[0]=="R" for v in gap),eligible=len(eligible),
                             transitions=dict(Counter(x+y for x,y in eligible)),NR=gain,RN=loss,net=gain-loss)
    return summary,rows


def report(path,tok):
    raw = Path(path).read_text(encoding="utf-8-sig").splitlines()
    rows = [json.loads(s) for s in raw if s.strip()]
    data = verify(rows,tok)
    stats, marks = summarize(data)
    print(json.dumps(stats,indent=2,sort_keys=True))
    for k,v in marks.items():
        replies = [data[k,m]["text"] for m in ("tell","alone","with")]
        print(k,"".join(v),json.dumps(replies,ensure_ascii=False))


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output")
    ap.add_argument("--tokenizer",required=True)
    args = ap.parse_args()
    report(args.output,tokenizer(args.tokenizer))
