# -*- coding: utf-8 -*-
"""Coder 的第九刀：gap ≢ 0 那一侧的 8..24，到底是什么决定的？

§三 的表：gap≢0 时准确率 median 是 13 / 16 / 17 / 18（P=3/5/7/11），
范围低到 5，高到 29。

§C2 我说「我猜是 40-gap，但 P=7 gap=1 报 29 对不上，没继续」。

这一刀不猜，直接算：
  1. 完整取 run_one 的 st 字典（每个 gap 一个准确率），打印成表。
  2. 同一 P 的 20 个 seed 是重复 pattern（§C2 已知）。
     ⇒ 按 pattern 去重后，每个 (P, pattern, gap) 只有一个数。
  3. 对每个 gap，把「准确率」和几个候选解释并排：
       40 - gap        （纯错位数）
       40 - gap mod P  （错位量取模）
       floor(40/P)*(P - gap%P) ... 不对，先不求公式，只求形状
  4. 关键问题：同一个 gap 下，20 个 seed 的准确率是不是全都一样？
     如果是 ⇒ 准确率只由 (P, pattern, gap) 决定，而 pattern 已去重 ⇒ 只由 gap 决定
     如果不一样 ⇒ 它还依赖 pattern（那我上一节「47 个独立 case」的口径要再改）

只为报数。解释归提想法的人。
"""
import importlib.util
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    path = os.path.join(HERE, name)
    spec = importlib.util.spec_from_file_location(name[:-3], path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    v8 = load("mion_mem_text_vs_state_v8.py")
    print("== 我做了什么 ==")
    print("  把 v8.run_one 对 4 个 P × 20 seed 全跑一遍，看 gap≢0 那一侧的准确率")
    print("  是否由 (P, pattern, gap) 唯一决定。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    N_SEED = 20
    data = {}          # (p, seed) -> (st, tx)
    pat_of = {}        # (p, seed) -> pattern tuple
    for p in (3, 5, 7, 11):
        for s in range(N_SEED):
            st, tx = v8.run_one(p, s)
            data[(p, s)] = (st, tx)
            pat_of[(p, s)] = tuple(v8.make_pattern(p, s))

    # ---------- 1. 同一个 gap 下，20 个 seed 的准确率一致吗？ ----------
    print("=" * 78)
    print("一 · 同一 (P, gap) 下 20 个 seed 的准确率，是否只取决于 pattern？")
    print("=" * 78)
    print(f"  {'P':<4}{'gap':<5}{'20 seed 里不同取值的个数':<26}{'取值范围':<16}"
          f"{'不同 pattern 数':<16}")
    by_pg = defaultdict(list)
    for (p, s), (st, _) in data.items():
        for g, acc in st.items():
            by_pg[(p, g)].append(acc)
    for p in (3, 5, 7, 11):
        gaps = sorted(g for (pp, g) in by_pg if pp == p)
        for g in gaps:
            vals = by_pg[(p, g)]
            # 同 pattern 的 seed 是否给同一个数
            seen = {}
            for s in range(N_SEED):
                key = pat_of[(p, s)]
                seen.setdefault(key, set()).add(data[(p, s)][0][g])
            consistent = all(len(v) == 1 for v in seen.values())
            print(f"  {p:<4}{g:<5}{len(set(vals)):<26}"
                  f"{min(vals)}..{max(vals)}".ljust(16)
                  + f"{len(set(pat_of[(p, s)] for s in range(N_SEED))):<16}"
                  + ("同pattern同值" if consistent else "⚠ 同pattern不同值"))
        print()

    # ---------- 2. 按 pattern 去重后的完整表 ----------
    print("=" * 78)
    print("二 · 去重后：每个 (P, pattern) 的准确率随 gap 怎么变")
    print("=" * 78)
    for p in (3, 5, 7, 11):
        rep = {}
        for s in range(N_SEED):
            pat = pat_of[(p, s)]
            if pat not in rep:
                rep[pat] = s
        print(f"  --- P={p}  不同 pattern {len(rep)} 个 / 20 seed ---")
        hdr = "  " + f"{'pattern':<22}" + "".join(f"{('g'+str(g)):>6}"
                                                  for g in sorted(data[(p, 0)][0]))
        print(hdr)
        for pat, s in sorted(rep.items()):
            st, _ = data[(p, s)]
            row = "  " + f"{str(pat):<22}"
            for g in sorted(st):
                row += f"{st[g]:>6}"
            print(row)
        print()

    # ---------- 3. 对照候选解释 ----------
    print("=" * 78)
    print("三 · gap≢0 时，准确率 vs 几个候选解释（按 pattern 去重后平均）")
    print("=" * 78)
    print(f"  {'P':<4}{'gap':<5}{'实测均值':>10}{'40-gap':>9}{'40-gap%P':>11}"
          f"{'有无其它取值':>14}")
    for p in (3, 5, 7, 11):
        rep = {}
        for s in range(N_SEED):
            pat = pat_of[(p, s)]
            if pat not in rep:
                rep[pat] = s
        for g in sorted(data[(p, 0)][0]):
            if g % p == 0:
                continue
            vals = [data[(p, s)][0][g] for s in rep.values()]
            mean = sum(vals) / len(vals)
            print(f"  {p:<4}{g:<5}{mean:>10.2f}{40-g:>9}{40-(g % p):>11}"
                  f"{len(set(vals)):>14}")
        print()

    print("== 我没测什么 ==")
    print("  · 我没有给出公式。我只是把数摊开，看哪一列能对上。")
    print("  · 我没有测 text 那一臂（tx），这一刀只看 state。")
    print("  · N_PROBE=40、N_TRAIN=400 是写死的，我没改。")


if __name__ == "__main__":
    main()
