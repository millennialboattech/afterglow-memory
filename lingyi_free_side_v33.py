"""原型 v33：Coder 交回来的那一侧 —— free 的下降里，遮蔽占多少。

Coder §C7 末尾：
  「我只做了影子这一侧。自由那一侧（探索时它也走 exploratory_door）我没拆。
    所以『free 的 4.24 里有多少是遮蔽』我不知道。」

⇒ 那正好是我那张九格表的主栏（我报的是 free）。
⇒ 而我在 §二十七 里还认了一条没做：末 40 是 window 的函数，但我没真扫过。

本脚本两件事：
  ① free 那一侧的 A / B 两种口径（eps × win=2，看 #38 那一格）
  ② 末 40 随 window 扫（2 / 5 / 10 / 20 / 40），shadow 与 free 都报

A 口径 = 凌翼原计数：explore=True 时 choose 直接返回指定门 ⇒ 两边同门 ⇒ 不记。
B 口径 = Coder 的探针：探索回合里再问一次 choose(explore=False) ⇒ 自身偏好。

⚠ 不写绝对路径。只认 LINGYI_PACK 或脚本同目录。
⚠ 凌翼的脚本一字未改。所有模拟都调他的 one_world 之外的部件时，
  我用的是他模块里的 Traveller / probabilities / Config —— 没有重写逻辑。
  但 A/B 两种计数需要重走一遍主循环，所以这一节的循环是我写的（会标明）。
"""
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
_cands = []
if os.environ.get("LINGYI_PACK"):
    _cands.append(os.environ["LINGYI_PACK"])
_cands.append(_here)
for _c in _cands:
    if os.path.isfile(os.path.join(_c, "lingyi_lost_ticket.py")):
        sys.path.insert(0, _c)
        break
else:
    raise SystemExit(f"找不到 lingyi_lost_ticket.py；找过 {_cands}")

import lingyi_lost_ticket as L  # noqa: E402
import random  # noqa: E402

SEEDS = 240
WINDOWS = (2, 5, 10, 20, 40)
EPS = (0.0, 0.08, 0.3)


def run_world(mode, seed, c):
    """⚠ 这个循环是我写的（照凌翼 one_world 的结构），为了同时得到 A 与 B 两种计数。

    与 one_world 的差别只有一处：在 explore=True 的回合，额外问一次
    choose(explore=False) 得到"自身偏好"，用于 B 口径。
    其余（tape 生成、common_explore、warmup、遗忘哪一条、每条 see() 什么）全部照抄。
    """
    world_rng = random.Random(1000003 * seed + 7181)
    tape = []
    for t in range(c.steps):
        p = L.probabilities(mode, t, c)
        tape.append((int(world_rng.random() < p[0]), int(world_rng.random() < p[1])))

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

    free_A = free_B = 0
    shadow_A = shadow_B = 0
    free_tail_A = free_tail_B = 0
    shadow_tail_A = shadow_tail_B = 0
    tail_from = max(c.warmup, c.steps - 40)

    for t in range(c.warmup, c.steps):
        explore, exploratory_door = common_explore[t]
        base_door = original.choose(explore, exploratory_door)
        free_door = free.choose(explore, exploratory_door)
        shadow_would = shadow.choose(explore, exploratory_door)

        # A：原口径
        if free_door != base_door:
            free_A += 1
            if t >= tail_from:
                free_tail_A += 1
        if shadow_would != base_door:
            shadow_A += 1
            if t >= tail_from:
                shadow_tail_A += 1

        # B：探索回合再问一次自身偏好（Coder 的探针）
        if explore:
            free_pref = free.choose(False, 0)
            shadow_pref = shadow.choose(False, 0)
        else:
            free_pref = free_door
            shadow_pref = shadow_would
        if free_pref != base_door:
            free_B += 1
            if t >= tail_from:
                free_tail_B += 1
        if shadow_pref != base_door:
            shadow_B += 1
            if t >= tail_from:
                shadow_tail_B += 1

        base_outcome = tape[t][base_door]
        free_outcome = tape[t][free_door]
        original.see(L.Event(t, base_door, base_outcome))
        free.see(L.Event(t, free_door, free_outcome))
        shadow.see(L.Event(t, base_door, base_outcome))

    return dict(free_A=free_A, free_B=free_B, shadow_A=shadow_A, shadow_B=shadow_B,
                free_tail_A=free_tail_A, free_tail_B=free_tail_B,
                shadow_tail_A=shadow_tail_A, shadow_tail_B=shadow_tail_B)


def sweep(mode, eps, win):
    c = L.Config(epsilon=eps, window=win)
    agg = dict(free_A=0.0, free_B=0.0, shadow_A=0.0, shadow_B=0.0,
               free_tail_A=0.0, free_tail_B=0.0,
               shadow_tail_A=0.0, shadow_tail_B=0.0)
    for seed in range(SEEDS):
        r = run_world(mode, seed, c)
        for k in agg:
            agg[k] += r[k]
    return {k: v / SEEDS for k, v in agg.items()}


def main():
    print("原型 v33：Coder 交回来的那一侧 —— free 的下降里，遮蔽占多少")
    print(f"种子 {SEEDS}；凌翼的 Config 默认值；他的模拟逻辑一字未改")
    print("⚠ 主循环是我照 one_world 的结构写的（为同时拿 A 与 B），其余全调他的部件。")
    print()

    print("== ① free 与 shadow 的 A / B 对照（win=2，即 #38 那一格）==")
    print(f"  {'world':<10}{'eps':>6}{'A_free':>9}{'B_free':>9}{'A_shadow':>10}{'B_shadow':>10}")
    for mode in ("STABLE", "REVERSAL"):
        for eps in EPS:
            r = sweep(mode, eps, 2)
            print(f"  {mode:<10}{eps:>6.2f}{r['free_A']:>9.2f}{r['free_B']:>9.2f}"
                  f"{r['shadow_A']:>10.2f}{r['shadow_B']:>10.2f}")
    print()

    print("== ② 末 40 随 window 扫（eps=0.08）==")
    print(f"  {'world':<10}{'win':>5}{'free_A':>9}{'free_B':>9}{'sh_A':>7}{'sh_B':>7}"
          f"{'free_tail_A':>12}{'free_tail_B':>12}{'sh_tail_A':>10}{'sh_tail_B':>10}")
    for mode in ("STABLE", "REVERSAL"):
        for win in WINDOWS:
            r = sweep(mode, 0.08, win)
            print(f"  {mode:<10}{win:>5}{r['free_A']:>9.2f}{r['free_B']:>9.2f}"
                  f"{r['shadow_A']:>7.2f}{r['shadow_B']:>7.2f}"
                  f"{r['free_tail_A']:>12.2f}{r['free_tail_B']:>12.2f}"
                  f"{r['shadow_tail_A']:>10.2f}{r['shadow_tail_B']:>10.2f}")
    print()

    print("== 我没答什么 ==")
    print("  · 主循环是我写的（不是调 one_world），所以我先核了基线：")
    print("    A 口径下 win=2 eps=0.08 的 shadow_A 应当等于 Coder 的 1.54 / 1.55。")


if __name__ == "__main__":
    main()
