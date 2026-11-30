# -*- coding: utf-8 -*-
"""Coder 的第一刀：那条「240 次无一例外」是不是算术恒等式？

假设 H：state_predict 用 counts[len(history) % p] 取当前相位。
        probe 期间 readout 喂的是【真值】，
        所以 len(history) = N_TRAIN + gap + step，
        而 N_TRAIN % p 是常数 c，
        ⇒ 只要 gap ≡ 0 (mod p)，探针期每一步用的都是训练期里
          「同一个相位、被累计过 N_TRAIN/p 次」的那个计数。
        ⇒ 而 pattern 是周期的、无噪声的 ⇒ 那个计数【必然】与真值同号。
        ⇒ 所以 40/40 不是发现，是恒等式。

检验办法：不跑 240 次，只跑一次，把 counts 和目标相位打印出来，
          看 40/40 是否能在**不看结果**的情况下先验推出。
"""
import random

N_TRAIN = 400
N_PROBE = 40


def make_pattern(p, seed):
    rng = random.Random(seed)
    half = p // 2
    bits = [1] * half + [0] * (p - half)
    rng.shuffle(bits)
    return bits


def state_counts(history, p):
    counts = [0] * p
    for t, v in enumerate(history):
        counts[t % p] += 1 if v == 1 else -1
    return counts


def main():
    print("=" * 70)
    print("检验：gap ≡ 0 时的 40/40 能不能先验推出？")
    print("=" * 70)
    for p in (3, 5, 7, 11):
        pat = make_pattern(p, 0)
        need = N_TRAIN + 2 * p + N_PROBE + 2
        truth = [pat[t % p] for t in range(need)]
        hist = truth[:N_TRAIN]          # 无噪声 ⇒ obs == truth

        counts = state_counts(hist, p)
        c = N_TRAIN % p
        print()
        print("P=%d  pattern=%r  N_TRAIN%%P=%d" % (p, pat, c))
        print("  训练 400 步后的每相位计数:", counts)
        print("  每个相位被访问次数:", [N_TRAIN // p + (1 if i < c else 0)
                                     for i in range(p)])
        # 每个相位的真值
        phase_truth = [pat[i] for i in range(p)]
        print("  每个相位的真值:", phase_truth)
        # 计数符号是否与真值一致？
        agree = all((counts[i] > 0) == (phase_truth[i] == 1) for i in range(p))
        print("  ⇒ 所有相位的计数符号都等于真值 ?", agree)

        # gap ≡ 0 时，探针每一步用哪个相位
        gap = 0
        used = [(N_TRAIN + gap + s) % p for s in range(3)]
        print("  gap=0 时探针前 3 步查的相位:", used,
              "→ 计数符号:", [counts[i] for i in used])
        # 先验推断：若上面 agree 为真，则每步都必然命中
        print("  ⇒ 能否【不看结果】推出 40/40：", agree)

    print()
    print("=" * 70)
    print("第二个问题：gap ≠ 0 时的中位数，是不是也能先验算出来？")
    print("=" * 70)
    for p in (3, 5, 7, 11):
        pat = make_pattern(p, 0)
        counts = state_counts([pat[t % p] for t in range(N_TRAIN)], p)
        # gap = 1（最简单的情形）：每一步查 (i+1) 相位，拿它与 i 相位真值比
        hit = 0
        for s in range(N_PROBE):
            i = (N_TRAIN + 1 + s) % p          # 被查的相位
            want = pat[(N_TRAIN + 1 + s) % p]  # 该步真值 = 该相位真值
            pred = 1 if counts[i] > 0 else 0
            if pred == want:
                hit += 1
        print("P=%2d  gap=1 先验算出的命中数 = %d/40" % (p, hit))


if __name__ == "__main__":
    main()
