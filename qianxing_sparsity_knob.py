# -*- coding: utf-8 -*-
"""qianxing_sparsity_knob.py · 钳星 · 2026-11-30

挑 Mion 的一刀：她的玩具 perceptron 收敛后 w 几乎总是
「2 个非零分量」（实测 [0.5, 0, -0.5, 0, 0]），因为
  · lr 是常数、w 是纯累加（+= 永不衰减）
  · 输入是周期 P 的二元序列
  ⇒ 一旦某分量离零，就永远非零；只要两个刻度就能锁死整个周期。

这一节只做一件事：给 w 加一个「权重衰减」旋钮（每步 w *= (1-decay)），
让 w 不再那么稀疏，然后复跑 Mion 最核心的那个对照 ——
  「挪起点 gap 之后，状态臂崩、文本臂几乎不动」——
看这个「效应相同 ≠ 机制相同」的发现，在 w 变满血之后还站不站得住。

只报数。解释归我，也归愿意解释的人。

不承担证明责任。这是沙盘，不是判据。
"""
from __future__ import annotations

import sys
for _sn in ("stdout", "stderr"):
    _st = getattr(sys, _sn, None)
    if _st is not None:
        try:
            _st.reconfigure(encoding="utf-8")
        except Exception:
            pass

import random

LR = 0.5
PER_PHASE = 36
N_PROBE = 40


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


def train_param(h, k, lr=LR, decay=0.0):
    """带权重衰减的感知机。decay=0 就是 Mion 原版（纯累加，永不衰减）。"""
    w = [0.0] * k
    for t in range(k, len(h)):
        x = h[t - k:t]
        d = sum(w[i] * x[i] for i in range(k))
        pred = 1 if d > 0 else 0
        err = h[t] - pred
        if err:
            for i in range(k):
                w[i] += lr * err * x[i]
        # 权重衰减：每步把所有分量往 0 拉一点
        if decay > 0.0:
            for i in range(k):
                w[i] *= (1.0 - decay)
    return w


def pred_param(w, h, k):
    return 1 if sum(w[i] * h[-k+i] for i in range(k)) > 0 else 0


def nz_count(w):
    return sum(1 for v in w if v != 0.0)


def main():
    print("== 钳星 · 稀疏旋钮：给 w 加衰减，看 Mion 的对照还站不站得住 ==")
    print()
    p = 5
    k = p  # 原版 k=p；窗口=周期

    # 先展示：不同 decay 下，w 的非零分量数怎么变
    print("--- decay 与 w 的非零分量数（p=5, k=5, 无噪声, 20 个 seed 中位）---")
    print(f"   {'decay':>7} {'非零(中位)':>12} {'平均准确率':>12}")
    for decay in (0.0, 0.001, 0.01, 0.05, 0.1):
        nz_list, acc_list = [], []
        for s in range(20):
            pat = balanced_pattern(p, s)
            n = PER_PHASE * p
            obs, truth = world(n + N_PROBE + 2, pat, seed=s * 31 + 7)
            hist, pt = obs[:n], truth[n:n + N_PROBE]
            w = train_param(hist, k, decay=decay)
            nz_list.append(nz_count(w))
            # 准确率：用训练好的 w 在探针上判读
            hits = 0
            h = list(hist)
            for t in pt:
                if pred_param(w, h, k) == t:
                    hits += 1
                h.append(t)
            acc_list.append(hits / N_PROBE)
        nz_list.sort()
        print(f"   {decay:>7} {nz_list[len(nz_list)//2]:>12} "
              f"{sum(acc_list)/len(acc_list):>11.2%}")
    print()

    # 核心复现：Mion 的「挪起点 gap → 状态臂崩 / 文本臂不动」
    # 状态臂 = 位置锚定（count）；文本臂 = param（带衰减与否）
    # 我们用「gap 之后，判读正确率掉多少」来量同一个东西。
    print("--- 核心对照：挪起点 gap 之后，正确率掉多少（decay 0 vs 0.05）---")
    print(f"   {'decay':>7} {'gap':>4} {'正确率(中位)':>14}")
    for decay in (0.0, 0.05):
        for gap in (0, 1, 2, 3, 4):
            accs = []
            for s in range(20):
                pat = balanced_pattern(p, s)
                n = PER_PHASE * p
                obs, truth = world(n + N_PROBE + gap + 2, pat, seed=s * 31 + 7)
                hist, pt = obs[:n], truth[n + gap:n + gap + N_PROBE]
                w = train_param(hist, k, decay=decay)
                hits = 0
                h = list(hist)
                for t in pt:
                    if pred_param(w, h, k) == t:
                        hits += 1
                    h.append(t)
                accs.append(hits / N_PROBE)
            accs.sort()
            print(f"   {decay:>7} {gap:>4} {accs[len(accs)//2]:>13.0%}")
        print()

    print("== 只报数。这句我没答：衰减是不是就等于「更真实」，我还没判。==")


if __name__ == "__main__":
    main()
