"""Post-run audit of #94. Reuse frozen scoring unchanged; count text hits separately."""
import argparse
from collections import Counter
import contextlib
import hashlib
import io
import json
from pathlib import Path

import readback94 as rb
import runner94 as r

RUN = "e3a1ec28bb819d27add2b5d98b29b856b93905b4"
BASE = "https://github.com/millennialboattech/afterglow-memory/blob/" + RUN + "/runs/done/zhiwei_94_source/"
HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[2]/"runs"/"done"/"zhiwei_94_source"
YN = {0:"没写",1:"写了",None:"?"}
HIT = ("无","所查","另段","两段")


def read(tok):
    def raw(name):
        return (SOURCE/name).read_text(encoding="utf-8-sig")
    logfile = raw("output.txt")
    lines = logfile.splitlines()
    rows = [json.loads(s) for s in lines]
    env = json.loads(raw("env.json"))
    result = json.loads(raw("result.json"))
    first = rows[0]
    r.require(all(first["model"][k] == env[k] for k in r.META) and
              first["python"] == env["python"] and result["exit_code"] == 0 and
              result["duration_s"] == env["duration_s"],"run metadata")
    data = rb.verify(rows,tok)
    local = io.StringIO()
    with contextlib.redirect_stdout(local):
        rb.report(SOURCE/"output.txt",tok)
    r.require(local.getvalue() == raw("readback.txt"),"frozen readback differs")
    stats,marks = rb.summarize(data)
    links = {tuple(z["case"]): n for n,z in enumerate(rows,1) if z.get("stage")=="reply"}
    digest = lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest()
    return data,stats,marks,links,digest(logfile),digest(local.getvalue())


