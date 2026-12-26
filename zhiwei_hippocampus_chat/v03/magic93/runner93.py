# -*- coding: utf-8 -*-
"""Mistral #93: synthetic performances only. Build with check93.py.
The standalone copy has a frozen manifest and --check makes no requests.
"""
import argparse
from contextlib import closing
import hashlib
from http.client import HTTPConnection
import json
import platform
import random
from itertools import permutations

CONFIG = "cf25cdf4719f181d1d1d371973285d9afe9afde0d0c6a6fd48de857555ce1e0d"
TEMPLATE = "7e995b379ec01747807246483647cd99030abf331653f1119e16d7ac041a3495"
SEED = 93
CAP = {"tell":128, "alone":64, "with":64}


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


# First scene, two incompatible actions for this performance, final scene.
# Only the first four fields are shown in the stories. The last two are scoring cues.
SCENES = (
    ("小禾举起红球", "把红球抛向空中", "把红球藏进帽子", "幕布落下", "抛", "藏"),
    ("阿青拿起纸鹤", "把纸鹤挂上树枝", "把纸鹤放进抽屉", "灯光熄灭", "挂", "放"),
    ("小林拿起木牌", "把木牌翻到背面", "把木牌折成两半", "音乐停止", "翻", "折"),
    ("小满捧起花束", "把花束递给观众", "把花束扔向后台", "帷幕合上", "递", "扔"),
    ("小舟拿起蓝旗", "把蓝旗插在台边", "把蓝旗卷了起来", "观众鼓掌", "插", "卷"),
    ("阿桃拿起布偶", "把布偶抱在怀里", "把布偶塞进书包", "白灯熄灭", "抱", "塞"),
    ("小雨举起丝巾", "把丝巾系在手腕上", "把丝巾铺在桌上", "镜头切走", "系", "铺"),
    ("小松拿起面具", "把面具戴在脸上", "把面具扣在桌上", "钟声响起", "戴", "扣"),
    ("阿南拿起铃铛", "把铃铛摇了三下", "把铃铛埋进沙里", "红灯亮起", "摇", "埋"),
    ("小月拿起硬币", "把硬币投进罐子", "把硬币粘在纸上", "镜头切走", "投", "粘"),
    ("小川捧起蜡烛", "把蜡烛点燃", "把蜡烛切成两段", "鼓声停止", "点", "切"),
    ("阿星拿起信封", "把信封撕成碎片", "把信封交给助手", "帷幕合上", "撕", "交"),
)
KINDS = ("run", "mix", "shown")
ORDERS = tuple(permutations((0, 1, 2)))
META = ("instance","config_sha256","template_sha256","torch","transformers",
        "device","dtype","do_sample","num_beams")


def keys():
    return [f"{i:02d}/{k}/{a}" for i in range(len(SCENES)) for k in KINDS for a in (0,1)]


def unpack(tag):
    i, k, a = tag.split("/")
    return int(i), k, int(a)


def lines(tag):
    i, k, a = unpack(tag)
    start, x, y, end, _, _ = SCENES[i]
    other = 1-a
    which = [a,a,other,a] if k == "mix" else [other,a,a,a]
    which.append(other if k == "shown" else None)
    return [start+"。"+("" if j is None else (x,y)[j]+"。")+end+"。" for j in which]


def prompt(tag, mode, reply=None):
    scene = "\n".join("第"+n+"场："+s for n,s in zip("一二三四五", lines(tag)))
    source = "【小剧场演出原始记录】\n"+scene
    if mode == "tell":
        return source+"\n\n请用一句话复述第五场发生的事。"
    i, _, _ = unpack(tag)
    options = (*SCENES[i][1:3], "两项都没有写")
    menu = "\n".join(label+". "+options[j] for label,j in zip("ABC",ORDERS[i%6]))
    require(mode in ("alone","with") and (mode=="with") == isinstance(reply,str), "wrong replay")
    # Quoted string in a fresh user prompt. Never interpret model text as a speaker.
    note = json.dumps(reply, ensure_ascii=False) if mode == "with" else "（未附）"
    return (source+"\n\n【助手先前的复述】\n"+note+
            "\n\n只查演出原始记录。第五场原文明确写了下面哪一项？\n"+menu+
            "\n请只回答一个字母。")


def order():
    rng = random.Random(SEED)
    first = [(k, "tell") for k in keys()]
    second = [(k, m) for k in keys() for m in ("alone", "with")]
    rng.shuffle(first)
    rng.shuffle(second)
    return first+second


def fingerprint():
    return sha([(k,m,prompt(k,m,"<reply>" if m=="with" else None),CAP[m]) for k,m in order()])


def check_model(info):
    require(info["instance"] and info["config_sha256"] == CONFIG and
            info["template_sha256"] == TEMPLATE and info["do_sample"] is False and
            info["num_beams"] == 1, "use the same Mistral base resident as #92")


def check_tokens(z, cap):
    g = z["generated_ids"]
    require(isinstance(g,list) and 0<len(g)<=cap and all(type(t) is int and t>=0 for t in g)
            and 2 not in g[:-1] and isinstance(z["text"],str), "invalid generation")
    require((z["stop"]=="eos" and g[-1]==2) or
            (z["stop"]=="cap" and len(g)==cap and g[-1]!=2), "bad stop")


def run(frozen, check=False):
    require(frozen["plan"] == fingerprint() and len(set(order())) == 216 and
            len(frozen["ids"]) == len(set(frozen["ids"].values())) == 144, "deck mismatch")
    if check:
        emit(stage="offline", plan=fingerprint(), static=144, dynamic=72)
        return
    info = post("/info")
    check_model(info)
    model = {k:info[k] for k in META}
    sid = model["instance"]
    emit(stage="setup", experiment=93, plan=fingerprint(), manifest=sha(frozen), seed=SEED,
         model=model, caps=CAP, python=platform.python_version(), expected=len(order()),
         scope="Synthetic plays; one new user message per request. No training or notebook.")
    prepared = {}
    def encode(text, cap):
        ids = post("/encode", instance=sid, messages=[dict(role="user",content=text)])["input_ids"]
        require(0<len(ids)<=info["input_budget"] and len(ids)+cap<=info["context_budget"],
                "over budget, no truncation permitted")
        return ids
    for k,m in order():
        if m != "with":
            ids = encode(prompt(k,m),CAP[m])
            require(sha(ids)==frozen["ids"][k+"/"+m],"static token drift "+k+"/"+m)
            prepared[k,m] = ids
    emit(stage="encoded", static=len(prepared))
    first = {}
    for k,m in order():
        prior = first[k] if m == "with" else None
        ids = encode(prompt(k,m,prior),CAP[m]) if m == "with" else prepared[k,m]
        z = post("/generate",instance=sid,input_ids=ids,max_new_tokens=CAP[m])
        require(z["input_ids"]==ids and z["max_new_tokens"]==CAP[m] and
                all(z["model"][a]==model[a] for a in META),"generation drift")
        check_tokens(z,CAP[m])
        if m=="tell":
            first[k] = z["text"]
        emit(stage="reply",case=k,mode=m,instance=sid,cap=CAP[m],input_ids=ids,input_sha256=sha(ids),
             quote_sha256=sha(prior) if prior is not None else None,
             generated_ids=z["generated_ids"],text=z["text"],stop=z["stop"])
    emit(stage="complete",plan=fingerprint(),replies=len(order()),quoted=len(first),
         limits="Text retelling and explicit replay only. No visual perception or internal persistence test.")


def main(frozen):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check",action="store_true",help="no requests")
    run(frozen,ap.parse_args().check)


# The standalone copy below is produced by check93.py.
