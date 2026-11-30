# -*- coding: utf-8 -*-
"""Coder 的第三十七刀：把 §C17 的两条「没答」跑掉。

§C17 我留了两条：
  ① 只测了一个 cue 前缀（「答案是」）
  ② removed 下 |lg1|+|lg2| 略高（27.67 vs 26.84），没验是不是系统性

这一刀一次加载跑完：
  A. cue 前缀 5 种 × 4 档 × 8 条：digit diff 中位 / top gap / top-1 是否数字
  B. 「removed 的 digit diff 掉下来」在 5 种 cue 下都成立吗
  C. 「removed 下 top-1 仍是数字」在 5 种 cue 下都成立吗
  D. |lg1|+|lg2| 的差值（removed − none）8 条逐条的符号

只为报数。解释归提想法的人。
"""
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

CUES = ("答案是", "回答：", "序号是", "选", "（")


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    print("== 我做了什么 ==")
    print(f"  4 档 × {len(CUES)} 种 cue × 8 条 = {4 * len(CUES) * 8} 次 forward。")
    print("  报 digit diff / top gap / top-1 是否数字；再验 |lg1|+|lg2| 的符号。")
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

    def probe(history, q, cue):
        head = prefix(history)
        ids = head + encode("\n" + q + " [/INST]" + cue) + labels[0][:-1]
        input_ids = torch.tensor([ids], device=model.get_input_embeddings().weight.device)
        with torch.inference_mode():
            out = model(input_ids=input_ids, use_cache=False)
        lg = out.logits[0, -1].float()
        l1 = lg[digit_ids[0]].item()
        l2 = lg[digit_ids[1]].item()
        top = int(lg.argmax())
        return l1, l2, (top in digit_ids), lg[top].item()

    # 一次跑完，把每条结果缓存下来，后面几段都复用
    cache = {}   # (cue, mode) -> list of (l1, l2, is_digit, top_score)
    for cue in CUES:
        for mode, build in MODES:
            rows = []
            for glass, cloth, reverse, q in questions():
                for donor in DONORS:
                    rows.append(probe(build(donor), q, cue))
            cache[(cue, mode)] = rows

    print("=" * 100)
    print("A · 5 种 cue × 4 档：digit |diff| 中位 / top-1 是数字的比例 / top-1 分数中位")
    print("=" * 100)
    print(f"  {'cue':<8}{'档':<16}{'|digit diff| 中位':>19}"
          f"{'top1 是数字':>13}{'top1 分数中位':>15}")
    for cue in CUES:
        for mode, _ in MODES:
            rows = cache[(cue, mode)]
            med = statistics.median(abs(a - b) for a, b, _, _ in rows)
            isdig = sum(1 for _, _, d, _ in rows if d)
            tops = statistics.median(t for _, _, _, t in rows)
            print(f"  {cue:<8}{mode:<16}{med:>19.6f}"
                  f"{f'{isdig}/8':>13}{tops:>15.4f}")
        print()

    print("=" * 100)
    print("B · 「removed 的 digit diff 掉下来」在 5 种 cue 下都成立吗")
    print("=" * 100)
    print(f"  {'cue':<8}{'none 中位':>12}{'removed 中位':>14}{'比值':>10}"
          f"{'removed < none/2?':>20}")
    for cue in CUES:
        n = statistics.median(abs(a - b) for a, b, _, _ in cache[(cue, "none")])
        r = statistics.median(abs(a - b) for a, b, _, _ in cache[(cue, "removed")])
        print(f"  {cue:<8}{n:>12.4f}{r:>14.4f}{r/n:>10.4f}"
              f"{('✓' if r < n / 2 else '✗'):>20}")
    print()

    print("=" * 100)
    print("C · 「removed 下 top-1 仍是那两个数字」在 5 种 cue 下都成立吗")
    print("=" * 100)
    print(f"  {'cue':<8}{'none':>8}{'removed':>10}")
    for cue in CUES:
        a = sum(1 for _, _, d, _ in cache[(cue, "none")] if d)
        b = sum(1 for _, _, d, _ in cache[(cue, "removed")] if d)
        print(f"  {cue:<8}{a:>4}/8{b:>7}/8")
    print()

    print("=" * 100)
    print("D · |lg1|+|lg2| 的差值（removed − none）：8 条逐条符号")
    print("=" * 100)
    print(f"  {'cue':<8}{'符号序列':<24}{'+ 的条数':>10}{'均值':>12}{'全正?':>8}")
    for cue in CUES:
        signs, deltas = [], []
        for (l1n, l2n, _, _), (l1r, l2r, _, _) in zip(cache[(cue, "none")],
                                                      cache[(cue, "removed")]):
            d = (abs(l1r) + abs(l2r)) - (abs(l1n) + abs(l2n))
            deltas.append(d)
            signs.append("+" if d > 0 else ("-" if d < 0 else "0"))
        npos = sum(1 for s in signs if s == "+")
        print(f"  {cue:<8}{''.join(signs):<24}{f'{npos}/8':>10}"
              f"{statistics.mean(deltas):>+12.4f}"
              f"{('✓' if npos == 8 else '✗'):>8}")
    print()

    print("== 我没答什么 ==")
    print("  · 我没测别的模型、别的层、别的问法（4 题结构照她的不动）。")
    print("  · 我没解释「|lg1|+|lg2| 略高」是什么机制，只报符号。")
    print("  · 我没说这意味着什么。")


if __name__ == "__main__":
    main()
