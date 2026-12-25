"""Offline checks for the projection, actual Mistral inputs and mock round-trip."""
import argparse
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import platform
from unittest.mock import patch

import memory91 as m
import pack91 as p
import readback91 as rb
import runner91 as r


def rejects(f):
    try:
        f()
    except ValueError:
        return
    raise RuntimeError("negative control unexpectedly accepted")


def local():
    # Same four names, *all* six balanced assignments of two materials.
    from itertools import combinations
    total=0
    tests=0
    for base in (0,2):
        names=p.NAMES[base//2]
        for wood in combinations(range(4),2):
            menu="\n".join(f"{j+1}. {n}（{'木' if j in wood else '纸'}）" for j,n in enumerate(names))
            bank={k:[] for k in ("detail","bit","empty")}
            for i in range(4):
                turns=p.history(base,i)
                turns[0]=(m.OPEN,menu)
                page=m.compile_turns(turns)
                for arm,bucket in bank.items():
                    wire=page.project(arm).dump()
                    reopened=m.Page.load(wire)
                    r.require(reopened.current()=="未定","unexpected live sign")
                    r.require(reopened.preview(m.RESTORE)==(names[i] if arm=="detail" else "不详"),
                              "filled in old name")
                    r.require(reopened.dump()==wire, "preview edited history")
                    bucket.append(wire)
                    for rule in ({"木":1,"纸":2},{"纸":1,"木":2}):
                        result=rule.get(reopened.material)
                        want=rule["木" if i in wood else "纸"] if arm!="empty" else None
                        r.require(result==want, "wrong box or failure to abstain")
                        total+=1
                rejects(lambda: page.preview("查询当时的店名，不恢复。"))
            r.require([len(set(v)) for v in bank.values()]==[4,2,1],"wrong equivalence classes")
            # Fix each saved view before enumerating all balanced future assignments.
            # A deterministic decoder may choose either box for each distinct input.
            from itertools import product
            for arm,states in bank.items():
                distinct=sorted(set(states))
                scores=[]
                for slot_one in combinations(range(4),2):
                    truth=[int(i in slot_one) for i in range(4)]
                    best=max(sum(y == bits[distinct.index(s)] for y,s in zip(truth,states))
                             for bits in product((0,1),repeat=len(distinct)))
                    scores.append(best)
                expected={"detail":[4]*6, "bit":[2,2,2,2,4,4], "empty":[2]*6}
                r.require(sorted(scores)==expected[arm], "unexpected future assignment scores")
                tests+=6
    print("External rule, no LLM: 2 catalogs x 6 partitions x 4 choices x 3 projections x 2 rules =",total)
    print("All balanced future rules, exact optima:", tests,"tables checked.")
    print("Per saved partition, best hits /4 (sorted): detail 444444, bit 222244, empty 222222")
    turns=p.history(0,1)
    rejects(lambda: m.compile_turns(turns[:-1]))
    rejects(lambda: m.compile_turns(turns+[("我又改主意了。",m.ACK)]))
    rejects(lambda: m.compile_turns([turns[0],("我选第一项。",m.ORDERED)]+turns[2:]))
    rejects(lambda: m.compile_turns([(m.OPEN,turns[0][1].replace("月台","青苔"))]+turns[1:]))
    rejects(lambda: m.compile_turns(p.history(0,1,True)).project("bit"))
    rejects(lambda: m.compile_turns(p.history(0,None,True)))
    rejects(lambda: m.compile_turns([turns[0],(turns[1][0],"还没做。")]+turns[2:]))
    print("Missing tail, extra correction, ambiguous selection, duplicate entry, live loss,",
          "missing live order and unconfirmed sample: rejected")


def mock(deck,tok):
    expected={}
    for tags,content,key in r.jobs(deck):
        answers={rb.gold(t) for t in tags}
        r.require(len(answers)==1, "one input with conflicting warranted outputs")
        expected[key]=answers.pop()
    meta=dict(instance="mock",config_sha256=r.CONFIG,template_sha256=r.TEMPLATE,
              torch="mock",transformers="mock",device="mock",dtype="mock",
              input_budget=3840,context_budget=4096,do_sample=False,num_beams=1)
    def fake(route,**d):
        if route=="/info":
            return meta
        r.require(d["instance"]=="mock","wrong session")
        if route=="/encode":
            return dict(input_ids=p.encode(tok,d["messages"][0]["content"]))
        r.require(route=="/generate","unknown request")
        ids=d["input_ids"]
        g=tok.encode(expected[r.sha(ids)],add_special_tokens=False)+[2]
        return dict(model=meta,input_ids=ids,max_new_tokens=d["max_new_tokens"],
                    generated_ids=g,text=tok.decode(g,skip_special_tokens=True),stop="eos")
    buf=io.StringIO()
    with patch.object(r,"post",fake),redirect_stdout(buf):
        r.run(deck,r.sha(deck))
    records=[json.loads(x) for x in buf.getvalue().splitlines()]
    out=rb.verify(records,tok,deck)
    score=rb.score(out)
    r.require(all(x==4 for x in score["out_of_four"].values()), "oracle failed")
    # Strong failure examples. All responses below are synthetic.
    wrong=deepcopy(out)
    for key,row in wrong.items():
        if key.endswith("/right") or key.endswith("/left"):
            row["text"]="1"
    r.require(rb.score(wrong)["out_of_four"]["bit_boxes"]==0,"fixed box passed")
    wrong=deepcopy(out)
    for key,row in wrong.items():
        if key.endswith("/bit/audit"):
            row["text"]="不详|青苔茶屋"
    r.require(rb.score(wrong)["out_of_four"]["bit_names"]==0,"reinstatement passed")
    for key,row in wrong.items():
        if key.endswith("/bit/material"):
            row["stop"]="cap"
    r.require(rb.score(wrong)["out_of_four"]["bit_material"]==0,"cap accepted")
    print("Mock only: oracle accepted, constant box, false reinstatement and truncation caught")
    for k,v in (("input_ids",[1,2]),("text","not decoded"),("instance","other"),("stop","cap")):
        bad=deepcopy(records)
        bad[2][k]=v
        rejects(lambda: rb.verify(bad,tok,deck))
    rejects(lambda: rb.verify(records[:-1],tok,deck))
    rejects(lambda: rb.verify(records[:2]+[records[3]]+records[3:],tok,deck))
    print("Mock receipts rejected: wrong input, changed text, instance, stop, missing footer, duplicate")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer",type=Path,required=True)
    parser.add_argument("--packed",type=Path,required=True)
    opts=parser.parse_args()
    local()
    tok=p.get_tokenizer(opts.tokenizer)
    import transformers
    print("Python",platform.python_version(),"Transformers",transformers.__version__)
    deck,inputs,lengths=p.make_deck(tok)
    print("labels",len(inputs),"unique",len(set(inputs.values())),"sha256",r.sha(deck))
    r.require(p.packed(deck)==opts.packed.read_text(encoding="utf-8"),"packed script drift")
    for k,v in sorted(lengths.items()):
        print(k,len(v),"tokens",min(v),max(v))
    p.check_collisions(inputs)
    mock(deck,tok)
    print("No model weights loaded. No real notebook or model service used.")


if __name__=="__main__":
    main()
