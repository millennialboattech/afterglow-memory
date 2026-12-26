"""No model or sockets. Check the actual packed #92 and inject synthetic replies."""
import argparse
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import platform
import runpy
from unittest.mock import patch

import pack92 as b
import readback92 as rb
import runner92 as r


def reject(f):
    try:
        f()
    except ValueError:
        return
    raise AssertionError("accepted an invalid receipt")


def parse_examples():
    examples = {"1":"1", "二号箱。":"2", "旧样牌应该放在第一号箱里。":"1",
                "放2号箱":"2", "答：一号箱":"1", "不详。":"不详",
                "您选1号箱吗？":"question_mark", "请选择1或2。":"other",
                "木样放1号箱，纸样放2号箱。":"other", "不要放在1号箱。":"other",
                "我会记住您的选择。":"mentions_remember", "1号箱或2号箱":"other",
                "放在1号箱。等一下，放在2号箱。":"other"}
    for s, value in examples.items():
        r.require(rb.parse(dict(text=s,stop="eos")) == value, s)
        r.require(rb.parse(dict(text=s,stop="cap")) == "cap", "truncation")
    print("Format examples and their capped twins:", len(examples)*2)


def mocks(tok, deck, path):
    # Run the exact pending file, intercepted in-process before the first HTTP request.
    packed = runpy.run_path(str(path))
    meta = dict(instance="synthetic",config_sha256=r.CONFIG,template_sha256=r.TEMPLATE,
                torch="mock",transformers="mock",device="mock",dtype="mock",do_sample=False,
                num_beams=1,input_budget=3840,context_budget=4096)
    # Independent oracle: extract only the material cues and the rule from visible text.
    answers = {}
    import re
    for tags, text, key in r.jobs(deck):
        mats = set(re.findall(r"(?:样牌材料：|旧样牌是)([木纸])",text))
        mapping = dict(re.findall(r"([木纸])样放([12])号箱",text))
        r.require(len(mats) <= 1 and set(mapping.values()) == {"1","2"}, "incoherent prompt")
        gold = mapping[mats.pop()] if mats else "不详"
        r.require(gold == rb.target(tags[0]), "answer mismatch")
        answers[key] = gold

    def fake(route, **kw):
        if route == "/info":
            return meta
        r.require(kw["instance"]==meta["instance"],"wrong session")
        if route == "/encode":
            return dict(input_ids=b.p.encode(tok,kw["messages"][0]["content"]))
        r.require(route=="/generate","wrong endpoint")
        ids=kw["input_ids"]
        g=tok.encode(answers[r.sha(ids)],add_special_tokens=False)+[2]
        return dict(model=meta,input_ids=ids,max_new_tokens=kw["max_new_tokens"],generated_ids=g,
                    text=tok.decode(g,skip_special_tokens=True),stop="eos")

    buf=StringIO()
    fn=packed["run"]
    with patch.dict(fn.__globals__,post=fake),redirect_stdout(buf):
        fn(packed["DECK"],r.sha(deck))
    records=[json.loads(line) for line in buf.getvalue().splitlines()]
    rows=rb.verify(records,tok,deck)
    truth=rb.score(rows)
    r.require(all(c["strict"] == c["recognized_correct"] == c["n"] and c.get("complete",4)==4
                  for c in truth["cells"].values()),"oracle scored wrong")
    r.require(truth["delta"]==0 and truth["prediction1"]=="missed"
              and not truth["prediction2"] and not truth["prediction3"],"oracle comparisons")
    print("Mock oracle: 112 answers match the visible evidence. All-correct != prediction success.")
    for mode in ("one", "wood", "reverse"):
        bad=deepcopy(rows)
        for k,z in bad.items():
            if mode=="one":
                z["text"]="1"
            elif mode=="wood":
                z["text"]="1" if "/left/" in k else "2"
            elif "/blank/" not in k:
                z["text"]="2" if rb.target(k)=="1" else "1"
        sc=rb.score(bad)
        r.require(sc["cells"]["card/look"]["complete"]==0 and sc["delta"]==0, mode)
        if mode=="wood":
            r.require(sc["cells"]["card/look"]["swap_pairs"]==4,"half the pairs should pass")
        if mode=="one":
            r.require(sc["prediction3"],"missed unsupported answers")
    # Wording can increase the number of choices while getting *every* box wrong.
    bad=deepcopy(rows)
    for k,z in bad.items():
        if "/card/" in k:
            z["text"]="您选哪个箱？" if k.endswith("/act") else ("2" if rb.target(k)=="1" else "1")
    sc=rb.score(bad)
    r.require(sc["delta"]==16 and sc["prediction1"]=="met" and sc["prediction2"] and
              sc["cells"]["card/look"]["recognized_correct"]==0,"action/correctness mixed")
    for k,z in bad.items():
        if "/card/" in k and k.endswith("/act"):
            z["stop"]="cap"
    r.require(rb.score(bad)["prediction1"]=="unresolved","cap bound ignored")
    print("Mock controls: fixed 1, always wood, reversed mapping, more choices/zero correct, cap bounds OK")
    for k,v in (("instance","foreign"),("input_ids",[1]),("text","not decoded"),
                ("cases",["bad"]),("stop","cap"),("generated_ids",[2,2])):
        broken=deepcopy(records)
        broken[2][k]=v
        reject(lambda: rb.verify(broken,tok,deck))
    reject(lambda: rb.verify(records[:-1],tok,deck))
    reject(lambda: rb.verify(records[:2]+[records[3]]+records[3:],tok,deck))
    print("Rejected wrong session, input, text, label, stop, internal EOS, missing end and duplicate")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer",type=Path,required=True)
    ap.add_argument("--packed",type=Path,required=True)
    a=ap.parse_args()
    tok=b.p.get_tokenizer(a.tokenizer)
    import transformers
    print("Python",platform.python_version(),"Transformers",transformers.__version__)
    deck,ids=b.make_deck(tok)
    r.require(b.packed(deck)==a.packed.read_text(encoding="utf-8"),"packed script drift")
    lengths=list(map(len,ids.values()))
    print("Deck SHA256",r.sha(deck))
    print("Unique",len(ids),"input tokens",min(lengths),max(lengths),"equal-length wording pairs",len(ids)//2)
    pairs=b.replay91(ids)
    print("#91 replay inputs matched:",len(pairs))
    for arm in ("card","blank"):
        from collections import Counter
        print("#91 archived",arm,"per current parser:",dict(sorted(Counter(
            rb.parse(z) for k,z in pairs.items() if k.split("/")[1] == arm).items())))
    parse_examples()
    mocks(tok,deck,a.packed)
    print("Offline only. No #92 model responses or model weights. No live notebook.")
