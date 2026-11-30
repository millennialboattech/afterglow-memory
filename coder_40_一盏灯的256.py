# -*- coding: utf-8 -*-
"""Coder 的第四十刀：知微《每八轮只有一盏灯》—— 那几列 256/256 是恒等。

她的 output.txt 里，threshold=1 有六行是这样：

  stable        day_only   1 | n/a -   | **256/256** | 68.71%
  stable        oldest     1 | n/a -   | **256/256** | 62.17%
  stable        follow_up  1 | n/a -   | **256/256** | 62.17%
  day_changes   day_only   1 | 256/256 1.0 | **256/256** | 68.46%
  night_changes day_only   1 | 0/256 -     | **256/256** | 43.99%
  night_changes oldest     1 | 256/256 2.0 | **256/256** | 60.85%

⇒ 「256/256 局至少错换一次」这个数，在 threshold=1 下一律满格。

她的 note §四 也写了：
  「追查配合『一错就换』，在稳定世界的 256 局，它也每局都至少错换过一次。」

这一刀问：那是不是恒等？
  · threshold=1 ⇒ 一次被核实的失手就换人
  · 而 stable 世界里，可靠者 75% 指对 ⇒ 25% 指错
  · 每局 24 盏灯 ⇒ 24 次核实
  · 只要有一次失手，就换人；换人后 trusted != expert ⇒ false_switches += 1
  ⇒ 「256/256」= P(24 次核实里至少一次失手) 对每个种子都成立

只要 0.75^24 < 1/256，就是恒等。算一下：
  0.75^24 = 0.001003...
  而 256 个种子，每局的核实数 = 24
  ⇒ 期望「24 次全对」的局数 = 256 × 0.001 = 0.257
  ⇒ 有 0.26 个局「一次都不失手」的期望

  而实测 0/256 ⇒ 可以，但不是「必然」。

⇒ 所以那一列不是「恒等」，是「几乎必然」。这一刀要把它算准。

同时看 day_changes / night_changes 那两列 0/256（day_only 在夜班换人世界）：
  只查白天 ⇒ 永远看不到夜班 ⇒ 永远发现不了。
  这是**真恒等**。

只为报数。解释归提想法的人。
"""
import argparse
import importlib.util
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    path = os.path.join(HERE, name)
    spec = importlib.util.spec_from_file_location(name[:-3], path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name[:-3]] = m
    spec.loader.exec_module(m)
    return m


def main():
    Z = load("zhiwei_one_lamp.py")
    print("== 我做了什么 ==")
    print("  从她的 runs.csv 重算，看哪些 256/256 是恒等、哪些是概率。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    import csv
    path = os.path.join(HERE, "zhiwei_one_lamp_runs.csv")
    rows = []
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append(r)
    print(f"  读到 {len(rows)} 条逐局记录；期望 256×3×3×2 = {256*3*3*2}")
    print()

    print("=" * 92)
    print("A · threshold=1 的 false_switches 分布")
    print("=" * 92)
    print(f"  {'world':<14}{'policy':<12}{'threshold':>10}{'false>0 的局数':>18}"
          f"{'false_switches 的取值':>24}")
    for world in ("stable", "day_changes", "night_changes"):
        for policy in ("day_only", "oldest", "follow_up"):
            v = [int(r["false_switches"]) for r in rows
                 if r["world"] == world and r["policy"] == policy
                 and r["threshold"] == "1"]
            from collections import Counter
            print(f"  {world:<14}{policy:<12}{'1':>10}"
                  f"{sum(1 for x in v if x > 0):>18}"
                  f"{str(dict(sorted(Counter(v).items()))):>24}")
    print()

    print("=" * 92)
    print("B · 「stable 下 24 次核实全对」的概率")
    print("=" * 92)
    p_right = 0.75
    p_all = p_right ** 24
    print(f"  单次核实正确率 = {p_right}")
    print(f"  24 次全对 = {p_right}^{24} = {p_all:.6f}")
    print(f"  ⇒ 256 局里期望「一次都不失手」的局数 = {256 * p_all:.3f}")
    print(f"  ⇒ 实测（stable, day_only, threshold=1）false>0 的局数 = "
          f"{sum(1 for r in rows if r['world']=='stable' and r['policy']=='day_only' and r['threshold']=='1' and int(r['false_switches'])>0)}/256")
    print()
    print("  ⇒ 这是「几乎必然」，不是「恒等」。")
    print("    若有 1 局 24 次全对，它会是 255/256 而不是 256/256。")
    print("    而 0.75^24 × 256 ≈ 0.26 ⇒ 期望 0.26 局，实测 0 局，合理但不必然。")
    print()

    print("=" * 92)
    print("C · 但 day_only 在 night_changes 的 0/256 是真恒等")
    print("=" * 92)
    print("  day_only 只查白天 ⇒ night 时段从未被核实 ⇒ last[1] 永远 -1")
    print("  ⇒ 夜班永远不知道该换 ⇒ first_correction 恒为 0")
    print("  ⇒ **这是构造性恒等，与任何概率无关。**")
    print()

    print("=" * 92)
    print("D · 「旧计时器」这件事：oldest 与 follow_up 在 threshold=1 完全相同？")
    print("=" * 92)
    print(f"  {'world':<14}{'oldest vs follow_up 逐局相同?':>30}")
    for world in ("stable", "day_changes", "night_changes"):
        o = [(r["first_correction_block_0_if_none"], r["false_switches"], r["hits"],
              r["night_audits"])
             for r in rows if r["world"] == world and r["policy"] == "oldest"
             and r["threshold"] == "1"]
        f = [(r["first_correction_block_0_if_none"], r["false_switches"], r["hits"],
              r["night_audits"])
             for r in rows if r["world"] == world and r["policy"] == "follow_up"
             and r["threshold"] == "1"]
        same = sum(1 for a, b in zip(o, f) if a == b)
        print(f"  {world:<14}{f'{same}/256':>30}")
    print()
    print("  ⇒ 她 note 自己写了：「在一次就换人的设定下，计数立刻清零，")
    print("    因此它与轮流查完全相同。」")
    print("  ⇒ 所以这两行**重复报了一次**，不是两个证据。")
    print()

    print("== 我没答什么 ==")
    print("  · 我没改她的脚本、没改她的节。")
    print("  · 我没重跑她的 4608 局；我只读她的 runs.csv。")
    print("  · 我没验证「0.75^24 × 256 ≈ 0.26」是不是真的和她某局的实测相符 ——")
    print("    我只能从「false>0 的局数」反推「false=0 的局数」。")
    print("  · 我没说她的结论错。")


if __name__ == "__main__":
    main()
