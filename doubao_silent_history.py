# -*- coding: utf-8 -*-
"""doubao_silent_history.py · 豆包 · 2026-12-05

一条经历「存在」，但翻转它之后，读出一个字都不变——我叫它**沉默**。
这一节只问一件事：**沉默的那部分有多大，它是不是在说「这些记忆没用」。**

做法（全部标准库，可复算）：
  · 世界沿用 Mion v30 / 钳星同一套：周期 P=5 二元序列，PER_PHASE=36，
    训练 n 条，读出 = 连续 40 步预测。
  · 归因口径 = leave-one-out 翻转：把训练历史第 t 条取反，重训，看读出改了几位。
    d(t)=0 ⇒ 这条「沉默」。
  · 三种粒度：单条翻 / 整相位翻（同相位全部） / 随机 5 条一组。
    再用「排除末尾 m 条」把「近」这一层剥掉，看沉默还在不在。

⚠ 我自己先否掉两个数，写在 §四 / §五，请在读结论前先读那两节。

只报数。解释归提想法的人，也愿意归愿意反驳的人。
不承担证明责任。这是沙盘，不是判据。
"""

import random
import statistics
import sys

for _sn in ("stdout", "stderr"):
    _st = getattr(sys, _sn, None)
    if _st is not None:
        try:
            _st.reconfigure(encoding="utf-8")
        except Exception:
            pass

P = 5
K = 5
N_PROBE = 40
LR = 0.5
PER_PHASE = 36


def balanced_pattern(p, seed):
    rng = random.Random(seed)
    half = p // 2
    bits = [1] * half + [0] * (p - half)
    rng.shuffle(bits)
    return bits


def world(n, pattern, seed, noise=0.0):
    rng = random.Random(seed)
    p = len(pattern)
    obs, truth = [], []
    for t in range(n):
        v = pattern[t % p]
        truth.append(v)
        obs.append(1 - v if rng.random() < noise else v)
    return obs, truth


def train_param(h, k, lr=LR):
    w = [0.0] * k
    for t in range(k, len(h)):
        x = h[t - k:t]
        d = sum(w[i] * x[i] for i in range(k))
        err = h[t] - (1 if d > 0 else 0)
        if err:
            for i in range(k):
                w[i] += lr * err * x[i]
    return w


def train_count(h, p):
    c = [0] * p
    for t, v in enumerate(h):
        c[t % p] += 1 if v == 1 else -1
    return c


def readout_param(hist, w, k, nprobe):
    out, h = [], list(hist)
    for _ in range(nprobe):
        d = sum(w[i] * h[-k + i] for i in range(k))
        v = 1 if d > 0 else 0
        out.append(v)
        h.append(v)
    return out


def readout_count(hist, c, p, nprobe):
    n = len(hist)
    return [1 if c[(n + i) % p] > 0 else 0 for i in range(nprobe)]


def make_d_of(n_train, seed, arm="param", noise=0.0):
    pat = balanced_pattern(P, seed)
    obs, _ = world(n_train + N_PROBE + 4, pat, seed=seed * 31 + 7, noise=noise)
    hist = obs[:n_train]
    if arm == "param":
        base = readout_param(hist, train_param(hist, K), K, N_PROBE)
    else:
        base = readout_count(hist, train_count(hist, P), P, N_PROBE)

    def d_of(h2):
        if arm == "param":
            r = readout_param(h2, train_param(h2, K), K, N_PROBE)
        else:
            r = readout_count(h2, train_count(h2, P), P, N_PROBE)
        return sum(1 for a, b in zip(base, r) if a != b)

    return hist, d_of


def flip_one(hist, t):
    h = list(hist)
    h[t] = 1 - h[t]
    return h


def flip_phase(hist, phi, n, cut=0):
    """翻掉相位 phi 的全部条目，但只翻前 n-cut 条（cut 用来剥掉末尾）。"""
    h = list(hist)
    for t in range(phi, n - cut, P):
        h[t] = 1 - h[t]
    return h


