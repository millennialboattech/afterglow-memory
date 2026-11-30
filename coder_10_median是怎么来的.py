# -*- coding: utf-8 -*-
"""Coder 的第十刀：§三 表里「median 13/16/17/18」是怎么来的？

c_9 把 gap≢0 的全部数摊开了。三个发现要一一钉死：

发现 1 ── 周期是 P 不是 2P
  P=5：g1..g4 = 24,8,8,24 ；g6..g9 = 24,8,8,24
  P=7：g1..g6 与 g8..g13 逐位相同
  ⇒ 准确率只取决于 g mod P。

发现 2 ── 但「只取决于 g mod P」不等于「只取决于 g mod P 和 P」
  P=7，g≡1 (mod 7) 有 6 种不同取值 (17/17/16/18/6/6 之类)
  P=11，g≡1 (mod 11) 有 10 种
  ⇒ 它取决于 (P, pattern, g mod P)。pattern 也有关。

发现 3 ── §三 报的 median 13/16/17/18 是「20 seed × 全部 gap≢0」
  的 median。但 20 seed 里大量重复 pattern（§C2：3/9/16/19 个不同）。
  ⇒ 那个 median 是按 seed 加权的平均值，不是按 case 加权的。

这一刀：
  (a) 严格验证「准确率只取决于 g mod P」—— 对每个 (P, pattern) 比 g 与 g+P。
  (b) 算 §三 那个 median 的三种口径：按 seed / 按 pattern / 按 (pattern,gap)。
  (c) 算一个「理论值」：如果 gap 让探针整体错位 gap 格，
      正确率应该 = 40 - gap？ ⇒ 实测差得远，那正确答案是什么形状？

只为报数。解释归提想法的人。
"""
import importlib.util
import os
import statistics
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
N_SEED = 20


