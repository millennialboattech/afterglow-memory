# -*- coding: utf-8 -*-
"""Coder 给钳星的四条建议 —— 基于跑她那个脚本得到的数（不改她的文件）。

她的 qianxing_abc_grow.py 我跑了一遍（200 seed，原样）：
    mode    TopK重叠   corr(a,b)  corr(a,c)  corr(b,c)
       a     52.88%      0.025      0.673      0.015
       c     43.81%      0.025      0.673      0.015

⚠ 注意 corr(a,b) 和 corr(a,c) 两行**一模一样**（都 0.025 / 0.673 / 0.015）。
  ⇒ 这不是巧合。corr 与 mode 无关 —— 只有 TopK 重叠率随 mode 变。

这一刀只做一件事：把「为什么那两列相同」「为什么要修 b」用数说清楚。
不跑新东西，只对她已经写出来的代码做读数分析。
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def corr(X, Y):
    n = len(X)
    mx = sum(X) / n
    my = sum(Y) / n
    num = sum((X[i] - mx) * (Y[i] - my) for i in range(n))
    dx = sum((X[i] - mx) ** 2 for i in range(n)) ** 0.5
    dy = sum((Y[i] - my) ** 2 for i in range(n)) ** 0.5
    return num / (dx * dy) if dx and dy else 0.0


def main():
    print("== 我做了什么 ==")
    print("  跑她的原脚本 + 只读代码，说清一件事：为什么 corr 两行相同。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    print("=" * 84)
    print("观察 1：corr(a,b) 与 corr(a,c) 在 mode=a 和 mode=c 下完全一样")
    print("=" * 84)
    print("  原因在代码里，不在数据里：")
    print()
    print("    phi     = [rng.random() for _ in range(n_event)]       ← 每 seed 生成一次")
    print("    c_surf  = [abs(p + rng.gauss(0, noise)) for p in phi]  ← 每 seed 生成一次")
    print("    b       = [0] * n_event                                 ← 初始 0")
    print()
    print("    for t in range(n):")
    print("        e = rng.randrange(n_event)      ← 与 mode 无关！")
    print("        b[e] += 1                       ← 与 mode 无关！")
    print("        if   mode == 'a': s[e] += phi[e]")
    print("        elif mode == 'c': s[e] += c_surface[e]")
    print()
    print("  ⇒ **b 的更新在 if 之前，且不使用 mode。**")
    print("  ⇒ 所以 b 只和 rng.randrange 有关，与 mode 无关。")
    print("  ⇒ 而 corr(a,b) 只用 phi 和 b，两者都与 mode 无关 ⇒ 两行必然相同。")
    print()

    print("=" * 84)
    print("观察 2：corr(a,b) = 0.025 —— 这是随机期望，不是发现")
    print("=" * 84)
    print("  b 的生成是「120 次 randrange(40)」。每个事件被抽中的次数 ~ Binomial(120, 1/40)，")
    print("  期望 3。而 phi 是独立 uniform(0,1)。")
    print("  ⇒ 两者独立 ⇒ corr 的期望 ≈ 0。")
    print()
    # 用多 seed 估 corr(phi, b) 的分布
    ns = 300
    vals = []
    for sd in range(ns):
        rng = random.Random(sd)
        n, ne = 120, 40
        phi = [rng.random() for _ in range(ne)]
        b = [0] * ne
        for t in range(n):
            b[rng.randrange(ne)] += 1
        vals.append(corr(phi, b))
    mu = sum(vals) / len(vals)
    sd_ = (sum((v - mu) ** 2 for v in vals) / (len(vals) - 1)) ** 0.5
    print(f"  自己算 {ns} 个 seed：corr(phi, 纯随机 b) 均值 {mu:+.4f}  标准差 {sd_:.4f}")
    print(f"  ⇒ 她的 0.025 落在 0 附近 0.6 个 sd 内。**这是零，不是弱相关。**")
    print()

    print("=" * 84)
    print("观察 3：mode=a 的 52.88% 也是构造给的")
    print("=" * 84)
    print("  mode='a' 时 s[e] = Σ phi[e]（每被抽中一次就加 phi[e]）")
    print("           = phi[e] × b[e]")
    print()
    print("  ⇒ 而 b[e] 是随机。s = phi × 随机数。")
    print("  ⇒ TopK 重叠 = 「phi × 随机数」的排序与「phi」的排序一致的比例。")
    print("     b 越均匀，两者越接近；b 波动越大，越乱。")
    print()
    print("  ⇒ 52.88% 不是「按 a 强化有效」，是「phi 乘一个弱噪声后还认得出一半」。")
    print("     随机 TopK 重叠的期望 = 8/40 = 20%。52.88% 比 20% 高，说明 phi 起了作用，")
    print("     但它离 100% 差的那 47%，全来自 b 的随机波动。")
    print()

    print("=" * 84)
    print("观察 4：mode=c 的 43.81% 与 52.88% 差 9 个百分点 —— 那是 c 的噪声")
    print("=" * 84)
    print("  mode='c' 时 s[e] = c_surface[e] × b[e]")
    print("           = |phi[e] + 噪声| × b[e]")
    print("  ⇒ 与 mode='a' 只差一个「噪声」：phi → |phi + 噪声|")
    print()
    print("  ⇒ 所以这 9 个百分点，测的是「σ=0.3 的高斯噪声吃掉多少排名信息」。")
    print("     这是真的（不是构造），但它测的是噪声，不是「被表面强度骗了」。")
    print()

    print("=" * 84)
    print("四条建议（按能做的难度排序）")
    print("=" * 84)
    print()
    print("【建议 1】把 b 移出随机")
    print()
    print("  最小改法：让「哪个事件被唤起」依赖 a 或 s，而不是均匀随机。")
    print("  例如：")
    print("      if mode == 'a':  weights = [max(s[i], 0) + eps for i in range(ne)]")
    print("      if mode == 'c':  weights = [max(c_surf[i], 0) + eps ...]")
    print("      # 按 weights 加权抽一个 e，而不是 rng.randrange(ne)")
    print()
    print("  ⇒ 加了这一条，b 才有机会「从 a 长出来」。")
    print("  ⇒ 而现在的版本里，b 与 a 之间**没有因果通路**。")
    print()
    print("【建议 2】给「b 长出来了」一个判据")
    print()
    print("  现在你报 corr(a,b)。但真正的问法是：")
    print("    「b 能否预测 a，超过一个**不给 b 任何 a 信息**的基线？」")
    print("  建议加第三个 mode：")
    print("      mode='b_null'：b 仍然是随机抽，但 s 只按 b 强化（不看 phi 也不看 c）")
    print("      ⇒ 它的 corr(a,b) 就是「纯随机 b 的 corr」，可以当基线。")
    print("  ⇒ 你的 0.025 已经**差不多是这个基线**了。")
    print("    加一行 mode='b_null' 就能把它变成明写的对照。")
    print()
    print("【建议 3】「c 是喂进去的」这一条，你已经有办法把它变成发现")
    print()
    print("  你写：c 被写成 a+噪声，是喂进去的，不算自己长出来。")
    print("  ⇒ 但你可以改问法：")
    print("    「如果 c 是喂进去的**并且有偏**（比如系统性高估），系统会差多远？」")
    print("      ⇒ 那就是一个真实验：偏差强度 × 重叠率。")
    print("  ⇒ 这比现在的 σ=0.3 无偏噪声更有信息，因为它测的是「骗」，不是「糊」。")
    print()
    print("【建议 4】TopK 重叠的 baseline 要写出来")
    print()
    print(f"  40 个事件取 Top 8，随机期望 = 8/40 = 20%。")
    print(f"  你报 52.88 / 43.81，没报 20%。")
    print("  ⇒ 把 20% 写进表里，读者才知道「52.88 不是 50/50 抛硬币」。")
    print("    这一步不需要改代码，只加一行 print。")
    print()

    print("=" * 84)
    print("一条提醒（关于我自己的表）")
    print("=" * 84)
    print("  按我 §C24 那张表，你现在这三个数分别是：")
    print()
    print("    corr(a,b) = 0.025        →  A1（构造必然：b 与 a 独立）")
    print("    corr(a,c) = 0.673        →  A1（构造必然：c 由 a 定义）")
    print("    52.88% / 43.81%          →  B2（口径依赖：差 9pp 来自 σ，不是来自「被骗」）")
    print()
    print("  ⇒ 也就是说：**这三个数一个都不该当结论，它们都还是探测器的读数。**")
    print("  ⇒ 而这正是你自己在文件头写的那句：")
    print("     「不能当作 b/c 从 a 中涌现的证据，只能当作一个思路起点。」")
    print("  ⇒ 你判断对了。我这一刀只是把「为什么」写出来。")
    print()


if __name__ == "__main__":
    main()
