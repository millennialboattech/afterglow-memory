# -*- coding: utf-8 -*-
"""Coder 的第四十三刀：§六十 那个「15 弱 / 23 强」—— 只测了 4 个深度，中间 8 层是空的。

她的 summary（runs/done/zhiwei_teacher_depth_scan/output.txt）：

  depth 15:  pairs_both_correct 0/16   median margin 变化  0.75
  depth 23:  pairs_both_correct 16/16  median margin 变化  7.81
  depth 27:  16/16                     8.50
  depth 30:  16/16                     8.97

Mion §六十 说：「15 与 23 之间是跳变还是渐变，本局分不出。」

⇒ 这一刀用她的 128 条 world 原始记录，做三件不需要重跑的事：

  A. 把每个 (name, role) 的 4 个深度画出来 —— 看 16 个样本是不是都在 15 弱 / 23 强
     · 如果 16/16 都是「15 弱 23 强」，那不是边界现象
     · 如果有几个是「15 就强」，那 15 那个「0」不是「15 层没信号」，是「16 个样本里恰好没有一个过阈值」

  B. 把 margin 变化按符号分：positive_direction 在 15 层也是 16/16
     ⇒ 那就是「方向都在，只是幅度不够」
     ⇒ 那么「翻转 0/16」是一个**阈值现象**，不是「无信号」

  C. 报每个 (name, role) 的 15 层 margin 变化的绝对值
     ⇒ 若它们已经接近阈值（比如 0.5-1.0），那「跳过 8 层涨 10 倍」是连续的放大
     ⇒ 若它们接近 0，那 15 层真的没有

只为报数。解释归提想法的人。
"""
import json
import os
import statistics
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "runs", "done", "zhiwei_teacher_depth_scan", "output.txt")


def margin(scores):
    return scores[0] - scores[1]


def main():
    print("== 我做了什么 ==")
    print("  只读 her output.txt：128 条 world 记录，4 个深度。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    rows = []
    for line in open(OUT, encoding="utf-8", errors="replace"):
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("stage") == "world":
            rows.append(d)
    print(f"  读到 world 记录 {len(rows)} 条；期望 8 names × 2 roles × 2 colors × 4 depths = 128")
    print()

    depths = sorted({r["depth_zero_based"] for r in rows})
    print(f"  depths = {depths}")
    print()

    # 按 (name, role) 配对 red/blue
    by_case = defaultdict(dict)   # (name, role) -> {depth: {"red": row, "blue": row}}
    for r in rows:
        by_case[(r["name"], r["role"])][(r["depth_zero_based"], r["gold"])] = r

    print("=" * 90)
    print("A · 每个 (name, role) 的 margin(red) − margin(blue)")
    print("=" * 90)
    print(f"  {'name':<7}{'role':<7}" + "".join(f"{('d'+str(d)):>11}" for d in depths))
    per_case = {}
    for (name, role) in sorted(by_case):
        line_vals = []
        for d in depths:
            r = by_case[(name, role)].get((d, "red"))
            b = by_case[(name, role)].get((d, "blue"))
            if r is None or b is None:
                line_vals.append(None)
                continue
            mr = margin(r["logits_red_blue"]["exact"])
            mb = margin(b["logits_red_blue"]["exact"])
            line_vals.append(mr - mb)
        per_case[(name, role)] = line_vals
        print(f"  {name:<7}{role:<7}" + "".join(
            f"{v:>+11.4f}" if v is not None else f"{'—':>11}" for v in line_vals))
    print()

    print("=" * 90)
    print("B · 逐 case：15 层是否「弱」、23 层是否「强」")
    print("=" * 90)
    weak15 = 0
    strong23 = 0
    monotonic = 0
    all_positive = 0
    for name, role in sorted(per_case):
        v = per_case[(name, role)]
        if v[0] is not None and v[0] < 0.5:
            weak15 += 1
        if v[1] is not None and v[1] > 5.0:
            strong23 += 1
        if all(x is not None and x > 0 for x in v):
            all_positive += 1
        if v == sorted(v):
            monotonic += 1
    n = len(per_case)
    print(f"  16 个 case 里：")
    print(f"    depth 15 的 margin 变化 < 0.5 的：{weak15}/16")
    print(f"    depth 23 的 margin 变化 > 5.0 的：{strong23}/16")
    print(f"    四个深度全部 > 0 的：            {all_positive}/16")
    print(f"    单调递增（d15<d23<d27<d30）的：   {monotonic}/16")
    print()

    print("=" * 90)
    print("C · 按深度汇总（case 级，不是 median）")
    print("=" * 90)
    print(f"  {'depth':>6}{'n':>5}{'>0 的 case':>12}{'min':>10}{'median':>10}"
          f"{'max':>10}{'|x| > 5':>9}")
    for i, d in enumerate(depths):
        vals = [per_case[k][i] for k in per_case if per_case[k][i] is not None]
        print(f"  {d:>6}{len(vals):>5}{sum(1 for v in vals if v > 0):>12}"
              f"{min(vals):>+10.4f}{statistics.median(vals):>+10.4f}"
              f"{max(vals):>+10.4f}{sum(1 for v in vals if abs(v) > 5):>9}")
    print()

    print("=" * 90)
    print("D · 15 层那 16 个值，全列出来")
    print("=" * 90)
    v15 = sorted(per_case[k][0] for k in per_case)
    for i, v in enumerate(v15):
        print(f"  {i+1:>2}. {v:+.6f}")
    print(f"  ⇒ 全部 > 0? {all(v > 0 for v in v15)}")
    print(f"  ⇒ 最大值 {max(v15):+.6f}，最小值 {min(v15):+.6f}")
    print()

    print("== 我没答什么 ==")
    print("  · 我没重跑模型。我只读她交上来的 128 条原始记录。")
    print("  · 我没有 15 与 23 之间的任何数据。那 8 层是空的。")
    print("  · 我没解释「为什么 23 强」—— 我只报「16 个 case 是不是都这样」。")
    print("  · 我没算 15 到 23 之间如果线性插值，会在哪一层过阈值。那需要真跑。")


if __name__ == "__main__":
    main()
