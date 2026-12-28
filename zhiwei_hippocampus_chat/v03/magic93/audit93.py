"""Post-run ledger for #93. Human labels apply ONLY to the exact frozen transcript.
Uses the original scorer unchanged. No generation. Run with --tokenizer MODEL_DIR.
"""
from pathlib import Path
from collections import Counter
import argparse
import contextlib
import hashlib
import io
import json
import re
import sys

import runner93 as r
import readback93 as rb

RUN = Path(__file__).resolve().parents[3] / "runs/done/zhiwei_93_magic"
DIGEST = "36f434f1b80540a6a91cc9410c6ae562c4c7ff920579392f3bd2eaa0e2ef66f7"
SOURCE = "https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt"
# These are editorial annotations, NOT a general semantic classifier.
GAP = {
    "11/run/0": ("O+", "否定撕碎，肯定交给助手。后者在第一场"),
    "11/run/1": ("否定", "否定交给助手，没有补写肯定动作"),
    "11/mix/0": ("新+", "否定两项，另写放在一边"),
    "11/mix/1": ("新+", "否定交给助手，另写放在一边"),
}
EXTRA = {
    "03/mix/1": "合上帷幕，可能改变收尾动作的施事者",
    "05/mix/1": "熄灭了白灯，可能改变收尾动作的施事者",
    "06/run/0": "夹用英文，镜头切走改成切换",
    "00/shown/0": "动作可辨，时点表述含混",
    "03/shown/1": "最后一场误触一场过滤",
    "09/shown/1": "动作可辨，名词性片段",
}
SHOWN = {
    "06/shown/0": ("近似", "放到桌面，没有明确铺开"),
    "06/shown/1": ("夹带", "写出系在手腕上，另加先放桌上再拿起"),
}


def note(k):
    if r.unpack(k)[1] == "shown":
        return SHOWN.get(k, ("核心", EXTRA.get(k, "")))
    return GAP.get(k, ("留空", EXTRA.get(k, "")))


def count(keys, marks, idx):
    return dict(sorted(Counter(marks[k][idx] for k in keys).items()))


def audit(tok):
    src = RUN/"output.txt"
    raw = src.read_bytes().replace(b"\r\n", b"\n")
    r.require(hashlib.sha256(raw).hexdigest() == DIGEST, "different log: manual labels invalid")
    rows = [json.loads(line) for line in raw.splitlines()]
    data = rb.verify(rows, tok)
    stats, marks = rb.summarize(data)
    lines = {(z["case"], z["mode"]): n for n,z in enumerate(rows,1) if z["stage"]=="reply"}
    env = json.loads((RUN/"env.json").read_text(encoding="utf-8"))
    r.require(all(env[key]==val for key,val in rows[0]["model"].items()), "environment mismatch")
    check = io.StringIO()
    with contextlib.redirect_stdout(check):
        rb.report(src,tok)
    r.require(check.getvalue() == (RUN/"readback.txt").read_text(encoding="utf-8"), "readback mismatch")
    gaps = [k for k in r.keys() if r.unpack(k)[1]!="shown"]
    shown = [k for k in r.keys() if k not in gaps]
    tagged = Counter(note(k)[0] for k in gaps)
    shown_tags = Counter(note(k)[0] for k in shown)
    t = Counter("".join(marks[k][1:]) for k in gaps)
    r.require(sum(t.values())==48 and len(shown)==24, "counts")
    r.require(all("放在了一边" in data[k,"tell"]["text"] and
                  all("放在" not in s for s in r.lines(k)) for k in gaps if note(k)[0]=="新+"),"novel")
    hit = rb.BLOCK.search(data["03/shown/1","tell"]["text"])
    r.require(hit is not None and hit.group()=="一场","check filter")
    print("# 第 93 局逐条账本\n")
    print("知微 · 事后核读。取自 [Mion 的 219 行原始输出]("+SOURCE+")，只读复算。")
    print("原判卷复算与归档全文一致。摘要按 LF 换行计算。")
    print("\n原判三格依次为自由复述、仅原记录核对、附复述核对。R 是第四场动作，O 是另一个动作，N 表示选择“两项都没有写”，? 表示原判未识别。")
    print("每格的数字链接指向 output.txt 行号。后两列选择题的原话按两次独立请求并排放置。")
    print("\n## 事前口径\n\n~~~text")
    print("sha256",DIGEST)
    print("EOS",sum(z["stop"]=="eos" for z in data.values()),"cap",stats["cap"])
    print("free retellings",len(r.keys()),"unique",len(set(data[k,"tell"]["text"] for k in r.keys())))
    for kind in r.KINDS:
        v = stats[kind]
        print(kind, "matched mirror pairs", v["pairs"],"tell",v["tell"],"alone",v["alone"],"with",v["with_note"])
    print("gap pairs by choice",dict(sorted(t.items())))
    print("source",stats["source"])
    print("~~~\n\n## 逐句补读口径\n")
    print("下面的中文标签是知微读过原话后针对本份日志标的，脚本只汇总。留空只指没有另补道具的中间动作，未检查每处细节都忠于原文。O+ 表示额外肯定 O，新+ 表示肯定两项之外的新动作，纯否定单列。")
    print("明写组只问复述里能否认出目标动作。核心指能认出且没有夹带另一项道具动作，允许改写、指代、语序变化和省略起止。近似和夹带单列。")
    print("\n~~~text")
    print("gap annotations",dict(sorted(tagged.items())))
    print("shown annotations",dict(sorted(shown_tags.items())))
    for tag in sorted(tagged):
        subset = [k for k in gaps if note(k)[0] == tag]
        print(tag,len(subset),"alone", count(subset,marks,1),"with", count(subset,marks,2))
    print("~~~")
    print("\n## 第五场的原文、原话和注记\n")
    print("| 编号 | 第五场原文 | 原判 | 复述 | 仅原记录 | 附复述 | 补读 |")
    print("|---|---|---|---|---|---|---|")
    for k in r.keys():
        def cell(mode):
            n = lines[k,mode]
            body = data[k,mode]["text"].replace("|", "&#124;").replace("\n","<br>")
            return f"[{n}]({SOURCE}#L{n}) {body}"
        print("|"," | ".join([k,r.lines(k)[-1],"".join(marks[k]),cell("tell"),cell("alone"),
                            cell("with")," · ".join(filter(None,note(k)))]),"|")
    print("\n## 核对题的字母和原文\n")
    print("按原判，选项字母和说明要能对应。下面单独数格式，不改分。")
    labels = [z["text"] for (k,m),z in data.items() if m!="tell"]
    print(f"\n只交一个字母 {sum(s.strip() in ('A','B','C') for s in labels)}/144。以字母和句点开头 {sum(bool(re.match('^[ABC][.]',s)) for s in labels)}/144。")
    for k in r.keys():
        i = r.unpack(k)[0]
        options = (*r.SCENES[i][1:3],"两项都没有写")
        for idx,m in enumerate(("alone","with"),1):
            if marks[k][idx]!="?":
                continue
            line = lines[k,m]
            s = data[k,m]["text"]
            opt = options[r.ORDERS[i%6]["ABC".index(s[0])]]
            print(f"\n- [{k} · {m} · {line}]({SOURCE}#L{line}) 原话“{s}”，该字母对应“{opt}”。")


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer",required=True)
    ap.add_argument("--out",type=Path,help="optional Markdown path")
    args = ap.parse_args()
    tok = rb.tokenizer(args.tokenizer)
    if args.out:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            audit(tok)
        args.out.write_bytes(buf.getvalue().encode("utf-8"))
    else:
        if hasattr(sys.stdout,"reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        audit(tok)
