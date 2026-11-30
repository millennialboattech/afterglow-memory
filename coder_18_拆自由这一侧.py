# -*- coding: utf-8 -*-
"""Coder 的第十八刀：§C7 只拆了影子。这一刀拆自由。

§C7 的结果（影子这一侧）：
  A（原计数，探索回合记 0）   eps=0.08 → 1.54
  B（探索回合也按自身意愿记） eps=0.08 → 8.23
  ⇒ 遮蔽贡献 +1605

自由那一侧我去看了代码，发现它**不适用 A/B 的二分**：

    base_door = original.choose(explore, exploratory_door)
    free_door = free.choose(explore, exploratory_door)
    if free_door != base_door: free_disagreements.append(t)

⇒ 探索回合时两者都返回 exploratory_door ⇒ free_door == base_door ⇒ 不记。
⇒ 所以自由的 free_diff **天生已经剔除了探索回合**。
⇒ 它和影子 A 是同一个口径。

那么：影子 A（1.54）和自由（4.24）可以直接比吗？
  影子   = 同经历 + 只看不选
  自由   = 不同经历 + 真的选

这一刀要问的第一个问题（§C7 §六 我自己记的「没答」）：
  「自由的 4.24 里有多少是遮蔽」——答案是：已经剔完了，遮蔽为 0。
  但既然两者同口径，**能不能把 4.24 − 1.54 = 2.70 当成「经历贡献」？**
  凌翼 note 说是，我 §C5 也写过 3.25。

这一刀验一件事：**这个减法成立吗？**
  如果成立，那么「关掉探索（eps=0）」时两者之差应当仍在。
  如果不成立，差值应当随 eps 变。

只为报数。解释归提想法的人。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lingyi_lost_ticket as L  # noqa: E402

SEEDS = 240


def summarize(mode, eps, win):
    c = L.Config(epsilon=eps, window=win)
    f = s = 0
    n_f = 0
    for seed in range(SEEDS):
        r = L.one_world(mode, seed, c)
        f += r["free_diff"]
        s += r["shadow_diff"]
        if r["free_diff"] > 0:
            n_f += 1
    return f / SEEDS, s / SEEDS, n_f


def main():
    print("== 我做了什么 ==")
    print("  1) 确认自由的 free_diff 已剔除探索回合（读代码 + 实测）")
    print("  2) 看 free − shadow 这个差随 eps / win 是否稳定")
    print("  3) 逐种子配对：同一 seed 的 free 与 shadow 谁大")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    # ---------- 1. 探索回合里 free 与 base 真的相同吗 ----------
    print("=" * 84)
    print("一 · 探索回合里，free_door == base_door 吗（代码上应当恒等）")
    print("=" * 84)
    print("  他的 choose():")
    print("    if explore: return exploratory_door")
    print("  ⇒ explore=True 时三人都返回同一个数 ⇒ free_diff 天生不含探索回合")
    print()
    print("  实测对照：把 explored 回合强行算进去会发生什么？")
    print(f"  {'eps':>6}{'探索回合':>10}{'其中 free!=base':>18}")
    for eps in (0.08, 0.3):
        c = L.Config(epsilon=eps, window=2)
        n_ex = 0
        n_diff_in_ex = 0
        import random
        for seed in range(60):          # 60 个种子够说明结构
            mode = "STABLE"
            wrng = random.Random(1000003 * seed + 7181)
            tape = []
            for t in range(c.steps):
                p = L.probabilities(mode, t, c)
                tape.append((int(wrng.random() < p[0]),
                             int(wrng.random() < p[1])))
            arng = random.Random(1000033 * seed + 9173)
            common = [(arng.random() < c.epsilon, arng.randrange(2))
                      for _ in range(c.steps)]
            orig = L.Traveller(c.window)
            for t in range(c.warmup):
                orig.see(L.Event(t, t % 2, tape[t][t % 2]))
            frng = random.Random(1000211 * seed + 3701)
            forgotten = frng.choice(orig.events)
            free = orig.clone()
            free.forget(forgotten)
            for t in range(c.warmup, c.steps):
                explore, ed = common[t]
                bd = orig.choose(explore, ed)
                fd = free.choose(explore, ed)
                if explore:
                    n_ex += 1
                    if fd != bd:
                        n_diff_in_ex += 1
                orig.see(L.Event(t, bd, tape[t][bd]))
                free.see(L.Event(t, fd, tape[t][fd]))
        print(f"  {eps:>6.2f}{n_ex:>10}{n_diff_in_ex:>18}")
    print()

    # ---------- 2. free − shadow 随 eps / win ----------
    print("=" * 84)
    print("二 · free − shadow 随 eps / win 的变化")
    print("=" * 84)
    print(f"  {'world':<10}{'eps':>6}{'win':>5}{'free':>8}{'shadow':>8}"
          f"{'差':>8}{'差/自由':>9}")
    for mode in ("STABLE", "REVERSAL"):
        for eps in (0.0, 0.08, 0.3):
            for win in (2, 5, 20):
                f, s, _ = summarize(mode, eps, win)
                ratio = (f - s) / f if f else 0.0
                print(f"  {mode:<10}{eps:>6.2f}{win:>5}{f:>8.2f}{s:>8.2f}"
                      f"{f-s:>8.2f}{ratio:>9.2f}")
        print()

    # ---------- 3. 逐种子配对 ----------
    print("=" * 84)
    print("三 · 逐种子配对（eps=0.08, win=5）：free 与 shadow 谁大")
    print("=" * 84)
    c = L.Config(epsilon=0.08, window=5)
    for mode in ("STABLE", "REVERSAL"):
        both = f_big = s_big = eq = f_only = s_only = 0
        for seed in range(SEEDS):
            r = L.one_world(mode, seed, c)
            fd, sd = r["free_diff"], r["shadow_diff"]
            if fd > 0 and sd > 0:
                both += 1
            elif fd > 0:
                f_only += 1
            elif sd > 0:
                s_only += 1
            if fd > sd:
                f_big += 1
            elif sd > fd:
                s_big += 1
            else:
                eq += 1
        print(f"  {mode}: 只有 free 分叉 {f_only}  只有 shadow 分叉 {s_only}  "
              f"两者都分叉 {both}")
        print(f"         free>shadow {f_big}  shadow>free {s_big}  相等 {eq}")
    print()

    print("=" * 84)
    print("四 · 那 51 个「影子永不刷新」的种子，自由在干什么")
    print("=" * 84)
    import random
    c = L.Config(epsilon=0.0, window=2)
    mode = "STABLE"
    rows = []
    for seed in range(SEEDS):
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
        same_at = None
        free_diff = 0
        for t in range(c.warmup, c.steps):
            explore, ed = common[t]
            bd = orig.choose(explore, ed)
            fd = free.choose(explore, ed)
            sw = shad.choose(explore, ed)
            if fd != bd:
                free_diff += 1
            orig.see(L.Event(t, bd, tape[t][bd]))
            free.see(L.Event(t, fd, tape[t][fd]))
            shad.see(L.Event(t, bd, tape[t][bd]))
            if same_at is None and orig.events == shad.events:
                same_at = t
        if same_at is None:
            rows.append((seed, free_diff, forgotten.door))
    print(f"  永不刷新的种子 {len(rows)} 个；它们的 free_diff 分布：")
    import statistics
    if rows:
        vals = [r[1] for r in rows]
        print(f"    min={min(vals)} max={max(vals)} median={statistics.median(vals)}")
        print(f"    free_diff>0 的：{sum(1 for v in vals if v > 0)} / {len(vals)}")
    print()

    print("== 我没答什么 ==")
    print("  · 我没有解释 free − shadow 为什么在 win=2 是负的、win=5 是正的。")
    print("  · 我没有测自由那一侧的「记忆刷新」（他的探针只做了影子）。")
    print("  · 我没有改他的脚本。")


if __name__ == "__main__":
    main()
