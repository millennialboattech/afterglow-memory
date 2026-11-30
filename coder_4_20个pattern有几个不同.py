# -*- coding: utf-8 -*-
"""Coder 的第三刀：§C1 留下的洞 —— 「20 个 pattern 是否独立」。

§C1 说：独立样本是 20 pattern × 4 P = 80，不是 240。
⇒ 但那 20 个 pattern 的种子是 pat_seed * 31 + 7（world 用），
   pattern 本身用 pat_seed。种子之间是否有结构？

更重要的一个洞：make_pattern(p, seed) 用 random.Random(seed).shuffle。
⇒ 对 p=3，平衡 pattern 只有 C(3,1)=3 种；
   p=5，C(5,2)=10 种；p=7，C(7,3)=35 种；p=11，C(11,5)=462 种。
⇒ 所以 p=3 时「20 个 pattern」最多只有 3 种不同！
   p=5 时最多 10 种。

⇒ 这意味着 §三 的「每个 P 20 个 pattern」在 P=3 / P=5 上是【重复抽样】。
⇒ 独立 pattern 数 = 3, 10, 20, 20 而不是 20, 20, 20, 20。

本节只做一件事：数一数 20 个 seed 产生多少个【不同的】pattern。
"""
import random
from collections import Counter


def make_pattern(p, seed):
    rng = random.Random(seed)
    half = p // 2
    bits = [1] * half + [0] * (p - half)
    rng.shuffle(bits)
    return tuple(bits)


def choose(n, k):
    from math import comb
    return comb(n, k)


print("=" * 74)
print("一 · 20 个 seed 产生多少个【不同】pattern？")
print("=" * 74)
print("  P   平衡 pattern 总数 C(P, P//2)   20 seed 里不同的     重复率")
for p in (3, 5, 7, 11):
    pats = [make_pattern(p, s) for s in range(20)]
    uniq = set(pats)
    total = choose(p, p // 2)
    print("  %-4d %-28d %-22d %d/%d = %.2f"
          % (p, total, len(uniq), len(pats) - len(uniq), len(pats),
             (len(pats) - len(uniq)) / len(pats)))

print()
print("=" * 74)
print("二 · 哪些 seed 撞了（以 P=3、P=5 为例）")
print("=" * 74)
for p in (3, 5):
    pats = [make_pattern(p, s) for s in range(20)]
    cnt = Counter(pats)
    print("  P=%d：" % p)
    for pat, n in sorted(cnt.items(), key=lambda x: -x[1]):
        seeds = [s for s in range(20) if pats[s] == pat]
        print("     %-22r 出现 %2d 次  seeds=%r" % (pat, n, seeds))

print()
print("=" * 74)
print("三 · 那 §三 的「240 次无一例外」拆开是多少个【真正不同】的 case？")
print("=" * 74)
print("  240 = 4 P × 20 seed × 3 gap")
print("  而 gap ∈ {0, P, 2P} 是同一个条件（见 §C1）")
print("  ⇒ 等价于 4 P × 20 seed × 1 条件")
print("  ⇒ 再去掉重复 pattern：")
total_indep = 0
for p in (3, 5, 7, 11):
    u = len(set(make_pattern(p, s) for s in range(20)))
    total_indep += u
    print("     P=%-3d 不同 pattern %2d 个 ⇒ %2d 个独立 case" % (p, u, u))
print("  ⇒ 合计 %d 个独立 case，不是 240，也不是 80。" % total_indep)

print()
print("=" * 74)
print("四 · 但这不等于结论错 —— 只是「数的是几次」")
print("=" * 74)
print("  被重复计的是【同一个 pattern 的同一个 gap 条件】。")
print("  ⇒ 若 20 个 seed 里 17 个给出同一个 pattern，")
print("    那 17 次满分是同一件事说了 17 遍。")
print("  ⇒ 结论（gap≡0 ⇒ 满分）不变，但「无一例外」的分量要比 240 小。")

print()
print("== 我没测什么 ==")
print("  · 我没有验证「gap≡0 ⇒ 满分」在任何一个 pattern 上失败。")
print("    §C1 已给出先验理由（每相位计数符号 = 真值，无噪声下恒成立），")
print("    所以它【应当】全部满分 —— 那反而是它不构成发现的理由。")
print("  · 我只数 pattern 的不同，没有数 world 序列的不同。")
print("    world 的 seed = pat_seed*31+7，pattern 相同而 seed 不同 ⇒ 世界不同；")
print("    但无噪声时 world 完全由 pattern 决定 ⇒ 同 pattern 即同世界。")
