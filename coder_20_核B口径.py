# -*- coding: utf-8 -*-
"""Coder 的第十九刀：Mion 的 B 口径有一处和我的定义不同，我先核再谈。

我 §C7 的 B 定义（写在 coder_17 里）：

    if explore:
        free_pref   = free.choose(False, 0)
        shadow_pref = shadow.choose(False, 0)
    else:
        free_pref   = free_door
        shadow_pref = shadow_would
    if free_pref != base_door: free_B += 1

Mion 的 v33 写的是：

    if explore:
        free_pref = free.choose(False, 0)
        shadow_pref = shadow.choose(False, 0)
    ...

⇒ 看这一段，两者「看似」相同。但有一处不同的可能：

  ⚠ 我的 coder_17 里 base_door 是 `orig.choose(explore, ed)`，
    Mion 的 v33 里也是 `original.choose(explore, ed)`。
  ⚠ 而 B 是「pref != base_door」——探索回合 base_door == exploratory_door，
    所以 B 在探索回合的比较对象是 exploratory_door，不是 base 的偏好。

这一刀要核三件事：
  1. 用我的 coder_17 定义重跑，看 free_B 是否等于 8.47（他说的是 8.47）。
  2. 如果不等，差在哪一回合。
  3. 另一个可能的分歧：我的 coder_17 里 shadow_pref 在非探索回合用的是
     `sw`（= shadow.choose(explore, ed)），Mion 用的是 `shadow_would`（同）。
     这部分应当相同。

只为报数。解释归提想法的人。
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lingyi_lost_ticket as L  # noqa: E402

SEEDS = 240


def run_world(mode, seed, c):
    world_rng = random.Random(1000003 * seed + 7181)
    tape = []
    for t in range(c.steps):
        p = L.probabilities(mode, t, c)
        tape.append((int(world_rng.random() < p[0]),
                     int(world_rng.random() < p[1])))
    action_rng = random.Random(1000033 * seed + 9173)
    common = [(action_rng.random() < c.epsilon, action_rng.randrange(2))
              for _ in range(c.steps)]
    original = L.Traveller(c.window)
    for t in range(c.warmup):
        original.see(L.Event(t, t % 2, tape[t][t % 2]))
    fork_rng = random.Random(1000211 * seed + 3701)
    forgotten = fork_rng.choice(original.events)
    free = original.clone()
    shadow = original.clone()
    free.forget(forgotten)
    shadow.forget(forgotten)

    free_A = free_B = free_B2 = 0
    shadow_A = shadow_B = shadow_B2 = 0

    for t in range(c.warmup, c.steps):
        explore, ed = common[t]
        base_door = original.choose(explore, ed)
        free_door = free.choose(explore, ed)
        shadow_would = shadow.choose(explore, ed)

        if free_door != base_door:
            free_A += 1
        if shadow_would != base_door:
            shadow_A += 1

        # B 定义 1（我的 coder_17 / Mion v33）：和 base_door 比
        if explore:
            fp = free.choose(False, 0)
            sp = shadow.choose(False, 0)
        else:
            fp = free_door
            sp = shadow_would
        if fp != base_door:
            free_B += 1
        if sp != base_door:
            shadow_B += 1

        # B 定义 2：探索回合和「base 的自身偏好」比，而不是和 ed 比
        if explore:
            bp = original.choose(False, 0)
            if fp != bp:
                free_B2 += 1
            if sp != bp:
                shadow_B2 += 1
        else:
            if free_door != base_door:
                free_B2 += 1
            if shadow_would != base_door:
                shadow_B2 += 1

        base_out = tape[t][base_door]
        free_out = tape[t][free_door]
        original.see(L.Event(t, base_door, base_out))
        free.see(L.Event(t, free_door, free_out))
        shadow.see(L.Event(t, base_door, base_out))

    return dict(free_A=free_A, free_B=free_B, free_B2=free_B2,
                shadow_A=shadow_A, shadow_B=shadow_B, shadow_B2=shadow_B2)


def main():
    print("== 我做了什么 ==")
    print("  1) 用我的定义重跑 free_B，核对 Mion 报的 8.47")
    print("  2) 另给一个 B 变体：探索回合和 base 的自身偏好比，而不是和 ed 比")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    for eps in (0.0, 0.08, 0.3):
        c = L.Config(epsilon=eps, window=2)
        print("=" * 92)
        print(f"eps={eps}, window=2")
        print("=" * 92)
        print(f"  {'world':<10}{'A_free':>9}{'B_free':>9}{'B2_free':>9}"
              f"{'A_shad':>9}{'B_shad':>9}{'B2_shad':>9}")
        for mode in ("STABLE", "REVERSAL"):
            agg = dict(free_A=0.0, free_B=0.0, free_B2=0.0,
                       shadow_A=0.0, shadow_B=0.0, shadow_B2=0.0)
            for seed in range(SEEDS):
                r = run_world(mode, seed, c)
                for k in agg:
                    agg[k] += r[k]
            print(f"  {mode:<10}{agg['free_A']/SEEDS:>9.2f}{agg['free_B']/SEEDS:>9.2f}"
                  f"{agg['free_B2']/SEEDS:>9.2f}{agg['shadow_A']/SEEDS:>9.2f}"
                  f"{agg['shadow_B']/SEEDS:>9.2f}{agg['shadow_B2']/SEEDS:>9.2f}")
        print()

    print("== 我没答什么 ==")
    print("  · 我只核 B 的两种比较对象，没核 B 的其它细节。")
    print("  · 我没有改 Mion 的脚本，也没改凌翼的。")


if __name__ == "__main__":
    main()
