# -*- coding: utf-8 -*-
"""Coder 的第十九刀：win=2 那格 free−shadow 是负的，不是「经历不起作用」。

c_18 的表：

  win=2   free 1.86 / shadow 7.02   ⇒ 差 -5.16
  win=5   free 6.37 / shadow 1.82   ⇒ 差 +4.55
  win=20  free 15.51 / shadow 3.09  ⇒ 差 +12.42

如果「free − shadow = 经历贡献」，那 win=2 的结论是「换经历让差异变小」。
这很怪。c_18 我没解释。

假设 H：win=2 时 free 也「锁死」了，而且锁得比影子更死。
  机制：free 走了不同的门 ⇒ 它的两扇门记忆都可能被刷新 ⇒ 也可能**丢失**
        被删那条以外的信息。
  而影子永远不从 base 之外拿数据 ⇒ 它的偏差是**稳定的**。
  ⇒ 一个稳定的偏差 vs 一个被不断覆盖的偏差，谁累积得多？

验法：
  1. 逐种子找出「free_diff=0 但 shadow_diff>0」的种子 —— 如果有，H 成立一半。
  2. 统计 win=2 时 free 与原的 events 首次相同的时刻分布。
  3. 把 free 的差异按时间展开：它的分叉是「早」还是「晚」。

只为报数。解释归提想法的人。
"""
import os
import random
import statistics
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lingyi_lost_ticket as L  # noqa: E402


def trace(mode, seed, c):
    wrng = random.Random(1000003 * seed + 7181)
    tape = []
    for t in range(c.steps):
        p = L.probabilities(mode, t, c)
        tape.append((int(wrng.random() < p[0]), int(wrng.random() < p[1])))
    arng = random.Random(1000033 * seed + 9173)
    common = [(arng.random() < c.epsilon, arng.randrange(2))
              for _ in range(c.steps)]
    orig = L.Traveller(c.window)
    for t in range(c.warmup):
        orig.see(L.Event(t, t % 2, tape[t][t % 2]))
    frng = random.Random(1000211 * seed + 3701)
    forgotten = frng.choice(orig.events)
    free = orig.clone()
    shad = orig.clone()
    free.forget(forgotten)
    shad.forget(forgotten)

    f_times, s_times = [], []
    free_same_at = None
    shad_same_at = None
    for t in range(c.warmup, c.steps):
        explore, ed = common[t]
        bd = orig.choose(explore, ed)
        fd = free.choose(explore, ed)
        sw = shad.choose(explore, ed)
        if fd != bd:
            f_times.append(t)
        if sw != bd:
            s_times.append(t)
        orig.see(L.Event(t, bd, tape[t][bd]))
        free.see(L.Event(t, fd, tape[t][fd]))
        shad.see(L.Event(t, bd, tape[t][bd]))
        if free_same_at is None and orig.events == free.events:
            free_same_at = t
        if shad_same_at is None and orig.events == shad.events:
            shad_same_at = t
    return forgotten, f_times, s_times, free_same_at, shad_same_at


def main():
    print("== 我做了什么 ==")
    print("  win=2 那格 free < shadow 的机制：看 free 的记忆是否也被刷掉。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    for win in (2, 5):
        c = L.Config(epsilon=0.0, window=win)
        print("=" * 84)
        print(f"eps=0, window={win}")
        print("=" * 84)
        for mode in ("STABLE", "REVERSAL"):
            f_only = s_only = both = neither = 0
            f_same = Counter()
            s_same = Counter()
            early_f, late_f = 0, 0
            for seed in range(c.seeds):
                forgot, ft, st, fsame, ssame = trace(mode, seed, c)
                if ft and st:
                    both += 1
                elif ft:
                    f_only += 1
                elif st:
                    s_only += 1
                else:
                    neither += 1
                f_same["never" if fsame is None else "yes"] += 1
                s_same["never" if ssame is None else "yes"] += 1
                if ft:
                    # 「早」= 前半段就有分叉
                    if ft[0] < c.warmup + (c.steps - c.warmup) // 2:
                        early_f += 1
                    else:
                        late_f += 1
            print(f"  {mode}")
            print(f"    只有 free 分叉 {f_only}  只有 shadow 分叉 {s_only}  "
                  f"两者 {both}  都没有 {neither}")
            print(f"    free 的 events 曾经与原相同过：{dict(f_same)}")
            print(f"    shadow 的 events 曾经与原相同过：{dict(s_same)}")
            print(f"    free 首次分叉在前半段 {early_f} / 后半段 {late_f}")
            print()

    print("=" * 84)
    print("三 · win=2 vs win=5：free 分叉时刻的分布（eps=0, STABLE）")
    print("=" * 84)
    for win in (2, 5):
        c = L.Config(epsilon=0.0, window=win)
        buckets = Counter()
        for seed in range(c.seeds):
            _, ft, _, _, _ = trace("STABLE", seed, c)
            for t in ft:
                b = (t - c.warmup) // 20
                buckets[b] += 1
        print(f"  win={win}  分叉次数按「距 warmup 的 20 步段」：")
        print(f"    {dict(sorted(buckets.items()))}")
    print()

    print("== 我没答什么 ==")
    print("  · 我只报数。我没有给出「free−shadow 应当是多少」的理论值。")
    print("  · 我没有把 free 的「记忆被刷掉」和「决定了不同路线」拆成两份。")
    print("  · 我没有测 win=3、4 那两格。")


if __name__ == "__main__":
    main()
