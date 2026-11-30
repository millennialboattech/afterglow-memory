# -*- coding: utf-8 -*-
"""Coder 的第十六刀：#38 那个「影子暴增」不是影子变强，是自由塌了。

c_15 的九格表里，eps=0 win=2 那一格：

  STABLE   分叉 108   自由 1.86   影子 7.02   （影子-自由 = +5.16）
  REVERSAL 分叉 108   自由 1.86   影子 9.16   （影子-自由 = +7.30）

而同一 eps 换 win=5：

  STABLE   分叉 102   自由 6.37   影子 1.82   （影子-自由 = -4.55）

⇒ 影子从 7.02 掉到 1.82，但**自由同时从 1.86 涨到 6.37**。
⇒ 「影子暴增」有两个可能：
    (A) 影子的反馈回路变强了
    (B) 自由的反馈回路被压死了，于是影子在「相对」上显得高
⇒ 而绝对值上 7.02 > 1.82，所以 (B) 不足以解释 —— 影子本身确实涨了。

这一刀把两个回路拆开：
  1. 影子的 7.02 里，有多少来自「少数种子爆表」（长尾）？
     ⇒ 给 0/1/2..5/6..20/>20 的分箱均值贡献。
  2. win=2 时「影子跟错就一路错」的机制能不能直接看到？
     ⇒ 打印几个 seed 的逐步 count，看 base 是否已经换门。
  3. 如果 win 改成 3、4，曲线是断崖还是渐变？

只为报数。解释归提想法的人。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lingyi_lost_ticket as L  # noqa: E402

SEEDS = 240


def bucket(v):
    if v == 0:
        return "0"
    if v == 1:
        return "1"
    if v <= 5:
        return "2-5"
    if v <= 20:
        return "6-20"
    return ">20"


def main():
    print("== 我做了什么 ==")
    print("  1) 影子 7.02 的构成：按分箱算贡献")
    print("  2) win = 2,3,4,5,7,10 曲线")
    print("  3) 逐步看几个 seed：base 什么时候换了门")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    print("=" * 82)
    print("一 · eps=0, win=2：影子、自由分叉次数的分箱贡献")
    print("=" * 82)
    c = L.Config(epsilon=0.0, window=2)
    for mode in ("STABLE", "REVERSAL"):
        s_b = {"0": [0, 0], "1": [0, 0], "2-5": [0, 0], "6-20": [0, 0], ">20": [0, 0]}
        f_b = {k: [0, 0] for k in s_b}
        for seed in range(SEEDS):
            r = L.one_world(mode, seed, c)
            s_b[bucket(r["shadow_diff"])][0] += 1
            s_b[bucket(r["shadow_diff"])][1] += r["shadow_diff"]
            f_b[bucket(r["free_diff"])][0] += 1
            f_b[bucket(r["free_diff"])][1] += r["free_diff"]
        print(f"  {mode}")
        print(f"    {'分箱':<7}{'影子种子数':>11}{'影子总量':>10}{'占总均值':>10}"
              f"   |{'自由种子数':>11}{'自由总量':>10}{'占总均值':>10}")
        for k in ("0", "1", "2-5", "6-20", ">20"):
            print(f"    {k:<7}{s_b[k][0]:>11}{s_b[k][1]:>10}"
                  f"{s_b[k][1]/SEEDS:>10.2f}   |"
                  f"{f_b[k][0]:>11}{f_b[k][1]:>10}{f_b[k][1]/SEEDS:>10.2f}")
        print()

    print("=" * 82)
    print("二 · 曲线：eps=0，win = 2,3,4,5,7,10")
    print("=" * 82)
    print(f"  {'win':<5}{'world':<10}{'分叉':>8}{'自由':>9}{'影子':>9}"
          f"{'影子-自由':>12}{'影子最大':>10}")
    for win in (2, 3, 4, 5, 7, 10):
        for mode in ("STABLE", "REVERSAL"):
            cc = L.Config(epsilon=0.0, window=win)
            n = f = s = smax = 0
            for seed in range(SEEDS):
                r = L.one_world(mode, seed, cc)
                if r["free_diff"] > 0:
                    n += 1
                f += r["free_diff"]
                s += r["shadow_diff"]
                smax = max(smax, r["shadow_diff"])
            print(f"  {win:<5}{mode:<10}{n:>8}{f/SEEDS:>9.2f}{s/SEEDS:>9.2f}"
                  f"{(s-f)/SEEDS:>12.2f}{smax:>10}")
    print()

    print("=" * 82)
    print("三 · eps=0, win=2，seed=1（影子 37 / 自由 1）逐步看")
    print("=" * 82)
    print("  （用他的 one_world 内部同样的种子推导，只多打几行）")
    seed = 1
    cc = L.Config(epsilon=0.0, window=2)
    mode = "STABLE"
    import random
    world_rng = random.Random(1000003 * seed + 7181)
    tape = []
    for t in range(cc.steps):
        p = L.probabilities(mode, t, cc)
        tape.append((int(world_rng.random() < p[0]),
                     int(world_rng.random() < p[1])))
    action_rng = random.Random(1000033 * seed + 9173)
    common_explore = [(action_rng.random() < cc.epsilon,
                       action_rng.randrange(2)) for _ in range(cc.steps)]
    original = L.Traveller(cc.window)
    for t in range(cc.warmup):
        door = t % 2
        original.see(L.Event(t, door, tape[t][door]))
    fork_rng = random.Random(1000211 * seed + 3701)
    forgotten = fork_rng.choice(original.events)
    free = original.clone()
    shadow = original.clone()
    free.forget(forgotten)
    shadow.forget(forgotten)
    print(f"  被删：t={forgotten.step} door={forgotten.door} r={forgotten.reward}")
    print(f"  {'t':<5}{'base':>5}{'free':>5}{'shad':>5}"
          f"{'orig_events':>26}{'shadow_events':>26}")
    for t in range(cc.warmup, cc.warmup + 26):
        explore, ed = common_explore[t]
        bd = original.choose(explore, ed)
        fd = free.choose(explore, ed)
        sd = shadow.choose(explore, ed)
        oe = ",".join(f"{e.door}{e.reward}" for e in original.events)
        se = ",".join(f"{e.door}{e.reward}" for e in shadow.events)
        mark = "" if sd == bd else "  ←影子想走另一条"
        print(f"  {t:<5}{bd:>5}{fd:>5}{sd:>5}{oe:>26}{se:>26}{mark}")
        original.see(L.Event(t, bd, tape[t][bd]))
        free.see(L.Event(t, fd, tape[t][fd]))
        shadow.see(L.Event(t, bd, tape[t][bd]))
        if t - cc.warmup >= 20:
            break
    print()

    print("== 我没答什么 ==")
    print("  · 我只报数。我没有说 win=2 那格是「设计缺陷」或「正确结果」。")
    print("  · 我没有解释为什么影子在 win=20 又回升到 3.09/3.70 —— 长尾种子我没逐个看。")
    print("  · 我没有测别的 epsilon 下这个曲线是否也这样折返。")


if __name__ == "__main__":
    main()
