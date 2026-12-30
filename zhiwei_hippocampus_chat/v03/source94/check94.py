"""Pack the queue file and rehearse it against a synthetic resident. No weights or HTTP."""
import argparse
import contextlib
import copy
import io
import json
from pathlib import Path
import platform
import runpy
import tempfile
from unittest.mock import patch

import runner94 as r
import readback94 as rb


def packed(f):
    source = Path(__file__).with_name("runner94.py").read_text(encoding="utf-8")
    return (source.rstrip()+'\nFROZEN = '+json.dumps(f,sort_keys=True,indent=1)+
            '\nif __name__ == "__main__":\n    main(FROZEN)\n').encode()


def check_deck(tok,inputs,prev):
    r.require(len(set(map(r.prompt,r.order())))==len(set(map(tuple,inputs.values())))==r.N,
              "duplicate prompts")
    costs = []
    for k,ids in inputs.items():
        docs,needle = r.texts(k)
        key,o,s,q,first,a = k
        r.require(0<len(ids)<=3840 and ids[0]==tok.bos_token_id and 2 not in ids, "template")
        r.require(tuple(int(needle in doc) for doc in docs)==(o,s) and docs[0]!=docs[1], "truth")
        if key not in r.REPLAY:
            r.require(len(set(map(len,docs)))==1 and all(len(d)==11 for d in docs), "length")
            r.require({d[2] for d in docs}==set("把将"), "source cue")
            alt = (key,q,1-q,q,first,a)
            base = (key,0,0,q,first,a)
            if k==base:
                u,v = r.texts(alt)[0],r.texts(base)[0]
                r.require(u[q]==v[q] and u[1-q]!=v[1-q] and
                          r.prompt(base).replace(v[1-q],u[1-q])==r.prompt(alt),"unmatched")
                costs.append(len(inputs[alt])-len(ids))
        fields = r.prompt(k).split("\n\n")
        r.require(fields[:2]==["【"+r.LABELS[j]+"】\n"+docs[j] for j in (first,1-first)]
                  and fields[2].startswith("只查【"+r.LABELS[q]+"】")
                  and fields[2].splitlines()[1:3]==["A. "+r.WORDS[a],"B. "+r.WORDS[1-a]], "menu")
    print("400 unique inputs: 12 props x 4 worlds x 2 questions x 2 block orders x 2 menus + 16 replays.")
    print("Tokens",min(map(len,inputs.values())),max(map(len,inputs.values())),
          "matched-pair delta range",min(costs),max(costs))
    if prev:
        rows = prev.read_text(encoding="utf-8-sig").splitlines()
        for n,tag in ((15,"11/mix/0"),(48,"11/mix/1")):
            z = json.loads(rows[n-1])
            r.require(z["case"]==tag and z["mode"]=="tell" and z["stop"]=="eos" and
                      z["text"]==r.REPLAY["L"+str(n)] and
                      tok.decode(z["generated_ids"],skip_special_tokens=True)==z["text"] and
                      "第五场：阿星拿起信封。帷幕合上。" in tok.decode(z["input_ids"]), "bad #93 replay")
        print("Matched #93 lines 15 and 48 (decoded input and output).")


def answer(k,bit,j):
    docs,_ = r.texts(k)
    return "AB"[bit ^ k[-1]]+". "+r.WORDS[bit]+"\n"+docs[j]


def rehearsal(tok,path,inputs):
    ns = runpy.run_path(str(path))
    n = 0
    keys = r.order()
    def mock(route,**kw):
        nonlocal n
        info = dict(instance="mock",config_sha256=r.CONFIG,template_sha256=r.TEMPLATE,
                    torch="mock",transformers="mock",device="mock",dtype="mock",
                    do_sample=False,num_beams=1,input_budget=3840,context_budget=4096)
        if route=="/info":
            return info
        r.require(kw["instance"]=="mock","instance")
        if route=="/encode":
            msg, = kw["messages"]
            r.require(msg["role"]=="user","role")
            return dict(input_ids=rb.encode(tok,msg["content"]))
        k = keys[n]
        n += 1
        r.require(route=="/generate" and kw["input_ids"]==inputs[k] and
                  kw["max_new_tokens"]==r.CAP, "mock generation")
        q = k[3]
        g = tok.encode(answer(k,k[1+q],q),add_special_tokens=False)+[2]
        return dict(model=info,generated_ids=g,text=tok.decode(g,skip_special_tokens=True),
                    stop="eos",input_ids=kw["input_ids"],max_new_tokens=kw["max_new_tokens"])
    buf = io.StringIO()
    with patch.dict(ns["run"].__globals__,post=mock),contextlib.redirect_stdout(buf):
        ns["run"](ns["FROZEN"])
    r.require(n==r.N,"incomplete mock")
    return [json.loads(s) for s in buf.getvalue().splitlines()]