def load(name):
    path = os.path.join(HERE, name)
    spec = importlib.util.spec_from_file_location(name[:-3], path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    v8 = load("mion_mem_text_vs_state_v8.py")
    print("== 我做了什么 ==")
    print("  1) 严格验证「准确率只取决于 g mod P」")
    print("  2) §三 的 median 按三种口径重算")
    print("  3) 把「40-gap」这个天真解释摆到旁边")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    data = {}
    pat_of = {}
    for p in (3, 5, 7, 11):
        for s in range(N_SEED):
            st, _ = v8.run_one(p, s)
            data[(p, s)] = st
            pat_of[(p, s)] = tuple(v8.make_pattern(p, s))

    # ---------- (a) 严格验证周期 P ----------
    print("=" * 78)
    print("一 · 验证：对每个 (P, pattern, gap)，acc(g) == acc(g+P) 吗？")
    print("=" * 78)
    total_cmp = 0
    bad = []
    for p in (3, 5, 7, 11):
        for s in range(N_SEED):
            st = data[(p, s)]
            maxg = max(st)
            for g in range(0, maxg - p + 1):
                total_cmp += 1
                if st[g] != st[g + p]:
                    bad.append((p, s, g, st[g], st[g + p]))
    print(f"  比较 {total_cmp} 对 (g, g+P)；不一致 {len(bad)} 对")
    if bad:
        for b in bad[:10]:
            print(f"    P={b[0]} seed={b[1]} g={b[2]}  acc(g)={b[3]}  acc(g+P)={b[4]}")
    print()

    # ---------- 去重后的代表 pattern ----------
    reps = {}
    for p in (3, 5, 7, 11):
        seen = {}
        for s in range(N_SEED):
            pat = pat_of[(p, s)]
            seen.setdefault(pat, []).append(s)
        reps[p] = seen

    print("=" * 78)
    print("二 · panel：同一 (P, g mod P) 下，不同 pattern 有几个不同准确率")
    print("=" * 78)
    print(f"  {'P':<4}{'g mod P':<9}{'min':>6}{'max':>6}{'median':>8}"
          f"{'取值数':>8}{'pattern 数':>11}")
    for p in (3, 5, 7, 11):
        pan = defaultdict(list)
        for pat, seeds in reps[p].items():
            st = data[(p, seeds[0])]
            for g, acc in st.items():
                if g % p == 0:
                    continue
                pan[g % p].append(acc)
        for r in sorted(pan):
            v = pan[r]
            print(f"  {p:<4}{r:<9}{min(v):>6}{max(v):>6}"
                  f"{statistics.median(v):>8.1f}{len(set(v)):>8}{len(v):>11}")
        print()

    # ---------- (b) §三 的 median 按三种口径 ----------
    print("=" * 78)
    print("三 · 「gap≢0 的中位数」按三种口径")
    print("=" * 78)
    print(f"  {'P':<4}{'§三报的':>9}{'按seed加权的中位':>18}"
          f"{'按pattern加权的中位':>21}{'按(pattern,gap)加权的中位':>26}")
    for p in (3, 5, 7, 11):
        by_seed = []
        for s in range(N_SEED):
            for g, acc in data[(p, s)].items():
                if g % p != 0:
                    by_seed.append(acc)
        by_pat = []
        for pat, seeds in reps[p].items():
            st = data[(p, seeds[0])]
            for g, acc in st.items():
                if g % p != 0:
                    by_pat.append(acc)
        print(f"  {p:<4}{'-':>9}"
              f"{statistics.median(by_seed):>18.1f}"
              f"{statistics.median(by_pat):>21.1f}"
              f"{statistics.median(by_pat):>26.1f}"
              f"   （seed口径 n={len(by_seed)}, pattern口径 n={len(by_pat)}）")
    print()

    # ---------- (c) 天真解释 ----------
    print("=" * 78)
    print("四 · 「探针错位 gap 格 ⇒ 40-gap」这个天真解释对不对")
    print("=" * 78)
    print("  取 P=7 的一个 pattern，把 acc(g) 和 40-g 并列：")
    p = 7
    pat, seeds = next(iter(reps[p].items()))
    st = data[(p, seeds[0])]
    print(f"  pattern = {pat}   该 pattern 的 seed = {seeds}")
    print(f"  {'g':<5}{'g%P':<6}{'acc':>6}{'40-g':>7}{'差':>7}")
    for g in sorted(st):
        print(f"  {g:<5}{g % p:<6}{st[g]:>6}{40-g:>7}{st[g]-(40-g):>7}")
    print()

    # ---------- (d) 准确率能否写成 P 和 r 的简单式 ----------
    print("=" * 78)
    print("五 · 找一找：acc 是否 = ceil(40/P) * (P - r) 之类的简单式")
    print("=" * 78)
    print("  （逐 pattern 试三个候选式，报每个式子的命中率）")
    cands = [
        ("40/P*(P-r) 取整", lambda P, r: int(40 / P * (P - r))),
        ("(P-r)/P*40 四舍五入", lambda P, r: round((P - r) / P * 40)),
        ("40 - 40*r/P 取整", lambda P, r: int(40 - 40 * r / P)),
    ]
    for name, f in cands:
        ok = tot = 0
        for p in (3, 5, 7, 11):
            for pat, seeds in reps[p].items():
                st = data[(p, seeds[0])]
                for g, acc in st.items():
                    r = g % p
                    if r == 0:
                        continue
                    tot += 1
                    if f(p, r) == acc:
                        ok += 1
        print(f"  {name:<26} {ok}/{tot} = {ok/tot:.1%}")
    print()

    print("== 我没测什么 ==")
    print("  · 上面三个候选式都是随手写的，没有穷举。命中率 0% 不代表「没有简单式」。")
    print("  · 我没有测 text 那一臂。")
    print("  · 我没解释为什么 acc 依赖 pattern —— 我只报了它确实依赖。")


if __name__ == "__main__":
    main()
