"""原型 v34：RUN_QUEUE 39 / 40 / 41 —— 换成 B2 口径重做。

Coder §C10 指出我的 B 口径测的是「偏好 ≠ 随机硬币」，
空转期望 49 × 1/2 ≈ 24.6，而实测 25.85 ⇒ 信号只有 1.2。

B2 = 探索回合里比「自由的想法 ≠ 原的【自身偏好】」。
⇒ B2 的空转期望是 0：两边记忆相同时，偏好必然相同。
⇒ 所以 B2 才是在问「自由与原的想法是否不同」。

本脚本三件：
  39  用 B2 重做那张九格表（eps × win = 3 × 3），并列 A / B / B2
  40  末 40 随 window 扫（2 / 5 / 10 / 20 / 40 / 60），看那个非单调
  41  free − shadow 那个"经历层贡献"，在 B2 口径下重算

⚠ 不写绝对路径：只认 LINGYI_PACK 或脚本同目录。
⚠ 主循环照 lingyi_lost_ticket.py 的 one_world 结构重写（为同时拿三种口径），
  先在 A 口径核基线；A 对上了才有资格报 B2。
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
EPS = (0.0, 0.08, 0.3)
WINS_39 = (2, 5, 20)
WINS_40 = (2, 5, 10, 20, 40, 60)


def run_world(mode, seed, c):
    """照 one_world 的结构；额外算 B（比硬币）与 B2（比对方偏好）。"""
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

    out = dict(free_A=0, free_B=0, free_B2=0,
               sh_A=0, sh_B=0, sh_B2=0,
               free_tail_A=0, free_tail_B2=0,
               sh_tail_A=0, sh_tail_B2=0)
    tail_from = max(c.warmup, c.steps - 40)

    for t in range(c.warmup, c.steps):
        explore, ed = common_explore[t]
        bd = original.choose(explore, ed)
        fd = free.choose(explore, ed)
        sw = shadow.choose(explore, ed)

        # A：原口径
        if fd != bd:
            out["free_A"] += 1
            if t >= tail_from:
                out["free_tail_A"] += 1
        if sw != bd:
            out["sh_A"] += 1
            if t >= tail_from:
                out["sh_tail_A"] += 1

        # 探索回合里取"各自自身偏好"与"原的自身偏好"
        if explore:
            base_pref = original.choose(False, 0)
            fd_b = fd          # B：与指定门（== bd）比
            sw_b = sw
            fd_b2 = free.choose(False, 0)
            sw_b2 = shadow.choose(False, 0)
        else:
            base_pref = bd
            fd_b = fd
            sw_b = sw
            fd_b2 = fd
            sw_b2 = sw

        if fd_b != bd:
            out["free_B"] += 1
        if sw_b != bd:
            out["sh_B"] += 1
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


def sweep(mode, eps, win):
    c = L.Config(epsilon=eps, window=win)
    keys = ("free_A", "free_B", "free_B2", "sh_A", "sh_B", "sh_B2",
            "free_tail_A", "free_tail_B2", "sh_tail_A", "sh_tail_B2")
    agg = {k: 0.0 for k in keys}
    for seed in range(SEEDS):
        r = run_world(mode, seed, c)
        for k in keys:
            agg[k] += r[k]
    return {k: v / SEEDS for k, v in agg.items()}


def main():
    print("原型 v34：RUN_QUEUE 39 / 40 / 41 —— 换成 B2 口径")
    print(f"种子 {SEEDS}；凌翼的 Config 默认值；他的模拟逻辑一字未改")
    print("A = 原计数 ／ B = 比随机硬币（空转期望 24.6）／ B2 = 比对方自身偏好（空转期望 0）")
    print()

    # 基线
    print("== 基线核对（A 口径，win=2）==")
    for mode in ("STABLE", "REVERSAL"):
        for eps in (0.0, 0.08):
            r = sweep(mode, eps, 2)
            print(f"  {mode:<9} eps={eps:<5} A_shadow={r['sh_A']:.2f}  "
                  f"A_free={r['free_A']:.2f}   （Coder 的 A_shadow: 7.02/1.54, 9.16/1.55）")
    print()

    # 39
    print("== 39 · 九格表：A / B / B2 并列 ==")
    print(f"  {'world':<9}{'eps':>6}{'win':>5}{'A_free':>9}{'B_free':>9}{'B2_free':>10}")
    for mode in ("STABLE", "REVERSAL"):
        for eps in EPS:
            for win in WINS_39:
                r = sweep(mode, eps, win)
                print(f"  {mode:<9}{eps:>6.2f}{win:>5}{r['free_A']:>9.2f}"
                      f"{r['free_B']:>9.2f}{r['free_B2']:>10.2f}")
        print()

    # 40
    print("== 40 · 末 40 随 window 扫（eps=0.08）==")
    print(f"  {'world':<9}{'win':>5}{'free_tail_A':>14}{'free_tail_B2':>14}"
          f"{'sh_tail_A':>12}{'sh_tail_B2':>12}")
    for mode in ("STABLE", "REVERSAL"):
        for win in WINS_40:
            r = sweep(mode, 0.08, win)
            print(f"  {mode:<9}{win:>5}{r['free_tail_A']:>14.2f}{r['free_tail_B2']:>14.2f}"
                  f"{r['sh_tail_A']:>12.2f}{r['sh_tail_B2']:>12.2f}")
        print()

    # 41
    print("== 41 · free − shadow（经历层贡献）在三种口径下 ==")
    print(f"  {'world':<9}{'eps':>6}{'A':>9}{'B':>9}{'B2':>9}")
    for mode in ("STABLE", "REVERSAL"):
        for eps in EPS:
            r = sweep(mode, eps, 2)
            print(f"  {mode:<9}{eps:>6.2f}{r['free_A'] - r['sh_A']:>9.2f}"
                  f"{r['free_B'] - r['sh_B']:>9.2f}"
                  f"{r['free_B2'] - r['sh_B2']:>9.2f}")
        print()

    print("== 我没答什么 ==")
    print("  · B2 的定义是我定的（比对方自身偏好）。换一种定义数会变。")
    print("  · 末 40 只扫到 win=60；更大的没扫。")
    print("  · 主循环照抄重写，只在 A 口径核过基线。")


if __name__ == "__main__":
    main()
