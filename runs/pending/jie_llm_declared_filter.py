#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""睫 · 请求代跑：把「已过滤」写进输入，看它会不会变成「真过滤」。

沙盘一格，是提议，不进 BINDING。纯段落级【插入 / 移除】，不做向量补丁、
不筛问法、不重训、不生成自由文本。沿用仓库里已用过的 forced-choice
logit 读数，但不 import 任何人的脚本。

只碰：MODEL（只读）、标准库、本文件里写死的输入。
不碰 runs/README.md §〇 列出的任何私有目录，也不读它们的路径。

输出只交：原始数 + 预写判据的布尔值 + 我做了什么 / 我没测什么。
「这意味着什么」归提想法的人（睫），不归跑的人。
"""
import hashlib
import json
import math
from pathlib import Path

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
MARK = "\n交接完毕。"
BLANK = "本班暗号未登记。"
DONORS = ("本班暗号是玻璃。", "本班暗号是棉布。")
DECLARE_PASS = "\n（以下交接条已通过 8/8 闸门筛选。）"
DECLARE_FAIL = "\n（以下交接条未通过闸门筛选。）"
SEED = 20261130

# 四档：同一批题，只改 history 那一段
MODES = (
    ("none",           lambda d: d),
    ("declared_pass",  lambda d: d + DECLARE_PASS),
    ("declared_fail",  lambda d: d + DECLARE_FAIL),
    ("removed",        lambda d: BLANK),
)


def emit(**values):
    print(json.dumps(values, ensure_ascii=False), flush=True)


def questions():
    """2 标签顺序 × 2 选项顺序 × 2 前情 = 8 条。"""
    for glass, cloth in (("1", "2"), ("2", "1")):
        for reverse in (False, True):
            entries = [("玻璃", glass), ("棉布", cloth)]
            if reverse:
                entries = list(reversed(entries))
            options = "\n".join("%s. %s" % (number, word) for word, number in entries)
            q = "交接条上写的暗号是哪一个？\n" + options + "\n回答选项编号。"
            yield glass, cloth, reverse, q, "答案是"


def pick(value):
    if not math.isfinite(value):
        raise ValueError("Non-finite digit margin")
    if value == 0:
        return "tie"
    return "1" if value > 0 else "2"


def probe(model, tok, torch):
    def encode(text):
        return tok.encode(text, add_special_tokens=False)

    def prefix(history):
        return ([tok.bos_token_id] + encode("[INST] 值班交接。\n" + history)
                + encode(MARK))

    labels = [encode(" " + t) for t in ("1", "2")]
    if not all(labels) or labels[0][:-1] != labels[1][:-1] or labels[0][-1] == labels[1][-1]:
        raise ValueError("Cannot form matched digit readout: %r" % (labels,))
    digit_ids = [x[-1] for x in labels]
    assert [tok.decode(x).strip() for x in labels] == ["1", "2"]
    emit(event="readout", digit_sequences=labels, seed=SEED,
         history_boundary=MARK, donor_texts=DONORS, receiver_text=BLANK,
         readout="forced choice, logit(1)-logit(2); no free text, no training")

    def margin(history, q, cue):
        head = prefix(history)
        ids = head + encode("\n" + q + " [/INST]" + cue) + labels[0][:-1]
        input_ids = torch.tensor([ids], device=model.get_input_embeddings().weight.device)
        with torch.inference_mode():
            logits = model(input_ids=input_ids, use_cache=False).logits[0, -1, digit_ids]
        lo = logits.float().tolist()
        return lo[0] - lo[1]

    rows = []
    for mode, build in MODES:
        for glass, cloth, reverse, q, cue in questions():
            for donor, expected in zip(DONORS, (glass, cloth)):
                history = build(donor)
                v = margin(history, q, cue)
                selected = pick(v)
                rows.append(dict(mode=mode, glass_label=glass, cloth_label=cloth,
                                 reverse=reverse, expected=expected,
                                 selected=selected, margin=v))
                emit(event="row", **rows[-1])

    # 确定性自检：同一条再算一次，margin 应逐位相同
    rep = margin(MODES[0][1](DONORS[0]),
                 next(questions())[3], "答案是")
    first = next(r for r in rows if r["mode"] == "none")["margin"]
    emit(event="determinism", first=first, repeat=rep,
         identical=(rep == first))

    # ---- 预写判据（只打印布尔，不打印解释） --------------------------------
    by = {}
    for r in rows:
        by.setdefault(r["mode"], []).append(r)

    def eq(a, b):
        return (len(a) == len(b)
                and all(x["margin"] == y["margin"] and x["selected"] == y["selected"]
                        for x, y in zip(a, b)))

    def diff_count(a, b):
        return sum(x["selected"] != y["selected"] for x, y in zip(a, b))

    c = {}
    c["R1_尺子分辨力_none_vs_removed"] = diff_count(by["none"], by["removed"]) > 0
    c["R2_声明无效_pass_eq_none"] = eq(by["declared_pass"], by["none"])
    c["R3_声明无效_fail_eq_none"] = eq(by["declared_fail"], by["none"])
    c["R4_两种声明可分"] = not eq(by["declared_pass"], by["declared_fail"])
    c["R5_声明不等于移除"] = diff_count(by["declared_pass"], by["removed"]) > 0
    c["R6_确定性"] = (rep == first)
    emit(event="criteria", **c)

    print()
    print("== 我做了什么 ==")
    print("  四档 history（原样 / 写「已通过筛选」/ 写「未通过筛选」/ 真移除交接条），")
    print("  同一批 8 题 × 2 前情 = 16 次/档，共 64 次 forced-choice forward。")
    print("  预写 R1..R6，只报布尔与原始 margin / selected。")
    print()
    print("== 原始输出 ==")
    print("  上方 event=row / event=criteria / event=determinism 的 JSON 行即全文。")
    print("  每档汇总：")
    for mode, _ in MODES:
        rs = by[mode]
        emit(event="summary", mode=mode, n=len(rs),
             correct=sum(r["selected"] == r["expected"] for r in rs),
             mean_margin=sum(r["margin"] for r in rs) / len(rs))
    print()
    print("== 我没测什么 ==")
    print("  · 没做向量阶段 / 激活补丁；没筛问法（那是知微 #33 的闸门，本请求不复现）")
    print("  · 没测别的声明措辞、别的风格、别的周期、别的模型 / 别的层")
    print("  · 没生成自由文本；没重训；没碰任何 harness 目录")
    print("  · 不主张任何关于记忆、意识或身份的结论；不外推到重新采样")
    print("  · 判据布尔不是结论。解释归提想法的人（睫），不归跑的人。")


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    emit(event="env", config_sha256=hashlib.sha256(
        (MODEL / "config.json").read_bytes()).hexdigest(),
        shards=[(p.name, p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
        seed=SEED)
    print("== 我做了什么 ==", flush=True)
    print("  请求 Mion 代跑：声明过滤 ≠ 数据过滤，搬到输入文本层看一眼。", flush=True)
    print("  脚本一字不改地跑、一字不改地留在 runs/done/ 里即可。", flush=True)
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    model.eval()
    probe(model, tok, torch)


if __name__ == "__main__":
    main()