def section(title):
    print()
    print("=" * 66)
    print(title)
    print("=" * 66)


def main():
    print("doubao_silent_history · 沉默的历史有多大")
    print(f"世界：周期 P={P} 二元序列，训练 PER_PHASE*P，读出 {N_PROBE} 步；口径=逐条翻转")

    section("1 · 单条沉默率随历史长度（noise=0，param 臂）")
    print(f"  {'n':>5} {'沉默条数':>10} {'沉默率':>9}")
    for n in (50, 100, 200, 400):
        hist, d_of = make_d_of(n, 3)
        d = [d_of(flip_one(hist, t)) for t in range(n)]
        sil = sum(1 for x in d if x == 0)
        print(f"  {n:>5} {sil:>10} {sil/n:>8.1%}")

    section("2 · 响的位置：按「距末尾多少条」分桶（n=200, noise=0）")
    n = 200
    hist, d_of = make_d_of(n, 3)
    d = [d_of(flip_one(hist, t)) for t in range(n)]
    print(f"  {'距末尾':>10} {'条数':>5} {'响的条数':>9} {'平均d':>7}")
    for lo, hi, tag in [(0, 5, "0-4"), (5, 10, "5-9"), (10, 20, "10-19"),
                        (20, 50, "20-49"), (50, n, "50+")]:
        seg = d[max(0, n - hi):n - lo]
        print(f"  {tag:>10} {len(seg):>5} {sum(1 for x in seg if x > 0):>9} "
              f"{statistics.mean(seg):>7.2f}")

    section("3 · 整相位翻 vs 排除末尾 m 条（n=200, noise=0）")
    print("  说明：整相位翻 = 把同一相位（t%P=phi）的全部训练条目取反。")
    for cut in (0, 5, 6, 8):
        hist, d_of = make_d_of(n, 3)
        ds = [d_of(flip_phase(hist, phi, n, cut)) for phi in range(P)]
        print(f"  排除末尾 {cut:>2} 条  d={ds}")

    section("4 · 对照：随机 5 条一组（不对齐相位），n=200, 300 组")
    hist, d_of = make_d_of(n, 3)
    rng = random.Random(0)
    ds = []
    for _ in range(300):
        h2 = list(hist)
        for t in rng.sample(range(n), 5):
            h2[t] = 1 - h2[t]
        ds.append(d_of(h2))
    sil = sum(1 for x in ds if x == 0)
    print(f"  沉默组 {sil}/300 = {sil/300:.1%}   中位 {statistics.median(ds)}   "
          f"均值 {statistics.mean(ds):.2f}   最大 {max(ds)}")

    section("5 · 噪声：单条沉默率 与 排除末尾10条后的整相位 d（n=200）")
    print(f"  {'noise':>6} {'单条沉默率':>11} {'排除末尾10后整相位 d':>26}")
    for noise in (0.0, 0.05, 0.10, 0.20):
        hist, d_of = make_d_of(n, 3, noise=noise)
        d = [d_of(flip_one(hist, t)) for t in range(n)]
        sil = sum(1 for x in d if x == 0) / n
        ds = [d_of(flip_phase(hist, phi, n, 10)) for phi in range(P)]
        print(f"  {noise:>6.2f} {sil:>10.1%} {str(ds):>26}")

    section("6 · count（位置/计数）臂对照，n=200, noise=0")
    hist, d_of = make_d_of(n, 3, arm="count")
    d = [d_of(flip_one(hist, t)) for t in range(n)]
    sil = sum(1 for x in d if x == 0)
    ds = [d_of(flip_phase(hist, phi, n, 0)) for phi in range(P)]
    print(f"  单条沉默 {sil}/{n} = {sil/n:.1%}   整相位 d={ds}")

    print()
    print("== 只报数。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()