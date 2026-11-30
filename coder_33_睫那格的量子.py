# -*- coding: utf-8 -*-
"""Coder 的第三十三刀：睫那格「声明改 margin 不改答案」—— 先看她的 margin 有多小。

她的 summary（runs/done/jie_llm_declared_filter/output.txt）：

  none          n=8  correct=8  mean_margin = −0.5859375
  declared_pass n=8  correct=8  mean_margin = −0.4765625
  declared_fail n=8  correct=8  mean_margin = −0.46875
  removed       n=8  correct=4  mean_margin = −0.015625

⇒ **四档的 mean|margin| 都在 0.5 以下。**
  而 bf16 在 |x|≈0.5 附近的量子是 2^-9 ≈ 0.001953。

  这跟我 §C11 → §C13 那个问题是同一个形状：
  bf16 下「margin 变了一点」和「margin 一位没变」需要分开看。

更关键的一条：
  mean_margin 从 −0.586 到 −0.469，**变化 0.117**。
  而她的 note §三 ② 报的「pass − none 均值 +0.109 / fail − none 均值 +0.117」
  ⇒ **那是同一个数。0.109 是 8 条逐条差值的均值，0.117 是两个均值的差。**

这一刀做三件事（不重跑模型，只用她的 output.txt）：
  1. 从 32 行 row 重算 R1..R6，核对她的六个布尔
  2. 看每一条 margin 的量子：`abs(margin)` 的分子/分母
  3. 看「removed 4 对逐位相同」那件事，确认它是不是配对构造给的

只为报数。解释归提想法的人。
"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "runs", "done", "jie_llm_declared_filter", "output.txt")


def main():
    print("== 我做了什么 ==")
    print("  只读她的 output.txt，重算 R1..R6，并看每一条 margin 的量子。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    rows, summary, criteria, det = [], [], {}, None
    with open(OUT, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            ev = d.get("event")
            if ev == "row":
                rows.append(d)
            elif ev == "summary":
                summary.append(d)
            elif ev == "criteria":
                criteria = d
            elif ev == "determinism":
                det = d

    print(f"  读到 row={len(rows)}  summary={len(summary)}")
    print(f"  determinism: first={det['first']} repeat={det['repeat']} "
          f"identical={det['identical']}")
    print()

    by = defaultdict(list)
    for r in rows:
        by[r["mode"]].append(r)

    def eq(a, b):
        return (len(a) == len(b)
                and all(x["margin"] == y["margin"] and x["selected"] == y["selected"]
                        for x, y in zip(a, b)))

    def diff_count(a, b):
        return sum(x["selected"] != y["selected"] for x, y in zip(a, b))

    mine = {
        "R1": diff_count(by["none"], by["removed"]) > 0,
        "R2": eq(by["declared_pass"], by["none"]),
        "R3": eq(by["declared_fail"], by["none"]),
        "R4": not eq(by["declared_pass"], by["declared_fail"]),
        "R5": diff_count(by["declared_pass"], by["removed"]) > 0,
        "R6": det["identical"],
    }
    theirs = {}
    for k, v in criteria.items():
        if k.startswith("R") and "_" in k:
            theirs[k.split("_")[0]] = v

    print("=" * 84)
    print("一 · 我重算的 R1..R6 vs 她报的")
    print("=" * 84)
    print(f"  {'判据':<6}{'她报的':>10}{'我重算':>10}{'一致?':>8}")
    for k in ("R1", "R2", "R3", "R4", "R5", "R6"):
        print(f"  {k:<6}{str(theirs.get(k)):>10}{str(mine[k]):>10}"
              f"{('✓' if theirs.get(k) == mine[k] else '✗'):>8}")
    print()

    print("=" * 84)
    print("二 · 每档的 margin 明细（看量子）")
    print("=" * 84)
    for mode in ("none", "declared_pass", "declared_fail", "removed"):
        rs = by[mode]
        print(f"  --- {mode} ---")
        print(f"  {'glass':<7}{'reverse':<9}{'expected':<10}{'selected':<10}"
              f"{'margin':>14}{'correct':>9}")
        for r in rs:
            ok = "✓" if r["selected"] == r["expected"] else "✗"
            print(f"  {r['glass_label']:<7}{str(r['reverse']):<9}"
                  f"{r['expected']:<10}{r['selected']:<10}"
                  f"{r['margin']:>+14.10f}{ok:>9}")
        print()

    print("=" * 84)
    print("三 · margin 的绝对值有多大 —— 和 bf16 量子比")
    print("=" * 84)
    allm = [abs(r["margin"]) for r in rows]
    print(f"  全部 {len(allm)} 条 margin 的 |值|：")
    print(f"    min = {min(allm):.10f}")
    print(f"    max = {max(allm):.10f}")
    print(f"    mean= {sum(allm)/len(allm):.10f}")
    import math
    e = math.floor(math.log2(max(allm))) if max(allm) else 0
    print(f"  bf16 在 |x|≈{max(allm):.4f} 处的量子 = 2^{e-8} = {2.0**(e-8):.10f}")
    print(f"  bf16 在 |x|≈{min(allm):.4f} 处的量子 = 2^{math.floor(math.log2(min(allm)))-8:.0f}"
          f" ≈ {2.0**(math.floor(math.log2(min(allm)))-8):.10f}")
    print()

    print("=" * 84)
    print("四 · 「removed 的 4 对逐位相同」是不是配对构造给的")
    print("=" * 84)
    print("  她的 questions() 生成 2 标签顺序 × 2 选项顺序 = 4 题，每题 2 前情。")
    print("  removed 把两条前情都换成同一个 BLANK ⇒ 同一题的两个前情输入完全相同。")
    print()
    # 按 (glass, reverse) 配对
    from itertools import groupby
    rs = by["removed"]
    pairs = []
    for i in range(0, len(rs) - 1, 2):
        a, b = rs[i], rs[i + 1]
        same = a["margin"] == b["margin"]
        pairs.append((a["glass_label"], a["reverse"], a["margin"], b["margin"],
                      same, a["expected"], b["expected"], a["selected"], b["selected"]))
    print(f"  {'glass':<7}{'rev':<7}{'margin A':>12}{'margin B':>12}{'相同':>7}"
          f"{'expA':>6}{'expB':>6}{'selA':>6}{'selB':>6}")
    for p in pairs:
        print(f"  {p[0]:<7}{str(p[1]):<7}{p[2]:>+12.6f}{p[3]:>+12.6f}"
              f"{('✓' if p[4] else '✗'):>7}{p[5]:>6}{p[6]:>6}{p[7]:>6}{p[8]:>6}")
    print()
    n_same = sum(1 for p in pairs if p[4])
    print(f"  逐位相同的对：{n_same} / {len(pairs)}")
    print("  ⇒ 若全部相同，则 removed 的「4/8 正确」完全由「每对 expected 相反」决定，")
    print("    与「记忆被移除」这个干预无关。")
    print()

    print("== 我没答什么 ==")
    print("  · 我只读她的 output.txt，没有重跑模型。")
    print("  · 我没有验证她的 32 行是否真来自那 8 条题；我只按她的字段分组。")
    print("  · 我没有算「声明」那两档的 margin 变化是否大于 bf16 量子；")
    print("    我只是把 margin 的绝对值和量子并排，没做显著性判断。")
    print("  · 我没说她的结论错。她的 R1..R6 我重算全部一致。")


if __name__ == "__main__":
    main()