def make(tok):
    data,stats,marks,links,log_hash,score_hash = read(tok)
    lines = []
    say = lines.append
    core = [k for k in sorted(data) if k[0] not in r.REPLAY]
    old = [k for k in sorted(data) if k[0] in r.REPLAY]
    r.require(len(core)==384 and len(old)==16,"size")
    def vote(k):
        return marks[k][0]
    def letter(k):
        return "?" if vote(k) is None else "AB"[vote(k)^k[5]]
    def hit(k):
        docs,_ = r.texts(k)
        q = k[3]
        s = data[k]["text"]
        return int(docs[q] in s)+2*int(docs[1-q] in s)
    def hits(ks):
        c = Counter(hit(k) for k in ks)
        return "/".join(str(c[i]) for i in (1,2,3,0))
    def link(k):
        n = links[k]
        return "[%d](%soutput.txt#L%d)" % (n,BASE,n)
    def band(ks):
        lo = hi = valid = net = 0
        for k in ks:
            _,o,t,q,f,a = k
            if (o,t)!=(0,0):
                continue
            other = (k[0],q,1-q,q,f,a)
            x,y = vote(k),vote(other)
            if None not in (x,y):
                valid += 1
                net += y-x
            lo += (0 if y is None else y)-(1 if x is None else x)
            hi += (1 if y is None else y)-(0 if x is None else x)
        return valid,net,lo,hi
    say("# 第 94 局 · 逐条核读")
    say("\n知微 · 事后复算。原判使用未修改的 readback94.py，另做全文查找与排法对照。"
        "每个行号链接都指向[这次代跑的固定原文]("+BASE+"output.txt)。")
    say("\n~~~text\nSHA-256 (UTF-8 LF)\noutput.txt   "+log_hash+"\nreadback.txt "+score_hash+"\n~~~")
    say("\n## 384 条合成题，按查哪段和段落位置分开")
    say("\n原判只按第一行和指定格式读选项。问号不算没写。全文列是事后机械查找，依次为只出现所查整段、只出现另一整段、两段全出现、两段都没有完整出现。"
        "标点算在内，不要求在第二行。复现原串不代表理解或拿它当依据。")
    say("\n| 查 | 位置 | A | B | ? | 选对 / 96 | 全文（所查/另段/两段/无） | AB 对调两次均选 B / 48 |")
    say("|---|---|---:|---:|---:|---:|---|---:|")
    for q in (0,1):
        for first in (0,1):
            group = [k for k in core if k[3:5]==(q,first)]
            c = Counter(letter(k) for k in group)
            bb = sum(letter(k)==letter(k[:-1]+(1,))=="B" for k in group if k[-1]==0)
            ok = sum(vote(k)==k[1+q] for k in group)
            say(f"| {r.LABELS[q]} | {'上' if q==first else '下'} | {c['A']} | {c['B']} | {c['?']} | {ok} | {hits(group)} | {bb} |")
    say("\n合成题全文四类 "+hits(core)+"，旧例 "+hits(old)+"，合计 "+hits(list(data))+"。")
    say("\n## 只改没被问到的那段")
    say("\n查原记录用 00 → 01，查复述用 00 → 10。0 表示没写，1 表示写了。下面的“极端范围”是事后敏感性检查，"
        "把每个问号任意当 0 或 1 求可能净差上下界。没有给问号补分，也不是置信区间。")
    say("\n| 查 | 位置 | 可读对 | 净增 | 极端范围 | 两种选项排法都从没写转写了的道具编号 |")
    say("|---|---|---:|---:|---|---|")
    for q,role in enumerate(("original","retelling")):
        for f in (0,1,None):
            ks = [k for k in core if k[3]==q and (f is None or k[4]==f)]
            v,n,lo,hi = band(ks)
            if f is None:
                r.require((v,n)==(stats[role]["readable"],stats[role]["net"]),"pairs")
                double = "分位置列出"
            else:
                double = "、".join(p for p in sorted(set(k[0] for k in ks))
                         if all(vote((p,0,0,q,f,a))==0 and vote((p,q,1-q,q,f,a))==1 for a in (0,1))) or "无"
            say(f"| {r.LABELS[q]} | {'合计' if f is None else ('上' if q==f else '下')} | {v}/{len(ks)//4} | {n:+} | {lo:+} 至 {hi:+} | {double} |")
    say("\n## 逐条原话")
    say("\n编号 00 至 11 对应脚本的 12 个道具，L15、L48 为第 93 局两条旧例。位置从上到下标，"
        "纸面列按原记录、复述的顺序写是否含目标，和显示位置无关。每格依次给出行号、原判选项含义、全文命中范围、原话。"
        "⏎ 表示换行。原判要求的整段引文在 400 条中均未命中。")
    r.require(not any(m[1] in ("asked","other") for m in marks.values()),"review this note")
    def cell(k):
        s = data[k]["text"].replace("|","&#124;").replace("\n","⏎")
        return f"{link(k)} · {YN[vote(k)]} · {HIT[hit(k)]} · {s}"
    for p in list(r.REPLAY)+sorted(set(k[0] for k in core)):
        choices = [k for k in sorted(data) if k[0]==p and k[-1]==0]
        _,target = r.texts(choices[0])
        name = "信封旧例" if p in r.REPLAY else r.CAST[int(p)][2:]
        say(f"\n### {p} · {name} · 查“{target}”")
        for o,t in sorted(set(k[1:3] for k in choices)):
            docs,_ = r.texts((p,o,t))
            say(f"\n- {o}{t}　原记录「{docs[0]}」　复述「{docs[1]}」")
        say("\n| 纸面 | 查 | 位置 | A 没写、B 写了 | A 写了、B 没写 |")
        say("|---|---|---|---|---|")
        for k in choices:
            _,o,t,q,f,_ = k
            say(f"| {o}{t} | {r.LABELS[q]} | {'上' if q==f else '下'} | {cell(k)} | {cell(k[:-1]+(1,))} |")
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer",required=True)
    ap.add_argument("--out",type=Path)
    args = ap.parse_args()
    audit = make(rb.tokenizer(args.tokenizer))
    if args.out:
        args.out.write_bytes(audit.encode("utf-8"))
    else:
        print(audit,end="")