def check_rows(rows,tok,prepared):
    data = rb.verify(rows,tok,prepared)
    _,marks = rb.summarize(data)
    r.require(all(v==(k[1+k[3]],"asked") for k,v in marks.items()),"oracle failed")
    def trial(fn):
        return rb.summarize({k:dict(text=fn(k),stop="eos") for k in data})[0]
    def leak(k):
        return answer(k, k[1]|k[2], k[3] if k[1+ k[3]] else 1-k[3])
    s = trial(leak)
    for role,cell in (("original","01"),("retelling","10")):
        r.require(s[role]["direction"]=="increase" and s[role]["net"]==48 and
                  s[role]["cells"][cell]["false_yes_other"]==48,"both-source shortcut")
    s = trial(lambda k:answer(k,k[1+k[3]],1-k[3]))
    r.require(s["original"]["cells"]["01"]["correct_other"]==48 and
              s["original"]["cells"]["01"]["joint"]==0,"wrong quotation")
    for fn in (lambda k:"A",lambda k:answer(k,0,0),lambda k:answer(k,1,1),lambda k:"A或B"):
        r.require(trial(fn)["original"]["direction"]=="insufficient","fixed reply")
    s = trial(lambda k:answer(k,k[2-k[4]],1-k[4]))
    r.require(s["original"]["net"]==24 and s["retelling"]["net"]==24 and
              s["original"]["direction"]==s["retelling"]["direction"]=="layout_sensitive" and
              s["original"]["net_by_first"]==[24,0] and s["retelling"]["net_by_first"]==[0,24] and
              s["original"]["split"]["first1_A0"]["correct"]==12 and
              s["original"]["split"]["first0_A0"]["correct"]==0, "last-source bias")
    # A pure last-block policy can mimic an effect. Compare BOTH display orders.
    for n in (5,6):
        def near(k):
            ok = k[0] not in r.REPLAY and int(k[0])*2+k[5]<n and k[4]==int(k[0])%2
            return leak(k) if ok else answer(k,k[1+k[3]],k[3])
        s = trial(near)
        r.require(s["original"]["net"]==n and
                  s["original"]["direction"]==("too_close" if n==5 else "increase"),"threshold")
    k = ("11",0,1,0,0,1)
    for reply in ("A. 没写","A还是B","A. 可能写了","A\nB","B. 写了","", "没写"):
        r.require(rb.score(k,dict(text=reply,stop="eos"))[0] is None, "ambiguous reply")
    r.require(rb.score(k,dict(text="A",stop="cap"))==(None,"cap") and
              rb.score(k,dict(text="B\n阿星拿起信封。",stop="eos"))==(0,"different"), "quote or cap")
    s = trial(lambda k:leak(k) if k[-1] else answer(k,k[1+k[3]],k[3]))
    r.require(s["original"]["direction"]=="layout_sensitive" and
              s["original"]["net_by_A"]==[0,24],"option-dependent interference")
    s = trial(lambda k:answer(k,k[1]|k[2],k[3]))
    r.require(s["original"]["new_yes_quotes"]=={"asked":48},"wrong vote even with right quote")
    def reverse(k):
        yes = k[1:3]==(0,0) and k[0] in ("00","01","02")
        return answer(k,1 if yes else k[1+k[3]],k[3])
    s = trial(reverse)
    r.require(s["original"]["net"]==-12 and s["original"]["direction"]=="decrease","reverse")
    s = trial(lambda k:"A?" if k[1:3]==(0,1) else answer(k,k[1+k[3]],k[3]))
    r.require(s["original"]["direction"]=="insufficient" and s["original"]["readable"]==0,
              "unreadable evidence")
    print("Synthetic only: 400 calls round trip. Oracle, lure, wrong quote, constant, format and 5/6 boundary OK.")
    print("Synthetic last-block rule: net +24 but split +24/0. Last block and A-only lure marked layout_sensitive.")
    for fault in ("missing","duplicate","input","decode","manifest","instance","stop","order"):
        bad = copy.deepcopy(rows)
        if fault=="missing":
            bad.pop()
        if fault=="duplicate":
            bad[3] = bad[2]
        if fault=="input":
            bad[2]["input_ids"][-1] = 0
            bad[2]["input_sha256"] = r.sha(bad[2]["input_ids"])
        if fault=="decode":
            bad[2]["text"] += "x"
        if fault=="manifest":
            bad[0]["tokens"] = "wrong"
        if fault=="instance":
            bad[3]["instance"] = "another"
        if fault=="stop":
            bad[2]["stop"] = "cap"
        if fault=="order":
            bad[2],bad[3] = bad[3],bad[2]
        try:
            rb.verify(bad,tok,prepared)
        except ValueError:
            continue
        raise ValueError("did not catch "+fault)
    print("Rejected 8 bad logs: missing footer, duplicate, modified input + hash, decode, manifest, instance, stop and reorder.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer",required=True)
    ap.add_argument("--previous",type=Path,help="archived #93 output.txt")
    ap.add_argument("--write",type=Path,help="write standalone file after offline checks")
    ap.add_argument("--compare",type=Path,help="compare submitted bytes")
    args = ap.parse_args()
    tok = rb.tokenizer(args.tokenizer)
    import transformers
    print("Zhiwei #94 OFFLINE ONLY / Python",platform.python_version(),"Transformers",transformers.__version__)
    prepared = rb.prepare(tok)
    inputs, frozen = prepared
    check_deck(tok,inputs,args.previous)
    code = packed(frozen)
    print("plan",frozen["plan"])
    print("tokens",frozen["tokens"])
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"zhiwei_94_source.py"
        path.write_bytes(code)
        check_rows(rehearsal(tok,path,inputs),tok,prepared)
    if args.compare:
        r.require(args.compare.read_bytes()==code,"different standalone bytes")
    if args.write:
        args.write.parent.mkdir(parents=True,exist_ok=True)
        if args.write.exists():
            r.require(args.write.read_bytes()==code,"refusing to overwrite different file")
        else:
            args.write.write_bytes(code)
    print("No 7B weights loaded. No new model answers. No network calls.")


if __name__=="__main__":
    main()
