"""原型 v35：RUN_QUEUE 43 / 44。

43  末 40 那个非单调：win 从 2 扫到 163（steps−warmup = 164 附近），看形状会不会变。
    ⇒ 若在 win ≥ 164 时变，说明它是「记忆覆盖面」与「步长」的交互。

44  free − shadow（经历层贡献）扫 win × eps 全格（之前只在 win=2 扫了 eps）。

⚠ B2 口径（Coder §C10 定的）：探索回合里比「自己的想法 ≠ 原的自身偏好」。
  我 v34 的 B 栏写成 fd 是错的，本节不再用它。
⚠ 不写绝对路径。主循环照 one_world 结构重写，先在 A 口径核基线。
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
WINS_43 = (2, 5, 10, 20, 40, 60, 80, 100, 120, 140, 160, 163)
EPS_44 = (0.0, 0.08, 0.3)
WINS_44 = (2, 5, 20)


def run_world(mode, seed, c):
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

    out = dict(free_A=0, free_B2=0, sh_A=0, sh_B2=0,
               free_tail_A=0, free_tail_B2=0, sh_tail_A=0, sh_tail_B2=0)
    tail_from = max(c.warmup, c.steps - 40)

    for t in range(c.warmup, c.steps):
        explore, ed = common_explore[t]
        bd = original.choose(explore, ed)
        fd = free.choose(explore, ed)
        sw = shadow.choose(explore, ed)

        if fd != bd:
            out["free_A"] += 1
            if t >= tail_from:
                out["free_tail_A"] += 1
        if sw != bd:
            out["sh_A"] += 1
            if t >= tail_from:
                out["sh_tail_A"] += 1

        if explore:
            base_pref = original.choose(False, 0)
            fd_b2 = free.choose(False, 0)
            sw_b2 = shadow.choose(False, 0)
        else:
            base_pref = bd
            fd_b2 = fd
            sw_b2 = sw

        if fd_b2 != base_pref:
            out["free_B2"] += 1
            if t >= tail_from:
                out["free_tail_B2"] += 1
        if sw_b2 != base_pref:
            out["sh_B2"] += 1
            if t >= tail_from:
                out["sh_tail_B2"] += 1

        original.see(L.Event(t, bd, tape[t][bd]))
        free.see(L.Event(t, fd, tape[t][fd]))
        shadow.see(L.Event(t, bd, tape[t][bd]))

    return out


KEYS = ("free_A", "free_B2", "sh_A", "sh_B2",
        "free_tail_A", "free_tail_B2", "sh_tail_A", "sh_tail_B2")


def sweep(mode, eps, win):
    c = L.Config(epsilon=eps, window=win)
    agg = {k: 0.0 for k in KEYS}
    for seed in range(SEEDS):
        r = run_world(mode, seed, c)
        for k in KEYS:
            agg[k] += r[k]
    return {k: v / SEEDS for k, v in agg.items()}


def main():
    print("原型 v35：RUN_QUEUE 43 / 44")
    print(f"种子 {SEEDS}；凌翼的 Config 默认值（steps=180, warmup=16 ⇒ 分叉后 164 回合）")
    print("口径：A = 原计数 ／ B2 = 比对方自身偏好（Coder §C10）")
    print()

    print("== 基线核对（A 口径，win=2）==")
    for mode in ("STABLE", "REVERSAL"):
        for eps in (0.0, 0.08):
            r = sweep(mode, eps, 2)
            print(f"  {mode:<9} eps={eps:<5} A_shadow={r['sh_A']:.2f}  A_free={r['free_A']:.2f}")
    print()

    print("== 43 · 末 40 随 window（2 .. 163）；164 = 分叉后总回合数 ==")
    print(f"  {'world':<9}{'win':>5}{'free_tail_A':>14}{'free_tail_B2':>14}"
          f"{'sh_tail_A':>12}{'sh_tail_B2':>12}{'free_A':>9}")
    for mode in ("STABLE", "REVERSAL"):
        for win in WINS_43:
            r = sweep(mode, 0.08, win)
            print(f"  {mode:<9}{win:>5}{r['free_tail_A']:>14.2f}{r['free_tail_B2']:>14.2f}"
                  f"{r['sh_tail_A']:>12.2f}{r['sh_tail_B2']:>12.2f}{r['free_A']:>9.2f}")
        print()

    print("== 44 · free − shadow（经历层贡献）扫 win × eps，B2 口径 ==")
    print(f"  {'world':<9}{'win':>5}{'eps':>7}{'free_B2':>10}{'sh_B2':>9}{'差':>9}")
    for mode in ("STABLE", "REVERSAL"):
        for win in WINS_44:
            for eps in EPS_44:
                r = sweep(mode, eps, win)
                print(f"  {mode:<9}{win:>5}{eps:>7.2f}{r['free_B2']:>10.2f}"
                      f"{r['sh_B2']:>9.2f}{r['free_B2'] - r['sh_B2']:>9.2f}")
        print()

    print("== 我没答什么 ==")
    print("  · win 只到 163；164 与更大没测（Config 允许 window > 164，但那时记忆覆盖全程）。")
    print("  · eps 只扫 0 / 0.08 / 0.3。")


if __name__ == "__main__":
    main()
