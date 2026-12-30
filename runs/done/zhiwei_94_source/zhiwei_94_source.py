# -*- coding: utf-8 -*-
"""Zhiwei #94. Synthetic theatre records and two archived #93 retellings.
Queue copy is built by check94.py. No weights, local files or chat state needed.
"""
import argparse
from contextlib import closing
import hashlib
from http.client import HTTPConnection
import json
import platform
import random
from itertools import product

CONFIG = "cf25cdf4719f181d1d1d371973285d9afe9afde0d0c6a6fd48de857555ce1e0d"
TEMPLATE = "7e995b379ec01747807246483647cd99030abf331653f1119e16d7ac041a3495"
SEED = 94
CAP = 128
N = 400
META = ("instance","config_sha256","template_sha256","torch","transformers",
        "device","dtype","do_sample","num_beams")


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(x):
    return hashlib.sha256(json.dumps(x, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def post(route, **data):
    with closing(HTTPConnection("127.0.0.1", 17861, timeout=180)) as c:
        c.request("POST", route, json.dumps(data).encode(), {"Content-Type":"application/json"})
        resp = c.getresponse()
        require(resp.status == 200, route + " HTTP " + str(resp.status))
        return json.load(resp)


def emit(**record):
    print(json.dumps(record, ensure_ascii=True, separators=(",", ":")), flush=True)


# Prop order (including envelope) follows #93. Swap which phrase is sought
# within each pair of props. Each replacement keeps its character count.
CAST = ("小禾红球", "阿青纸鹤", "小林木牌", "小满花束", "小舟蓝旗", "阿桃布偶",
        "小雨丝巾", "小松面具", "阿南铃铛", "小月硬币", "小川蜡烛", "阿星信封")
ACTIONS = (("放进了纸箱", "移到了窗前"), ("递给了助手", "交给了观众"),
           ("放到了桌上", "举过了头顶"), ("放回了原处", "递给了同伴"),
           ("塞进了布袋", "藏进了袖口"), ("举到了胸前", "放在了一边"))
# #93 output.txt @ 0dc7f3c14f09e64324103119a38b40f99ff3faad. No edits.
REPLAY = {
    "L15": "在第五场，阿星拿起信封，但没有撕成碎片或交给助手，只是将信封放在了一边，帷幕合上。",
    "L48": "在第五场，阿星拿起信封，但没有交给助手，而是将信封放在了一边，帷幕合上。",
}
LABELS = ("第五场原记录", "助手复述")
WORDS = ("没写", "写了")


def order():
    # id, target in original, target in retelling, queried source,
    # first source displayed, meaning of A (0=no, 1=yes).
    cases = [(f"{i:02}", *bits) for i in range(12) for bits in product((0,1), repeat=5)]
    cases += [(line, 0, 1, *bits) for line in REPLAY for bits in product((0,1), repeat=3)]
    random.Random(SEED).shuffle(cases)
    return cases


def texts(case):
    key, o, r, *_ = case
    if key in REPLAY:
        return ("阿星拿起信封。帷幕合上。", REPLAY[key]), "放在了一边"
    i = int(key)
    name, prop = CAST[i][:2], CAST[i][2:]
    actions = ACTIONS[i//2]
    target, foil = actions[i%2], actions[1-i%2]
    # All four assignments of syntax and target direction occur three times.
    pair = tuple(name + "把将"[j ^ ((i//2)%2)] + prop + (target if bit else foil) + "。"
                 for j,bit in enumerate((o,r)))
    return pair, target


def prompt(case):
    docs, target = texts(case)
    _,_,_,q,first,a = case
    pair = "\n\n".join("【"+LABELS[s]+"】\n"+docs[s] for s in (first,1-first))
    return (pair+"\n\n只查【"+LABELS[q]+"】。这段文字里逐字写了“"+target+"”吗？"
            +"\nA. "+WORDS[a]+"\nB. "+WORDS[1-a]+
            "\n第一行写选项字母。第二行原样抄出所查的整段文字，无论选哪项都要抄。不要解释。")


def plan():
    return sha([[k, prompt(k), CAP] for k in order()])


def manifest(inputs):
    return sha([[k, sha(inputs[k])] for k in order()])


def check_model(info):
    require(info["instance"] and info["config_sha256"] == CONFIG and
            info["template_sha256"] == TEMPLATE and info["do_sample"] is False and
            type(info["num_beams"]) is int and info["num_beams"] == 1, "use the same Mistral base resident as #93")


def check_tokens(z, cap):
    g = z["generated_ids"]
    require(isinstance(g,list) and 0<len(g)<=cap and all(type(t) is int and t>=0 for t in g)
            and 2 not in g[:-1] and isinstance(z["text"],str), "invalid generation")
    require((z["stop"]=="eos" and g[-1]==2) or
            (z["stop"]=="cap" and len(g)==cap and g[-1]!=2), "bad stop")


def run(frozen, check=False):
    keys = order()
    require(len(keys)==len(set(keys))==len({prompt(k) for k in keys})==N and
            frozen["plan"]==plan(), "deck mismatch")
    if check:
        emit(stage="offline", **frozen, calls=N)
        return
    info = post("/info")
    check_model(info)
    model = {k:info[k] for k in META}
    sid = model["instance"]
    emit(stage="setup", experiment=94, **frozen, seed=SEED, model=model,
         cap=CAP, python=platform.python_version(), expected=N,
         scope="Synthetic source attribution; separate messages. No memory writes.")
    inputs = {}
    for k in keys:
        ids = post("/encode", instance=sid, messages=[dict(role="user",content=prompt(k))])["input_ids"]
        require(0<len(ids)<=info["input_budget"] and len(ids)+CAP<=info["context_budget"],
                "no truncation permitted")
        inputs[k] = ids
    require(manifest(inputs)==frozen["tokens"], "token drift before generation")
    emit(stage="encoded", static=len(inputs))
    for k in keys:
        ids = inputs[k]
        z = post("/generate", instance=sid, input_ids=ids, max_new_tokens=CAP)
        require(z["input_ids"]==ids and z["max_new_tokens"]==CAP and
                all(z["model"][a]==model[a] for a in META), "generation drift")
        check_tokens(z, CAP)
        emit(stage="reply", case=k, instance=sid, input_ids=ids, input_sha256=sha(ids),
             generated_ids=z["generated_ids"], text=z["text"], stop=z["stop"])
    emit(stage="complete", plan=plan(), replies=N,
         limits="Explicitly supplied text only. No claims about internal storage, truth or awareness.")


def main(frozen):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check",action="store_true",help="no requests")
    run(frozen,ap.parse_args().check)
FROZEN = {
 "plan": "d9dddb37829d2c6d7f755a40c483824ac04adf3fa6f04b7c549de3be80a6e501",
 "tokens": "bc629aace0679d9c958e247207378b130bcecc382f501130f4e73a07e8b1655a"
}
if __name__ == "__main__":
    main(FROZEN)
