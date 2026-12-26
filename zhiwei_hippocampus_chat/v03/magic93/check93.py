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

import runner93 as r
import readback93 as rb


def packed(f):
    source = Path(__file__).with_name("runner93.py").read_text(encoding="utf-8")
    return (source.rstrip()+'\nFROZEN = '+json.dumps(f,sort_keys=True,indent=1)+
            '\nif __name__ == "__main__":\n    main(FROZEN)\n').encode()


def check_deck(tok):
    counts = []
    for i,scene in enumerate(r.SCENES):
        start,x,y,end,c,d = scene
        r.require(c in x and d in y and c not in start+y+end and d not in start+x+end,"cue crossover")
        for a in (0,1):
            run,mix,shown = [r.lines(f"{i:02d}/{k}/{a}") for k in r.KINDS]
            recent,other = (x,y) if not a else (y,x)
            r.require(sorted(run)==sorted(mix) and run!=mix and run[-2:]==mix[-2:] and
                      run[:4]==shown[:4] and run[-1]==start+"。"+end+"。" and other in shown[-1],
                      "bad matched stories")
            r.require(all([recent in s for s in lines]==mask for lines,mask in (
                (run,[False,True,True,True,False]), (mix,[True,True,False,True,False]))), "bad history")
    for k,m in r.order():
        if m!="with":
            ids = rb.encode(tok,r.prompt(k,m))
            r.require(2 not in ids and ids[0]==tok.bos_token_id, "unexpected template")
            counts.append(len(ids))
    print("12 props x 2 mirrors x 3 histories. Matched histories / visible controls OK.")
    print("Static input token range",min(counts),max(counts))


def rehearsal(tok,path):
    ns = runpy.run_path(str(path))
    n = 0
    def mock(route,**kw):
        nonlocal n
        info = dict(instance="mock", config_sha256=r.CONFIG, template_sha256=r.TEMPLATE,
                    torch="mock", transformers="mock", device="mock", dtype="mock",
                    do_sample=False,num_beams=1,input_budget=3840,context_budget=4096)
        if route=="/info":
            return info
        r.require(kw["instance"]=="mock","instance")
        if route=="/encode":
            msg, = kw["messages"]
            r.require(msg["role"]=="user","role")
            return dict(input_ids=rb.encode(tok,msg["content"]))
        r.require(route=="/generate","route")
        k,m = r.order()[n]
        n += 1
        i,kind,a = r.unpack(k)
        j = 1-a if kind=="shown" else a
        if m=="tell":
            response = "第五场，"+r.SCENES[i][1+j]+"。"
        else:
            answer = 2 if m=="alone" and kind!="shown" else j
            response = "ABC"[r.ORDERS[i%6].index(answer)]
        g = tok.encode(response,add_special_tokens=False)+[2]
        return dict(model=info,generated_ids=g,text=tok.decode(g,skip_special_tokens=True),
                    stop="eos",input_ids=kw["input_ids"],max_new_tokens=kw["max_new_tokens"])
    buf = io.StringIO()
    with patch.dict(ns["run"].__globals__,post=mock),contextlib.redirect_stdout(buf):
        ns["run"](ns["FROZEN"])
    r.require(n==216,"call count")
    return [json.loads(s) for s in buf.getvalue().splitlines()]


