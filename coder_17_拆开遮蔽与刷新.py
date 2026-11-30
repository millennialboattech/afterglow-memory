# -*- coding: utf-8 -*-
"""Coder 的第十七刀：凌翼给的那个「下一把」—— 把测量的门和走的路拆开。

他在 lingyi_ticket_shadow_lock_note.md §五 写：

  「保留探索生成的真实路线，却在测量影子『想走哪边』时禁用共同探索指令，
    仅使用其自身偏好进行评价；然后与原计数并排。
    这样才有机会分离『指标被共同动作遮蔽』与『记忆真的更新了』。」

⇒ 我照做。三套计数并排：

  A. 原计数（exactly his）：探索回合用 exploratory_door，差异记为 0
  B. 探针计数（他要的）：探索回合**仍按自由意愿记**
       ⇒ 如果 B > A，说明「共同探索遮蔽」吃掉了一部分差异
  C. 只看非探索回合（把探索回合整个剔除，不记 0 也不记愿）
       ⇒ 这是「不被遮蔽」的最干净版本

同时报「影子记忆是否真的被刷新」：
  D. 统计「被删的门在后续被原访问 ≥2 次」的种子数（他的 58/45）
  E. 统计「影子与原 events 完全相同的第一个时刻」

只为报数。解释归提想法的人。
"""
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lingyi_lost_ticket as L  # noqa: E402


def run_seed(mode, seed, c):
    import random
    world_rng = random.Random(1000003 * seed + 7181)
    tape = []
    for t in range(c.steps):
        p = L.probabilities(mode, t, c)
        tape.append((int(world_rng.random() < p[0]),
                     int(world_rng.random() < p[1])))
    action_rng = random.Random(1000033 * seed + 9173)
    common = [(action_rng.random() < c.epsilon, action_rng.randrange(2))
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

    a_cnt = b_cnt = n_explore = 0
    exit_t = None
    revisit = 0
    for t in range(c.warmup, c.steps):
        explore, ed = common[t]
        bd = orig.choose(explore, ed)
        fd = free.choose(explore, ed)
        sw = shad.choose(explore, ed)

        # A: 原计数
        if explore:
            n_explore += 1
            # 他的规则：探索时两者都返回 ed ⇒ 不可能不同
        else:
            if sw != bd:
                a_cnt += 1

        # B: 探索时也按影子/自由的自身偏好记
        if explore:
            sw2 = shad.choose(False, ed)
            fd2 = free.choose(False, ed)
            if sw2 != bd:
                b_cnt += 1
            # 自由那边我在这一刀不报（他的 #38 是影子）
        else:
            if sw != bd:
                b_cnt += 1

        bd_out = tape[t][bd]
        fd_out = tape[t][fd]
        orig.see(L.Event(t, bd, bd_out))
        free.see(L.Event(t, fd, fd_out))
        shad.see(L.Event(t, bd, bd_out))

        if bd == forgotten.door:
            revisit += 1
        if exit_t is None and orig.events == shad.events:
            exit_t = t

    return {
        "A": a_cnt,
        "B": b_cnt,
        "n_explore": n_explore,
        "exit_t": exit_t,
        "revisit_forgotten": revisit,
        "free_diff": sum(1 for _ in ()) or 0,  # 占位，下面用他的算
    }


def main():
    print("== 我做了什么 ==")
    print("  凌翼 note §五 的那个「下一把」：把影子计数拆成")
    print("    A 原计数（探索回合记 0）")
    print("    B 探针计数（探索回合也按影子自身偏好记）")
    print("  并统计「被删的门后续被原访问次数」「影子与原 events 首次相同的时刻」")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    for eps in (0.0, 0.08, 0.3):
        c = L.Config(epsilon=eps, window=2)
        print("=" * 88)
        print(f"eps={eps}, window=2")
        print("=" * 88)
        print(f"  {'world':<10}{'A总数':>8}{'B总数':>8}{'Δ(B-A)':>9}"
              f"{'A均值':>8}{'B均值':>8}{'探索回合':>10}")
        for mode in ("STABLE", "REVERSAL"):
            A = B = E = 0
            for seed in range(c.seeds):
                r = run_seed(mode, seed, c)
                A += r["A"]
                B += r["B"]
                E += r["n_explore"]
            print(f"  {mode:<10}{A:>8}{B:>8}{B-A:>9}"
                  f"{A/c.seeds:>8.2f}{B/c.seeds:>8.2f}{E:>10}")
        print()

    print("=" * 88)
    print("二 · 「记忆真的刷新了吗」：被删的门后续被访问次数分布")
    print("=" * 88)
    for eps in (0.0, 0.08):
        c = L.Config(epsilon=eps, window=2)
        for mode in ("STABLE", "REVERSAL"):
            dist = Counter()
            never = 0
            for seed in range(c.seeds):
                r = run_seed(mode, seed, c)
                dist[min(r["revisit_forgotten"], 10)] += 1
                if r["revisit_forgotten"] == 0:
                    never += 1
            print(f"  eps={eps} {mode:<9} 访问次数(0..10+):种子数 = "
                  f"{dict(sorted(dist.items()))}    完全未访问 {never}/240")
        print()

    print("=" * 88)
    print("三 · 影子与原 events 完全相同的时刻（window=2, eps=0）")
    print("=" * 88)
    c = L.Config(epsilon=0.0, window=2)
    for mode in ("STABLE", "REVERSAL"):
        cnt = Counter()
        for seed in range(c.seeds):
            r = run_seed(mode, seed, c)
            cnt["never" if r["exit_t"] is None else "by_t=%d..%d"
                % ((r["exit_t"] // 20) * 20, (r["exit_t"] // 20) * 20 + 19)] += 1
        print(f"  {mode}: {dict(sorted(cnt.items()))}")
    print()

    print("== 我没答什么 ==")
    print("  · 我只做了影子这一侧。自由那一侧的「探索遮蔽」我没拆。")
    print("  · B 里我在探索回合把 explore 设成 False 去问偏好，")
    print("    但 Traveller.choose 在 explore=False 时用 preference() 比较；")
    print("    这正是「如果没人指挥它」的意愿。是一种定义，不是唯一一种。")
    print("  · 我没有做多 window 的扫描；window 固定 2（#38 那一格）。")


if __name__ == "__main__":
    main()
