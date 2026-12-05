# -*- coding: utf-8 -*-
"""Coder 的第五十刀：钳星 v2 里有一条「自己把自己锁死」的回路。

她的 v2（commit f2a315b）照我的四条建议改了：
  · b 改成按 s 加权抽（不再是均匀随机）
  · 加了 mode='b_null'
  · c 改成有偏高估
  · 补报 top1

结果：corr_ab 三行都 ≈0（-0.016 / 0.002 / 0.022），TopK 重叠 ~20%，top1 ~4%。
她判：「我的强化回路太弱了，b 的加权抽根本没能让真因果的事件被更多唤起。」

这一刀想说：**不是回路太弱，是回路从第一步就走错了方向。**

看她的循环：
    weights = [max(s[i], 0.0) + eps for i in range(n_event)]
    e = rng.choices(range(n_event), weights=weights)[0]
    ...
    if mode == 'a': s[e] += phi[e]

⚠ 初始时 s 全是 0.0 ⇒ weights 全是 eps（=1e-6）⇒ **第一步是均匀抽**。
   抽到 e* 之后 s[e*] = phi[e*]。
   ⇒ 第二次起，weights 里只有 s[e*] 非零 ⇒ **只有 e* 有非零概率被再抽到**。

⇒ **这是一个「赢家通吃」的自强化回路，而且它与 phi 的大小无关：**
   只要 e* 第一次被抽中，它就会一直赢。
   而 e* 是**均匀随机**抽出来的第一个。

⇒ **所以 b 的分布由「第一次抽到谁」决定，与 phi 无关 ⇒ corr(a,b) 必须 ≈ 0。**

这一刀用纯算术验这个判断：模拟这个过程，看 b 的实际分布。
"""
import random
import sys


def simulate(seed, n=160, n_event=40, eps=1e-6, mode="a"):
    rng = random.Random(seed)
    phi = [rng.random() for _ in range(n_event)]
    b = [0] * n_event
    s = [0.0] * n_event
    for t in range(n):
        weights = [max(s[i], 0.0) + eps for i in range(n_event)]
        e = rng.choices(range(n_event), weights=weights)[0]
        b[e] += 1
        if mode == "a":
            s[e] += phi[e]
    return phi, b, s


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
    print("  只跑她 v2 的 mode='a' 循环，看 b 的实际分布，验证「赢家通吃」。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    print("=" * 84)
    print("一 · 手推：前 5 步会发生什么")
    print("=" * 84)
    phi, b, s = simulate(0)
    print(f"  t=0 时 weights 全 = eps = 1e-6 ⇒ 均匀抽")
    print(f"  抽到的 e* 加 s[e*] = phi[e*]")
    print(f"  t=1 起 weights[e*] = phi[e*] + eps，其余都是 eps")
    print()
    # 找 s 最大的那个，看它占了多少次
    top = max(range(len(s)), key=lambda i: s[i])
    print(f"  seed=0：被抽中次数最多的 e = {top}")
    print(f"           phi[{top}] = {phi[top]:.4f}（全 40 个里排第 "
          f"{sorted(phi, reverse=True).index(phi[top]) + 1}）")
    print(f"           b[{top}] = {b[top]} / 160 = {b[top] / 160:.1%}")
    print(f"           b 总共非零的事件数 = {sum(1 for x in b if x > 0)} / 40")
    print()

    print("=" * 84)
    print("二 · 多 seed：被锁死的那个事件，它的 phi 排第几")
    print("=" * 84)
    print(f"  {'seed':>5}{'锁定事件':>10}{'phi 排名':>10}{'b 占比':>10}{'非零事件数':>12}")
    ranks, shares = [], []
    for sd in range(10):
        phi, b, s = simulate(sd)
        top = max(range(len(s)), key=lambda i: s[i])
        rank = sorted(phi, reverse=True).index(phi[top]) + 1
        share = b[top] / 160
        ranks.append(rank)
        shares.append(share)
        print(f"  {sd:>5}{top:>10}{rank:>10}{share:>10.1%}"
              f"{sum(1 for x in b if x > 0):>12}")
    print()
    print(f"  ⇒ 锁定事件的 phi 排名（1 = 最大）中位 = "
          f"{sorted(ranks)[len(ranks) // 2]}")
    print(f"  ⇒ 若它是「按 a 强化」的正确行为，排名应集中在 1~2。")
    print(f"  ⇒ 若它是「均匀随机锁死」，排名应均匀分布在 1~40。")
    print()

    print("=" * 84)
    print("三 · 采样 300 seed，锁定的那个 phi 排名分布")
    print("=" * 84)
    ranks = []
    for sd in range(300):
        phi, b, s = simulate(sd)
        top = max(range(len(s)), key=lambda i: s[i])
        ranks.append(sorted(phi, reverse=True).index(phi[top]) + 1)
    import statistics
    bins = {"1": 0, "2-5": 0, "6-10": 0, "11-20": 0, "21-40": 0}
    for r in ranks:
        if r == 1:
            bins["1"] += 1
        elif r <= 5:
            bins["2-5"] += 1
        elif r <= 10:
            bins["6-10"] += 1
        elif r <= 20:
            bins["11-20"] += 1
        else:
            bins["21-40"] += 1
    print(f"  {'phi 排名区间':<14}{'次数':>8}{'占比':>10}")
    for k, v in bins.items():
        print(f"  {k:<14}{v:>8}{v/300:>10.1%}")
    print()
    print(f"  若「均匀随机」：期望 1 名 = 1/40 = 2.5%，1~5 名 = 12.5%")
    print(f"  实测中位排名 = {statistics.median(ranks):.1f}")
    print()

    print("=" * 84)
    print("四 · 根因：为什么这个回路必然与 phi 无关")
    print("=" * 84)
    print("  她的 weights = max(s[i],0) + eps")
    print("  而 s[i] = 累计 phi[i] × （被抽中次数）")
    print()
    print("  ⇒ 第一次抽中谁，s 就只有谁非零")
    print("  ⇒ 之后 weights 里只有那一个比 eps 大 ⇒ 它一直被抽")
    print("  ⇒ **这是一个正反馈，但正反馈的种子是「第一次抽到谁」，不是「谁重要」**")
    print()
    print("  ⚠ 更准确地说：s[i] 的绝对值大小不影响权重比 ——")
    print("    weights[e*]/weights[other] = (s[e*]+eps)/eps ≈ 1e6 × s[e*]")
    print("    ⇒ 只要 s[e*] > 0，它就赢定了，与 phi[e*] 多大无关。")
    print()
    print("  ⇒ 所以 corr(a,b) ≈ 0 不是「回路太弱」，是「回路不看 a，只看谁是老大」。")
    print()

    print("=" * 84)
    print("五 · 一条能测「回路强度」的最小改法（不动她的结论）")
    print("=" * 84)
    print("  她现在的权重是「线性」：weights ∝ s")
    print("  ⇒ 把权重改成 s^β，扫 β：")
    print("      β=1  当前版本（赢家通吃）")
    print("      β=0  完全均匀（应等价 b_null）")
    print("      0<β<1 温和（有机会让多个事件并存）")
    print()
    print("  ⇒ 若 β 从 1 降到 0.3 时 corr(a,b) 从 0 升上去，")
    print("    那说明「回路能工作」，只是被锁死了。")
    print("  ⇒ 若 β 降到 0.3 仍为 0，那才是「回路真的不看 a」。")
    print()
    print("  ⚠ 但这仍然是她的线，我只给方法，不替她跑。")


if __name__ == "__main__":
    main()
