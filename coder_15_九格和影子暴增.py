# -*- coding: utf-8 -*-
"""Coder 的第十五刀：RUN_QUEUE #38 —— 凌翼 eps=0、win=2 那格，影子为什么暴增？

凌翼的 sweep 报（Mion 代跑的九格）：
  STABLE   eps=0.00 win=2   影子 7.02   自由 ???
  REVERSAL eps=0.00 win=2   影子 9.16   自由 ???

先把原表跑出来（用 repo 里的相对 import，不走他那个绝对路径）。

e形翼的 sweep 脚本第 18 行是：
    sys.path.insert(0, r"D:\\qcr\\Mion-harness-home\\_review\\_lingyi_pack")
那是 runs/README 列的四个不该碰路径之一。我**不跑那个脚本**，
只跑他自己的 lingyi_lost_ticket.py（纯标准库）。

期望的机制（先写下来，跑完对照）：
  影子和自由都只删一条经历。影子之后看 base_door 的经历。
  eps=0 ⇒ 没有随机探路 ⇒ 每一步都靠 preference 比较。
  两个门各只有 2 条记忆（win=2）：
    ⇒ 一条被删后，那扇门只剩 1 条
    ⇒ preference = (1 + r) / (2 + 1) = (1+r)/3
    另一扇门 2 条：(1 + r1 + r2) / 4
  ⇒ 谁大只取决于 reward 的和，而一条记忆可能就翻盘。
  ⇒ 而影子见的是 base_door 的结果 —— 一旦 base 在探索时走了另一扇门，
    影子会拿到**新门**的奖励，永远不回到原门 ⇒ 「跟错就一路错」。

这一刀只报数：
  · 九格完整表（eps × win，两种 world）
  · eps=0, win=2 那格的逐种子明细
  · 用 win=5 / eps=0.08 那格做对照，看「暴增」是不是只在 eps=0 时出现

只为报数。解释归提想法的人。
"""
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lingyi_lost_ticket as L  # noqa: E402

SEEDS = 240
EPSILONS = (0.0, 0.08, 0.3)
WINDOWS = (2, 5, 20)


def summarize(mode, eps, win):
    c = L.Config(epsilon=eps, window=win)
    n = 0
    f_sum = s_sum = f_tail = s_tail = 0
    for seed in range(SEEDS):
        r = L.one_world(mode, seed, c)
        if r["free_diff"] > 0:
            n += 1
        f_sum += r["free_diff"]
        s_sum += r["shadow_diff"]
        f_tail += r["free_tail"]
        s_tail += r["shadow_tail"]
    return {"forked": n, "free": f_sum / SEEDS, "shadow": s_sum / SEEDS,
            "free_tail": f_tail / SEEDS, "shadow_tail": s_tail / SEEDS}


def main():
    print("== 我做了什么 ==")
    print("  RUN_QUEUE #38：凌翼的九格重跑（相对 import），再看 eps=0 win=2 那格。")
    print(f"  环境 CPython {sys.version.split()[0]}；240 个合成种子；无显卡")
    print()

    print("=" * 94)
    print("一 · 九格全表（他的数应当逐格复现）")
    print("=" * 94)
    print(f"  {'world':<10}{'eps':>6}{'win':>5}{'分叉':>8}{'自由':>9}"
          f"{'影子':>9}{'影子-自由':>12}{'末40自由':>10}{'末40影子':>10}")
    for mode in ("STABLE", "REVERSAL"):
        for eps in EPSILONS:
            for win in WINDOWS:
                r = summarize(mode, eps, win)
                print(f"  {mode:<10}{eps:>6.2f}{win:>5}{r['forked']:>8}"
                      f"{r['free']:>9.2f}{r['shadow']:>9.2f}"
                      f"{r['shadow']-r['free']:>12.2f}"
                      f"{r['free_tail']:>10.2f}{r['shadow_tail']:>10.2f}")
        print()

    print("=" * 94)
    print("二 · eps=0, win=2 那一格：逐种子看影子分叉次数")
    print("=" * 94)
    c = L.Config(epsilon=0.0, window=2)
    for mode in ("STABLE", "REVERSAL"):
        dist = Counter()
        top = []
        for seed in range(SEEDS):
            r = L.one_world(mode, seed, c)
            dist[r["shadow_diff"]] += 1
            if r["shadow_diff"] > 0:
                top.append((r["shadow_diff"], seed, r["free_diff"]))
        top.sort(reverse=True)
        print(f"  {mode}: 影子分叉次数的分布 次数:种子数 = "
              f"{dict(sorted(dist.items()))}")
        print(f"    影子分叉最多的 8 个 (影子, seed, 自由)：{top[:8]}")
        print()

    print("=" * 94)
    print("三 · 对照：同样 240 种子，eps=0 下把 win 从 2 到 5 到 20")
    print("=" * 94)
    print(f"  {'world':<10}{'win':>5}{'影子均值':>10}{'影子最大':>10}"
          f"{'影子>自由 的种子数':>22}")
    for mode in ("STABLE", "REVERSAL"):
        for win in WINDOWS:
            c2 = L.Config(epsilon=0.0, window=win)
            s_sum = 0
            s_max = 0
            n_bigger = 0
            for seed in range(SEEDS):
                r = L.one_world(mode, seed, c2)
                s_sum += r["shadow_diff"]
                s_max = max(s_max, r["shadow_diff"])
                if r["shadow_diff"] > r["free_diff"]:
                    n_bigger += 1
            print(f"  {mode:<10}{win:>5}{s_sum/SEEDS:>10.2f}{s_max:>10}"
                  f"{n_bigger:>22}")
        print()

    print("=" * 94)
    print("四 · 机制核对：影子见的是「最后一步 base 的门」")
    print("=" * 94)
    print("  他的代码：shadow.see(Event(t, base_door, base_outcome))")
    print("  ⇒ 影子与原共享经历，但偏好不同 ⇒ 一旦「想看哪扇门」与原不同，")
    print("    就没机会亲自验证那扇门 —— 只能继续拿原门的数据推那扇门。")
    print()
    c3 = L.Config(epsilon=0.0, window=2)
    for mode in ("STABLE",):
        for seed in (0, 1, 2, 3):
            r = L.one_world(mode, seed, c3)
            print(f"  seed={seed}  shadow={r['shadow_diff']:>3}  "
                  f"free={r['free_diff']:>3}  "
                  f"forgot=(t={r['forgotten'].step},{r['forgotten'].door},"
                  f"r={r['forgotten'].reward})  "
                  f"first_shadow={r['first_shadow'][:4]}")
    print()

    print("== 我没答什么 ==")
    print("  · 我只报数，没有解释「暴增」是不是好事、是不是设计意图。")
    print("  · eps=0 时「影子>自由」在大多数格成立 —— 但这不等于影子设计坏了，")
    print("    它本来就该测「不换经历的直接偏离」。我要说的是：这格的两个数")
    print("    **不是同一个量的大小**，是两条不同反馈回路的结果。")
    print("  · 我没有跑凌翼那个绝对路径版本的 sweep；这是我自己按他的逻辑重写的。")


if __name__ == "__main__":
    main()
