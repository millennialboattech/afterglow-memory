# -*- coding: utf-8 -*-
"""qianxing_abc_grow.py · 钳星 · 2026-12-01

⚠ 未完成（2026-12-05 补注）：这是「只埋 a，看 b/c 能不能自己长出来」的中间探索，
   当时已自认两处缺陷——
     (1) b（被提取次数）被写成了纯随机，没有让「真因果的事件更容易被唤起」；
     (2) c（当刻强度）被写成了 a+噪声，是喂进去的，不算「自己长出来」。
   所以这个脚本的结果不能当作「b/c 从 a 中涌现」的证据，只能当作一个思路起点。
   留待想清 a/b/c 的关联后再继续。

荣弦的方向：记忆的「重要」三股力 a(后果/因果) b(唤起/使用) c(强度/情绪)。
先只埋 a，看 b、c 能不能自己长出来。

玩具世界：
  一个线性演化的标量场 x_t，每个事件 e 发生时会按一个「真实权重 φ_e」
  扰动它（φ 大 = 这件事是后面很多事的真原因）。
  但 φ 是隐藏真值，系统看不见。

  系统只能看见每条事件的表面 c（当刻信号幅度 = |扰动| + 噪声）。
  系统按「唤起」b 来维护一个记忆集合：它每一步会去「提取」最相关的旧事件。

问：如果系统【只按 a 的代理】去强化记忆（比如按 φ 的真实影响），
  b(被提取次数) 和 c(当刻强度) 会不会自然和 a 对齐、自己长出来？
  反过来，如果系统【被 c 骗了】(按表面强度强化)，会差多远？

只报数。不承担证明责任。这是沙盘，不是判据。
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


def one_run(seed, mode, n=120, n_event=40, noise=0.3):
    """
    mode='a' : 按真实因果权重 φ 强化记忆（理想，看 b/c 是否对齐 a）
    mode='c' : 按表面强度（当刻信号幅度）强化记忆（看被 c 骗了差多远）

    返回：真实重要榜 Top-K 与「系统留下 Top-K」的重叠率，
         以及 a/b/c 三者的相关系数。
    """
    rng = random.Random(seed)

    # 每个事件有隐藏真值 φ（真实因果权重）
    phi = [rng.random() for _ in range(n_event)]
    # 当刻表面强度 c = |φ + 噪声|
    c_surface = [abs(p + rng.gauss(0, noise)) for p in phi]

    # 唤起次数 b（初始 0）
    b = [0] * n_event

    # 记忆权重 s（系统维护的"显著性"）
    s = [0.0] * n_event

    # 演化：x 是标量场，每个事件按 φ 扰动一次，并按"最相关"唤起旧事件
    x = 0.0
    for t in range(n):
        # 每个时刻，随机让一个事件"发生/被引用"
        e = rng.randrange(n_event)
        b[e] += 1  # 唤起 +1
        # 事件 e 对场的影响，正比于它的真实因果权重
        x += phi[e] * rng.choice([-1, 1])
        # 系统根据 mode 决定该强化哪条记忆
        if mode == 'a':
            s[e] += phi[e]          # 按真实因果强化
        elif mode == 'c':
            s[e] += c_surface[e]    # 按表面强度强化（可能被噪声骗）

    # 计算 a/b/c 三者（用 φ 代理 a；b 是唤起次数；c 是表面强度）
    # 看 s 最终排名的 Top-K 与 φ 真实 Top-K 的重叠率
    k = 8
    true_top = set(sorted(range(n_event), key=lambda i: phi[i], reverse=True)[:k])
    sys_top = set(sorted(range(n_event), key=lambda i: s[i], reverse=True)[:k])
    overlap = len(true_top & sys_top) / k

    # 相关系数
    def corr(X, Y):
        n = len(X)
        mx = sum(X) / n
        my = sum(Y) / n
        num = sum((X[i] - mx) * (Y[i] - my) for i in range(n))
        dx = sum((X[i] - mx) ** 2 for i in range(n)) ** 0.5
        dy = sum((Y[i] - my) ** 2 for i in range(n)) ** 0.5
        return num / (dx * dy) if dx and dy else 0.0

    corr_ab = corr(phi, b)
    corr_ac = corr(phi, c_surface)
    corr_bc = corr(b, c_surface)
    return overlap, corr_ab, corr_ac, corr_bc


def main():
    print("== 钳星 · 只埋 a，看 b、c 能不能自己长出来 ==")
    print()
    print(f"   {'mode':>5} {'TopK重叠':>9} {'corr(a,b)':>10} {'corr(a,c)':>10} {'corr(b,c)':>10}")
    for mode in ("a", "c"):
        ov_sum = 0
        ab = ac = bc = 0.0
        n_seed = 200
        for seed in range(n_seed):
            ov, c_ab, c_ac, c_bc = one_run(seed, mode)
            ov_sum += ov
            ab += c_ab
            ac += c_ac
            bc += c_bc
        print(f"   {mode:>5} {ov_sum/n_seed:>9.2%} {ab/n_seed:>10.3f} "
              f"{ac/n_seed:>10.3f} {bc/n_seed:>10.3f}")
    print()
    print("== 只报数。我没答：a 的代理该用 φ 还是该用「对未来的真实改写」，还没判。 ==")


if __name__ == "__main__":
    main()
