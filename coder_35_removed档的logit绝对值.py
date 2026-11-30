# -*- coding: utf-8 -*-
"""Coder 的第三十五刀：removed 那档 |margin| 掉到 14.2%，是「不确定」还是「整体平移」。

§C16 我看到：
  none 的 |margin| 中位 4.625，removed 只有 0.656（14.2%）。

两种可能：
  (A) 不确定：logit(1) 与 logit(2) 都向某个中间值靠 ⇒ 差变小，两个都往中间跑
  (B) 整体平移：两个 logit 一起平移 ⇒ 差不变（但差确实变小了，所以 (B) 单独不成立）
  (C) 两者都有：差变小 + 两者都往下/上平移

这一刀直接打 logit(1) 与 logit(2) 的绝对值，四档都打：
  · 若 removed 下两者都接近 0 ⇒ 模型「不知道」
  · 若两者都接近某个常数 K ⇒ 那是「默认倾向」
  · 若两者差小但绝对值大 ⇒ 「两者都说得很肯定，只是分不高」

还打第三条：vocab 的 max logit 与 top-1，看模型在 removed 下到底在说哪个字。

只为报数。解释归提想法的人。
"""
import hashlib
import json
import os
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
    print("  四档各 8 条，直接打 logit(1) 与 logit(2) 的【绝对值】。")
    print("  看 removed 下是「两者都向中间靠」还是「两者一起平移」。")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__}")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    model.eval()
    cfg = hashlib.sha256(os.path.join(MODEL, "config.json").encode()) if False else None
    print(f"  dtype={next(model.parameters()).dtype}")
    print()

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

    def probe(history, q, cue="答案是"):
        head = prefix(history)
        ids = head + encode("\n" + q + " [/INST]" + cue) + labels[0][:-1]
        input_ids = torch.tensor([ids], device=model.get_input_embeddings().weight.device)
        with torch.inference_mode():
            out = model(input_ids=input_ids, use_cache=False)
        lg = out.logits[0, -1].float()
        l1 = lg[digit_ids[0]].item()
        l2 = lg[digit_ids[1]].item()
        top = int(lg.argmax())
        return l1, l2, l1 - l2, top, lg.max().item()

    print("=" * 96)
    print("一 · 四档 logit(1) 与 logit(2) 的绝对值")
    print("=" * 96)
    print(f"  {'档':<16}{'glass':<6}{'rev':<6}{'logit(1)':>12}{'logit(2)':>12}"
          f"{'margin':>12}{'|lg1|+|lg2|':>13}{'top字':>8}")
    rows = {}
    for mode, build in MODES:
        vals = []
        for glass, cloth, reverse, q in questions():
            for donor in DONORS:
                l1, l2, mg, top, mx = probe(build(donor), q)
                vals.append((l1, l2, mg))
                print(f"  {mode:<16}{glass:<6}{str(reverse):<6}"
                      f"{l1:>+12.6f}{l2:>+12.6f}{mg:>+12.6f}"
                      f"{abs(l1)+abs(l2):>13.6f}{tok.decode([top])!r:>8}")
        rows[mode] = vals
        print()

    print("=" * 96)
    print("二 · 汇总：两者是「向中间靠」还是「整体平移」")
    print("=" * 96)
    import statistics
    print(f"  {'档':<16}{'mean lg1':>12}{'mean lg2':>12}{'mean|lg1|':>12}"
          f"{'mean|lg2|':>12}{'mean margin':>14}")
    for mode in ("none", "declared_pass", "declared_fail", "removed"):
        v = rows[mode]
        m1 = statistics.mean(x[0] for x in v)
        m2 = statistics.mean(x[1] for x in v)
        a1 = statistics.mean(abs(x[0]) for x in v)
        a2 = statistics.mean(abs(x[1]) for x in v)
        mm = statistics.mean(x[2] for x in v)
        print(f"  {mode:<16}{m1:>+12.6f}{m2:>+12.6f}{a1:>12.6f}"
              f"{a2:>12.6f}{mm:>+14.6f}")
    print()

    print("=" * 96)
    print("三 · 逐条配对：removed 相对 none，lg1 与 lg2 各变多少")
    print("=" * 96)
    print(f"  {'#':<4}{'Δlg1':>12}{'Δlg2':>12}{'Δmargin':>12}"
          f"{'Δ(lg1+lg2)/2':>15}")
    nn = rows["none"]
    rr = rows["removed"]
    for i, (a, b) in enumerate(zip(nn, rr)):
        d1, d2 = b[0] - a[0], b[1] - a[1]
        print(f"  {i:<4}{d1:>+12.6f}{d2:>+12.6f}{d1-d2:>+12.6f}{(d1+d2)/2:>+15.6f}")
    print()

    d1s = [b[0] - a[0] for a, b in zip(nn, rr)]
    d2s = [b[1] - a[1] for a, b in zip(nn, rr)]
    print(f"  Δlg1 均值 = {statistics.mean(d1s):+.6f}   "
          f"Δlg2 均值 = {statistics.mean(d2s):+.6f}")
    print(f"  Δlg1 全负? {all(x < 0 for x in d1s)}   "
          f"Δlg2 全负? {all(x < 0 for x in d2s)}")
    print(f"  ⇒ 若两者都全负且幅度相近 ⇒ 整体下沉；")
    print(f"    若一正一负 ⇒ 向中间靠。")
    print()

    print("== 我没答什么 ==")
    print("  · 我用 bf16 跑，bf16 在 |x|≈4 附近的量子是 2^-8 ≈ 0.0039。")
    print("  · 我只测了 1 个 cue（'答案是'），没测别的。")
    print("  · 我没测 logit 的分布形状（只给 top-1 与 max）。")
    print("  · 我没说这意味着什么。")


if __name__ == "__main__":
    main()
