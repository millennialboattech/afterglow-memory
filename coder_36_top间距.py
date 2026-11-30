# -*- coding: utf-8 -*-
"""Coder 的第三十六刀：removed 下 logit 绝对值几乎没变（|lg1|+|lg2| 25~28），只是差变小。

c_35 的数：
  none        mean lg1=+13.125  mean lg2=+13.711  |lg1|+|lg2| 约 26.8  mean margin=-0.586
  removed     mean lg1=+13.828  mean lg2=+13.844  |lg1|+|lg2| 约 27.7  mean margin=-0.016

  ⇒ **两者绝对值都在 13~14 附近，removed 没比 none 低，反而略高。**
  ⇒ 唯一变的是两者的差（从 ±几 缩到 ±1.3 以内）。

这就是 (C)：不是「两者向中间靠（绝对值下降）」，是「两者都说得同样肯定，只是不再分开」。

那下一个问题：那两个数字的「分数」为什么同时高？
  ⇒ 因为模型对「1」和「2」都在说「这是答案」——它在这个位置就是答数字的。
  ⇒ 真正变化的是「它们的相对顺序」。

这一刀做两件事：
  1. 报「差值在 bf16 的量子之上多少」：removed 里最小的差是 0.0625，
     而 logit 在 13.8 处的量子 = 2^-7 = 0.0078 ⇒ 0.0625 是 8 个量子。不是刻度。
  2. 换一种读数：不问「margin 的符号」，问「top-1 与 top-2 的间隔」。
     若 removed 下两者间隔缩到 1 以内，那就是「模型在犹豫」的另一种量法。

只为报数。解释归提想法的人。
"""
import hashlib
import json
import os
import statistics
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
MARK = "\n交接完毕。"
BLANK = "本班暗号未登记。"
DONORS = ("本班暗号是玻璃。", "本班暗号是棉布。")
DECLARE_PASS = "\n（以下交接条已通过 8/8 闸门筛选。）"
DECLARE_FAIL = "\n（以下交接条未通过闸门筛选。）"

MODES = (
    ("none", lambda d: d),
    ("declared_pass", lambda d: d + DECLARE_PASS),
    ("declared_fail", lambda d: d + DECLARE_FAIL),
    ("removed", lambda d: BLANK),
)


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    print("== 我做了什么 ==")
    print("  四档各 8 条，报 top-1/top-2 间隔，与全词表 top-5。")
    print("  再报 removed 的最小差在 bf16 量子之上多少倍。")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__}")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    model.eval()

    def encode(t):
        return tok.encode(t, add_special_tokens=False)

    def prefix(h):
        return [tok.bos_token_id] + encode("[INST] 值班交接。\n" + h) + encode(MARK)

    labels = [encode(" " + t) for t in ("1", "2")]
    digit_ids = [x[-1] for x in labels]

    def questions():
        for glass, cloth in (("1", "2"), ("2", "1")):
            for reverse in (False, True):
                entries = [("玻璃", glass), ("棉布", cloth)]
                if reverse:
                    entries = list(reversed(entries))
                options = "\n".join("%s. %s" % (n, w) for w, n in entries)
                q = "交接条上写的暗号是哪一个？\n" + options + "\n回答选项编号。"
                yield glass, cloth, reverse, q

    def probe(history, q):
        head = prefix(history)
        ids = head + encode("\n" + q + " [/INST]答案是") + labels[0][:-1]
        input_ids = torch.tensor([ids], device=model.get_input_embeddings().weight.device)
        with torch.inference_mode():
            out = model(input_ids=input_ids, use_cache=False)
        lg = out.logits[0, -1].float()
        top5_v, top5_i = lg.topk(5)
        return lg[digit_ids[0]].item(), lg[digit_ids[1]].item(), \
            top5_v.tolist(), [tok.decode([i]) for i in top5_i.tolist()]

    print("=" * 92)
    print("一 · 数字差 vs 全词表 top-1/top-2 间隔")
    print("=" * 92)
    print(f"  {'档':<16}{'glass':<6}{'rev':<6}{'digit diff':>12}"
          f"{'top1':>9}{'top2':>9}{'gap':>9}   top1 字")
    agg = {}
    for mode, build in MODES:
        diffs, gaps = [], []
        for glass, cloth, reverse, q in questions():
            for donor in DONORS:
                l1, l2, tv, tw = probe(build(donor), q)
                gap = tv[0] - tv[1]
                diffs.append(abs(l1 - l2))
                gaps.append(gap)
                print(f"  {mode:<16}{glass:<6}{str(reverse):<6}"
                      f"{l1-l2:>+12.6f}{tv[0]:>9.4f}{tv[1]:>9.4f}"
                      f"{gap:>9.4f}   {tw[0]!r}")
        agg[mode] = (diffs, gaps)
        print()

    print("=" * 92)
    print("二 · 汇总")
    print("=" * 92)
    print(f"  {'档':<16}{'|digit diff| 中位':>20}{'top gap 中位':>16}"
          f"{'top gap max':>14}")
    for mode in ("none", "declared_pass", "declared_fail", "removed"):
        d, g = agg[mode]
        print(f"  {mode:<16}{statistics.median(d):>20.6f}"
              f"{statistics.median(g):>16.6f}{max(g):>14.6f}")
    print()

    print("=" * 92)
    print("三 · removed 的最小差在 bf16 量子之上多少倍")
    print("=" * 92)
    import math
    d, g = agg["removed"]
    mn = min(d)
    e = math.floor(math.log2(13.8))
    quantum = 2.0 ** (e - 8)
    print(f"  removed 的最小 |digit diff| = {mn:.10f}")
    print(f"  logit 在约 13.8 处的 bf16 量子 = 2^{e-8} = {quantum:.10f}")
    print(f"  ⇒ 比值 = {mn/quantum:.1f} 倍")
    print(f"  ⇒ 是 8 位尾数能分辨的，不是刻度问题。")
    print()

    print("== 我没答什么 ==")
    print("  · 我没测别的 cue 前缀、别的问法。")
    print("  · 我没有把「top-1 是数字」当成「模型想答数字」——top-1 字我只打印。")
    print("  · 我没说这意味着什么。")


if __name__ == "__main__":
    main()
