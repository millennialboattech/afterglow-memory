"""原型 v41：RUN_QUEUE #46 —— free − shadow 那个负号该叫什么。

§三十一 那格：win=2 + eps=0 → free − shadow = −5.16 / −7.30。
而我猜它的形状是：
  win 小时，shadow 的记忆 = base 的记忆 − 1 条（那一半的窗口空了），
  于是 shadow 的贪心持续偏离 base；
  而 free 走自己的路，很快把那条缺失刷新掉。
  ⇒ 所以负号的意思是「窗口小到一条记忆占一半时，走自己的路比跟着别人更早脱身」。

本脚本验四件事：
  ① 负对照：谁都不遗忘 ⇒ free 与 shadow 的分歧都应为 0。
  ② 扫 win = 2..20 细看：free / shadow 各自的曲线，以及它们的差。
  ③ 直接量 shadow 的「缺失」：它的历史里有多少步与 base 相同。
  ④ 量 shadow 的分歧是否只发生在那条被遗忘的相位上。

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

SEEDS = 240
WINS = range(2, 21)


def run_world(mode, seed, c, forget=True):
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
    if forget:
        free.forget(forgotten)
        shadow.forget(forgotten)

    free_div = 0
    shadow_div = 0
    shadow_same_hist = 0
    shadow_div_on_forgotten_phase = 0
    shadow_div_total = 0

    for t in range(c.warmup, c.steps):
        explore, ed = common_explore[t]
        bd = original.choose(explore, ed)
        fd = free.choose(explore, ed)
        sw = shadow.choose(explore, ed)

        if fd != bd:
            free_div += 1
        if sw != bd:
            shadow_div += 1
            shadow_div_total += 1
            if (t % c.window) == (forgotten.step % c.window):
                shadow_div_on_forgotten_phase += 1

        # 历史重合：shadow 与 base 的 memory 长度与内容
        if len(shadow.events) == len(original.events):
            same = all(a.step == b.step and a.door == b.door and a.reward == b.reward
                       for a, b in zip(shadow.events, original.events))
            if same:
                shadow_same_hist += 1

        original.see(L.Event(t, bd, tape[t][bd]))
        free.see(L.Event(t, fd, tape[t][fd]))
        shadow.see(L.Event(t, bd, tape[t][bd]))

    return dict(free_div=free_div, shadow_div=shadow_div,
                same_hist=shadow_same_hist,
                div_on_phase=shadow_div_on_forgotten_phase,
                div_total=shadow_div_total)


def sweep(mode, win, forget=True):
    c = L.Config(epsilon=0.0, window=win)   # eps=0：没有探索，B2 == A
    keys = ("free_div", "shadow_div", "same_hist", "div_on_phase", "div_total")
    agg = {k: 0.0 for k in keys}
    for seed in range(SEEDS):
        r = run_world(mode, seed, c, forget)
        for k in keys:
            agg[k] += r[k]
    return {k: v / SEEDS for k, v in agg.items()}


def main():
    print("原型 v41：RUN_QUEUE #46 —— free − shadow 那个负号")
    print(f"eps=0（无探索，所以 B2 == A）；seeds={SEEDS}；win = 2..20")
    print()

    print("== ① 负对照：谁都不遗忘 ==")
    for mode in ("STABLE", "REVERSAL"):
        for win in (2, 5, 20):
            r = sweep(mode, win, forget=False)
            print(f"  {mode:<9} win={win:<3} free={r['free_div']:.2f}  "
                  f"shadow={r['shadow_div']:.2f}  同历史步数={r['same_hist']:.0f}")
    print()

    print("== ② 扫 win = 2..20（都遗忘）==")
    print(f"  {'win':>4}{'free':>9}{'shadow':>9}{'差':>9}{'同历史':>9}{'影分歧/在遗忘相位':>20}")
    for mode in ("STABLE", "REVERSAL"):
        print(f"  -- {mode} --")
        for win in WINS:
            r = sweep(mode, win)
            diff = r["free_div"] - r["shadow_div"]
            print(f"  {win:>4}{r['free_div']:>9.2f}{r['shadow_div']:>9.2f}"
                  f"{diff:>9.2f}{r['same_hist']:>9.0f}"
                  f"{r['div_on_phase']:>10.0f} / {r['div_total']:>5.0f}")
    print()

    print("== 我没答什么 ==")
    print("  · eps 固定 0（为让 B2 == A）。eps>0 时那个负号会变（§三十一 已有）。")
    print("  · win 只到 20；更大的 §三十一 里是正值。")
    print("  · 「在遗忘相位」我用 t mod window == forgotten.step mod window 判，是个近似。")


if __name__ == "__main__":
    main()