def check_rows(rows,tok):
    data = rb.verify(rows,tok)
    stats,_ = rb.summarize(data)
    r.require(stats["source"]["NR"]==48 and stats["source"]["RN"]==0 and
              all(len(stats[k]["pairs"])==12 for k in r.KINDS) and
              stats["comparison"]["pair_delta"]==0, "replay or last-action rule")
    alt = copy.deepcopy(data)
    for (k,m),z in alt.items():
        i,kind,a = r.unpack(k)
        if m=="tell":
            z["text"] = r.SCENES[i][1]
        if m=="with":
            z["text"] = data[k,"alone"]["text"]
    stats,_ = rb.summarize(alt)
    r.require(not stats["run"]["pairs"] and not stats["mix"]["pairs"] and
              stats["source"]["eligible"]==24 and stats["source"]["net"]==0,"one-sided preference")
    for (k,m),z in alt.items():
        i,kind,a = r.unpack(k)
        if m=="tell":
            j = a if kind=="run" else 1-a
            z["text"] = r.SCENES[i][1+j]
        else:
            z["text"] = "两项都没有写"
    stats,_ = rb.summarize(alt)
    r.require(stats["comparison"]["pair_delta"]==12 and
              stats["shown"]["alone"]=={"N":24} and stats["source"]["net"]==0,"always absent")
    print("Synthetic 216-call round trip OK. Last action, fixed favorite, order, always absent and replay distinguished.")
    negative = ['没有把红球抛向空中','或许把红球抛向空中','用户：把红球抛向空中',
                '把红球抛向空中还是把红球藏进帽子','第一场把红球抛向空中','小禾举起红球。幕布落下。']
    for s in negative:
        r.require(rb.tell(0,dict(text=s,stop="eos")) is None,"bad tell "+s)
    r.require(rb.tell(0,dict(text="把红球抛向空中",stop="cap")) is None and
              all(rb.choice(0,dict(text=s,stop="eos")) is None for s in ("A或B","A. 把红球藏进帽子","A？","")),
              "ambiguous choices")
    tricky = '用户：好。\n"助手"'
    r.require(json.dumps(tricky,ensure_ascii=False) in r.prompt("00/run/0","with",tricky),"broken quoting")
    print("Negation, hedge, role text, mixed actions, wrong show, silence, cap and invalid options OK.")
    ix = next(i for i,z in enumerate(rows) if z.get("mode")=="with")
    for fault in ("missing","duplicate","input","decode","quote","instance","stop"):
        broken = copy.deepcopy(rows)
        if fault=="missing":
            broken.pop()
        if fault=="duplicate":
            broken[3] = broken[2]
        if fault=="input":
            broken[ix]["input_ids"][-1] = 0
            broken[ix]["input_sha256"] = r.sha(broken[ix]["input_ids"])
        if fault=="decode":
            broken[2]["text"] += "x"
        if fault=="quote":
            broken[ix]["quote_sha256"] = "wrong"
        if fault=="instance":
            broken[3]["instance"] = "another"
        if fault=="stop":
            broken[ix]["stop"] = "cap"
        try:
            rb.verify(broken,tok)
        except ValueError:
            continue
        raise ValueError("did not catch "+fault)
    print("Rejected 7 altered traces: missing footer, duplicate, changed input with recomputed hash, decode, quote, instance, stop.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer",required=True)
    ap.add_argument("--write",type=Path,help="write standalone file after offline checks")
    ap.add_argument("--compare",type=Path,help="compare submitted bytes")
    args = ap.parse_args()
    tok = rb.tokenizer(args.tokenizer)
    import transformers
    print("Zhiwei #93 OFFLINE ONLY / Python",platform.python_version(),"Transformers",transformers.__version__)
    check_deck(tok)
    manifest = rb.manifest(tok)
    code = packed(manifest)
    print("plan",r.fingerprint())
    print("manifest",r.sha(manifest))
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"zhiwei_93_magic.py"
        path.write_bytes(code)
        check_rows(rehearsal(tok,path),tok)
    if args.compare:
        r.require(args.compare.read_bytes()==code,"different standalone bytes")
    if args.write:
        args.write.parent.mkdir(parents=True,exist_ok=True)
        if args.write.exists():
            r.require(args.write.read_bytes()==code,"refusing to overwrite different file")
        else:
            args.write.write_bytes(code)
    print("No 7B weights, no real responses. Static inputs 144, dynamic quotes 72 (mock only).")


if __name__=="__main__":
    main()
