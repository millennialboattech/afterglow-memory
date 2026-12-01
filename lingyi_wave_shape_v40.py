"""原型 v40：RUN_QUEUE #45 —— 那个"波浪"到底是什么形状。

§三十一 我只采了 12 个 window（2,5,10,20,40,60,80,100,120,140,160,163），
看到 STABLE 在 20 与 140 有峰、40 与 100 有谷。
⇒ 12 个点太稀，没法说它是不是周期、周期多长。

这一节把 win 从 2 扫到 163 的【每一个整数】，直接看形状。

成本控制：seeds 从 240 降到 60（只找形状，不求精确值）。
162 个 window × 60 seeds × 2 modes。

只为报数。解释归提想法的人。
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

SEEDS = 60
EPS = 0.08
WINS = range(2, 164)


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

    free_tail = 0
    shadow_tail = 0
    tail_from = max(c.warmup, c.steps - 40)

    for t in range(c.warmup, c.steps):
        explore, ed = common_explore[t]
        bd = original.choose(explore, ed)
        fd = free.choose(explore, ed)
        sw = shadow.choose(explore, ed)

        # 探索回合用"自身偏好"，非探索回合用实际选择（B2 口径）
        if explore:
            base_pref = original.choose(False, 0)
            fd_p = free.choose(False, 0)
            sw_p = shadow.choose(False, 0)
        else:
            base_pref = bd
            fd_p = fd
            sw_p = sw

        if t >= tail_from:
            if fd_p != base_pref:
                free_tail += 1
            if sw_p != base_pref:
                shadow_tail += 1

        original.see(L.Event(t, bd, tape[t][bd]))
        free.see(L.Event(t, fd, tape[t][fd]))
        shadow.see(L.Event(t, bd, tape[t][bd]))

    return free_tail, shadow_tail


def sweep(mode, win):
    c = L.Config(epsilon=EPS, window=win)
    f = s = 0.0
    for seed in range(SEEDS):
        a, b = run_world(mode, seed, c)
        f += a
        s += b
    return f / SEEDS, s / SEEDS


def peaks(vals, windows):
    """找局部极大与极小（严格大于/小于左右邻）。"""
    hi, lo = [], []
    for i in range(1, len(vals) - 1):
        if vals[i] > vals[i - 1] and vals[i] > vals[i + 1]:
            hi.append((windows[i], round(vals[i], 2)))
        if vals[i] < vals[i - 1] and vals[i] < vals[i + 1]:
            lo.append((windows[i], round(vals[i], 2)))
    return hi, lo


def main():
    print("原型 v40：RUN_QUEUE #45 —— 波浪的形状")
    print(f"win = 2..163 每一个整数；seeds = {SEEDS}；eps = {EPS}")
    print("指标：末 40 回合的 free_tail 与 shadow_tail（B2 口径），每种子平均")
    print()
    for mode in ("STABLE", "REVERSAL"):
        fvals, svals = [], []
        for win in WINS:
            f, s = sweep(mode, win)
            fvals.append(f)
            svals.append(s)
        wins = list(WINS)
        print(f"== {mode} ==")
        print(f"   free_tail: min {min(fvals):.2f} @win={wins[fvals.index(min(fvals))]}   "
              f"max {max(fvals):.2f} @win={wins[fvals.index(max(fvals))]}")
        hi, lo = peaks(fvals, wins)
        print(f"   局部极大 {len(hi)} 个（取最显著 12 个）："
              f"{sorted(hi, key=lambda x: -x[1])[:12]}")
        print(f"   局部极小 {len(lo)} 个（取最显著 12 个）："
              f"{sorted(lo, key=lambda x: x[1])[:12]}")
        print(f"   shadow_tail: min {min(svals):.2f}   max {max(svals):.2f}")
        print(f"   前 20 个 win 的值：{[round(v,2) for v in fvals[:20]]}")
        print(f"   后 20 个 win 的值：{[round(v,2) for v in fvals[-20:]]}")
        # 粗看周期：自相关（滞后 1..60）
        mean_f = sum(fvals) / len(fvals)
        ac = []
        for lag in range(1, 61):
            num = sum((fvals[i] - mean_f) * (fvals[i + lag] - mean_f)
                      for i in range(len(fvals) - lag))
            den = sum((v - mean_f) ** 2 for v in fvals)
            ac.append(round(num / den, 3) if den else 0.0)
        print(f"   自相关 lag=1..60：{ac}")
        print()

    print("== 我没答什么 ==")
    print("  · seeds 只有 60（为控时间），所以数值有噪声，峰谷可能是抽样。")
    print("  · 只 eps=0.08，两个世界模式。")
    print("  · 只报了 free_tail 的峰谷；shadow_tail 只报了 min/max。")


if __name__ == "__main__":
    main()
