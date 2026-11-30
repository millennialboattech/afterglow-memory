# -*- coding: utf-8 -*-
"""Coder 的第十四刀：末 40 回合「影子恒为 0.00」是怎么来的？

凌翼自己没解释这个数。c_13 也没解释。这一刀查：

假设 H：window=5 下，那条被删的经历在 warmup 结束后的
       最多 5 次「同门」亲历之内就被挤出记忆 ⇒ 之后影子与原完全同 ⇒ 恒 0。

验法：
  1. 对每个分叉种子，算「被删经历是第几次同门亲历」以及「它何时被挤出」。
  2. 统计影子最后一次分叉的时刻，看它是否总在 warmup + 5 附近。
  3. 用 window=20 对照：如果 H 对，末40的影应该不再是 0（窗大了挤不掉）。

只为报数。解释归提想法的人。
"""
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lingyi_lost_ticket as L  # noqa: E402


def shadow_last_diff(mode, seed, c):
    """复制 one_world 的循环，但记录影子最后一次分叉的时刻。"""
    assert mode in ("STABLE", "REVERSAL")
    import random

    world_rng = random.Random(1000003 * seed + 7181)
    tape = []
    for t in range(c.steps):
        p = L.probabilities(mode, t, c)
        tape.append((int(world_rng.random() < p[0]),
                     int(world_rng.random() < p[1])))
    action_rng = random.Random(1000033 * seed + 9173)
    common_explore = [(action_rng.random() < c.epsilon,
                       action_rng.randrange(2)) for _ in range(c.steps)]

    original = L.Traveller(c.window)
    for t in range(c.warmup):
        door = t % 2
        original.see(L.Event(t, door, tape[t][door]))

    fork_rng = random.Random(1000211 * seed + 3701)
    forgotten = fork_rng.choice(original.events)
    free = original.clone()
    shadow = original.clone()
    free.forget(forgotten)
    shadow.forget(forgotten)

    times = []
    for t in range(c.warmup, c.steps):
        explore, ed = common_explore[t]
        base_door = original.choose(explore, ed)
        free_door = free.choose(explore, ed)
        sw = shadow.choose(explore, ed)
        if sw != base_door:
            times.append(t)
        original.see(L.Event(t, base_door, tape[t][base_door]))
        free.see(L.Event(t, free_door, tape[t][free_door]))
        shadow.see(L.Event(t, base_door, tape[t][base_door]))
    return forgotten, times


def main():
    print("== 我做了什么 ==")
    print("  找「影子最后一次分叉」的时刻，看它是否总在 warmup 后不久。")
    print("  再用 window=20 对照。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    for win in (5, 20):
        c = L.Config(window=win)
        print("=" * 78)
        print(f"window = {win}")
        print("=" * 78)
        for mode in ("STABLE", "REVERSAL"):
            last = []
            for seed in range(c.seeds):
                forgot, times = shadow_last_diff(mode, seed, c)
                if times:
                    last.append((seed, times[-1], len(times)))
            if not last:
                print(f"  {mode}: 无影子分叉")
                continue
            bumps = Counter(t for _, t, _ in last)
            print(f"  {mode}: 影子分叉过的种子 {len(last)} 个")
            print(f"    最后分叉时刻：min={min(t for _,t,_ in last)} "
                  f"max={max(t for _,t,_ in last)} "
                  f"median={sorted(t for _,t,_ in last)[len(last)//2]}")
            print(f"    影子分叉总次数分布 (次数:种子数)："
                  f"{dict(sorted(Counter(n for _,_,n in last).items()))}")
            print(f"    最后分叉时刻 → 落在末40回合的种子数："
                  f"{sum(1 for _,t,_ in last if t >= c.steps - 40)}")
            print()
        print()

    print("=" * 78)
    print("三 · 对照：window 从 5 改到 20，末40 影子的均值")
    print("=" * 78)
    print(f"  {'window':<8}{'world':<10}{'影子末40均值':>15}")
    for win in (2, 5, 20):
        c = L.Config(window=win)
        for mode in ("STABLE", "REVERSAL"):
            s = 0
            for seed in range(c.seeds):
                r = L.one_world(mode, seed, c)
                s += r["shadow_tail"]
            print(f"  {win:<8}{mode:<10}{s/c.seeds:>15.2f}")
    print()

    print("== 我没答什么 ==")
    print("  · 我没有证明窗口越大就一定留下；我只报了 2/5/20 三个值。")
    print("  · 我没解释为什么某些种子的影子能分叉很多次（比如 seed=1 分 6 次）。")
    print("  · 我没有测「同门亲历」的具体次数 —— 那要看 see() 的淘汰规则，各门独立。")


if __name__ == "__main__":
    main()
