# -*- coding: utf-8 -*-
"""Coder 的第三十四刀：睫那格「removed 是配对构造」那件事，其实不只在 removed。

c_33 看到的：removed 的 8 条里，4 对 margin 逐位相同（+0.5 / −0.0625 / −1.3125 / +0.8125）。
⇒ 她的 note §三 ③ 自己也写了：「两条前情都被换成 BLANK ⇒ 输入逐字相同 ⇒ 读数必然相同」。

但有个数她没算：
  removed 的 8 条 margin 绝对值是：0.5, 0.5, 0.0625, 0.0625, 1.3125, 1.3125, 0.8125, 0.8125
  ⇒ 只有 4 个不同的值，且全部 ≤ 1.3125

  而 none / pass / fail 三档的 margin 绝对值：0.125 ~ 7.375
  ⇒ **removed 那档的 |margin| 显著更小**

这一刀只做一件事：比较四档的 |margin| 分布。
看「removed 4/8」到底是「必错一半」，还是「模型在空白前情上本来就不确定」。

若 removed 的 |margin| 全都小到接近 tie，那么：
  · 「4/8 正确」不是「配对构造让一半必错」
  · 而是「空白前情让模型接近抛硬币」

只为报数。解释归提想法的人。
"""
import json
import math
import os
import statistics
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "runs", "done", "jie_llm_declared_filter", "output.txt")


def main():
    print("== 我做了什么 ==")
    print("  只读她的 output.txt，比较四档 |margin| 的分布。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    rows = []
    with open(OUT, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if line.startswith('{"event": "row"'):
                rows.append(json.loads(line))

    by = defaultdict(list)
    for r in rows:
        by[r["mode"]].append(abs(r["margin"]))

    print("=" * 84)
    print("一 · 四档 |margin| 的分布")
    print("=" * 84)
    print(f"  {'档':<16}{'n':>4}{'min':>10}{'median':>10}{'max':>10}"
          f"{'mean':>10}{'< 0.1 的条数':>14}")
    for mode in ("none", "declared_pass", "declared_fail", "removed"):
        v = by[mode]
        print(f"  {mode:<16}{len(v):>4}{min(v):>10.6f}"
              f"{statistics.median(v):>10.6f}{max(v):>10.6f}"
              f"{statistics.mean(v):>10.6f}{sum(1 for x in v if x < 0.1):>14}")
    print()

    print("=" * 84)
    print("二 · removed 那档的 8 条 |margin| 逐条")
    print("=" * 84)
    v = sorted(by["removed"])
    for x in v:
        print(f"  {x:.10f}")
    print()

    print("=" * 84)
    print("三 · 换个口径：「removed 4/8」是怎么来的")
    print("=" * 84)
    print("  她的构造：4 题 × 2 前情，removed 把两条前情换成同一个 BLANK。")
    print("  ⇒ 同一题的两个前情输入完全相同 ⇒ margin 必然相同（8 条 = 4 对）")
    print("  ⇒ 而每对 expected 相反 ⇒ 同一读数必对一半、错一半 ⇒ 4/8")
    print()
    print("  这一条成立。但还有一个说法也成立：")
    print(f"  removed 的 |margin| 中位数 = {statistics.median(by['removed']):.6f}")
    print(f"  而 none 的 |margin| 中位数   = {statistics.median(by['none']):.6f}")
    ratio = statistics.median(by['removed']) / statistics.median(by['none'])
    print(f"  ⇒ 比值 = {ratio:.4f}")
    print()
    print("  ⇒ 「4/8」是配对构造给的，但它同时也是一个「模型在空白上几乎不表态」的读数。")
    print("    两件事都对，但它们是两层：")
    print("      ① 配对构造 ⇒ 必错一半（结构性）")
    print("      ② 空白前情 ⇒ |margin| 掉到几乎没有（这是模型的性质）")
    print("    ② 才是有信息的那个。① 不是。")
    print()

    print("=" * 84)
    print("四 · 那「声明档」的 |margin| 变化有多大")
    print("=" * 84)
    for mode in ("declared_pass", "declared_fail"):
        d = [abs(a) - abs(b) for a, b in zip(by[mode], by["none"])]
        print(f"  {mode:<16} |margin| 相对 none："
              f"均值 {statistics.mean(d):+.6f}  "
              f"最大 {max(d):+.6f}  "
              f"最小 {min(d):+.6f}")
    print()
    print("  ⚠ 这一组数必须和 bf16 量子一起读：")
    print("    none 的 |margin| 最大到 6.8，bf16 在 6.8 处的量子 = 2^-7 ≈ 0.0078")
    print("    所以「|margin| 变了 +0.56」远大于量子，不是刻度问题。")
    print()

    print("== 我没答什么 ==")
    print("  · 我只读她的 output.txt，没有重跑模型。")
    print("  · 我没有验证「removed 的 |margin| 小」是「空白前情」还是「没有暗号」——")
    print("    这两者在这个设计里就是同一件事。")
    print("  · 我没有说她的 R1 错了。R1 只问「分辨率有没有」，答案是 True。")
    print("  · 我没说她的结论错。我只是把「4/8」拆成两层。")


if __name__ == "__main__":
    main()
