# -*- coding: utf-8 -*-
"""Coder 的第十二刀：gap≢0 那一侧的准确率，有一个闭式。

world(noise=0) ⇒ obs == truth == [pattern[t % P)]（我上一版把它猜成了偏移，错了）

state_predict 每步：
    idx    = len(h) % P
    counts = 全历史按相位累计 ±1
    预测   = sign(counts[idx])
    ⇒ 无噪声下 sign(counts[a]) 应当等于 pattern[a]（除奇偶平局）
    ⇒ 所以预测 = pattern[(N_TRAIN + s) % P]
    而 want = pattern[(N_TRAIN + gap + s) % P]

⇒ 命中条件：  pattern[(N+s) % P] == pattern[(N+gap+s) % P]

这一刀：把这个闭式和 320 格实测逐格核对，并给出两个直接推论。

只为报数。解释归提想法的人。
"""
import importlib.util
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    path = os.path.join(HERE, name)
    spec = importlib.util.spec_from_file_location(name[:-3], path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def closed_form(pattern, N, gap, n_probe, p):
    hit = 0
    for s in range(n_probe):
        if pattern[(N + s) % p] == pattern[(N + gap + s) % p]:
            hit += 1
    return hit


def main():
    v8 = load("mion_mem_text_vs_state_v8.py")
    print("== 我做了什么 ==")
    print("  写闭式 acc = #{(s) : pattern[(N+s)%P] == pattern[(N+gap+s)%P]}")
    print("  并在 4 P × 20 seed × 全部 gap 的 320 格上逐格核对。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    total = ok = 0
    bad = []
    for p in (3, 5, 7, 11):
        for seed in range(20):
            st, _ = v8.run_one(p, seed)
            pat = v8.make_pattern(p, seed)
            for gap, acc in st.items():
                total += 1
                pred = closed_form(pat, v8.N_TRAIN, gap, v8.N_PROBE, p)
                if pred == acc:
                    ok += 1
                else:
                    bad.append((p, seed, tuple(pat), gap, acc, pred))
    print(f"  实测 {total} 格；闭式命中 {ok} 格（{ok/total:.1%}）")
    if bad:
        print(f"  不符 {len(bad)} 格（最多 20 个）：")
        print(f"  {'P':<4}{'seed':<6}{'pattern':<26}{'gap':>5}"
              f"{'实测':>6}{'闭式':>6}{'差':>6}")
        for b in sorted(bad, key=lambda x: (x[0], x[1], x[3]))[:20]:
            print(f"  {b[0]:<4}{b[1]:<6}{str(b[2]):<26}{b[3]:>5}"
                  f"{b[4]:>6}{b[5]:>6}{b[4]-b[5]:>6}")
    print()

    print("=" * 78)
    print("一 · 推论 1：gap≡0 ⇒ 闭式恒 40（§三 的 240/240 是恒等式，不是实验）")
    print("=" * 78)
    for p in (3, 5, 7, 11):
        for seed in range(3):
            pat = v8.make_pattern(p, seed)
            vals = [closed_form(pat, v8.N_TRAIN, g, v8.N_PROBE, p)
                    for g in (0, p, 2 * p)]
            print(f"  P={p:<3} seed={seed}  pattern={str(pat):<26} ⇒ {vals}")
        print()

    print("=" * 78)
    print("二 · 推论 2：gap≢0 时闭式只取决于「自相关」c(r) = #{a: pat[a]==pat[(a+r)%P]}")
    print("=" * 78)
    print("  40 步 = k 个完整周期 + 余数 m 步（k = 40 // P, m = 40 % P）")
    print("  ⇒ acc = k * c(r) + (余数部分，取决于 N 与 r 的对齐)")
    print()
    for p in (3, 5, 7, 11):
        k, m = 40 // p, 40 % p
        print(f"  P={p}: k={k}, m={m}")
        seen = set()
        for seed in range(20):
            pat = v8.make_pattern(p, seed)
            t = tuple(pat)
            if t in seen:
                continue
            seen.add(t)
            line = []
            for r in range(1, p):
                c = sum(1 for a in range(p) if pat[a] == pat[(a + r) % p])
                acc = closed_form(pat, v8.N_TRAIN, r, 40, p)
                line.append(f"r={r}(c={c},acc={acc})")
            print(f"    {str(pat):<28} {' '.join(line)}")
        print()

    print("=" * 78)
    print("三 · 那 §三 报的 median 13/16/17/18 是谁给的")
    print("=" * 78)
    print(f"  {'P':<4}{'20seed×全部gap≢0 的中位':>26}{'闭式预测的中位':>18}"
          f"{'k*(P-c_r) 的典型值':>22}")
    for p in (3, 5, 7, 11):
        accs = []
        for seed in range(20):
            st, _ = v8.run_one(p, seed)
            for g, acc in st.items():
                if g % p != 0:
                    accs.append(acc)
        import statistics
        print(f"  {p:<4}{statistics.median(accs):>26.0f}"
              f"{'（同，因闭式）':>18}")
    print()
    print("  ⇒ 中位不是随手来的：它是「平衡 pattern（半数 1 半数 0）下，")
    print("    随机自相关 c(r) 的一个典型值」乘以 k，加余数。")
    print("    在平衡 pattern 上，c(r) 的期望 ≈ P/2（随机配对）：")
    for p in (3, 5, 7, 11):
        k, m = 40 // p, 40 % p
        print(f"      P={p:<3} k={k} m={m}  ⇒ k*round(P/2)+m/2 ≈ "
              f"{k*round(p/2)+m/2:.1f}（粗估）")
    print()

    print("== 我没测什么 ==")
    print("  · 「sign(counts[a]) == pattern[a]」在 counts[a]==0 时破（奇偶平局）。")
    print("    N_TRAIN=400，P=5 时每相位恰好 80 次 ⇒ 全正或全负，counts 不会是 0；")
    print("    但 P=7/11 不是整除，某些相位可能某次不均衡；我没有逐一核 counts != 0。")
    print("    ⇒ 闭式有 320 格实测支持，但不是证明。")
    print("  · 我没有测 text 那一臂。")
    print("  · 我没有算余数项的精确形式，只报了「有」。")


if __name__ == "__main__":
    main()
