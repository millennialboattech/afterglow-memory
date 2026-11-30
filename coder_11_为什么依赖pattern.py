# -*- coding: utf-8 -*-
"""Coder 的第十一刀：acc 为什么依赖 pattern？—— 把它拆成「每相位的对错数」。

state_predict 每步做的事：
    counts[相位] 的符号 → 预测
    真值 = pattern[该步」

如果探针开始的相位是 q = (N_TRAIN + gap) % P，第 s 步查相位是 (q+s) % P，
真值也是 pattern[(q+s) % P] —— 那就应该恒对（§C1 的论证）。

但实测不是。所以我的论证漏了一步。这一刀直接抓现场：

对 (P=7, pattern=(0,1,1,1,0,0,0), seed=0, gap=1)：
  逐步打印 step / 查的相位 / counts 符号 / 预测 / 真值 / 对错
  再按相位汇总「对几个 / 错几个」

看：是不是某些相位系统性错？错的那几个相位，counts 符号和 pattern 什么关系？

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


def trace_one(v8, p, pat_seed, gap, show_steps=14):
    pattern = v8.make_pattern(p, pat_seed)
    need = v8.N_TRAIN + 2 * p + v8.N_PROBE + 2
    obs, truth = v8.world(need, pattern, seed=pat_seed * 31 + 7)
    hist = obs[:v8.N_TRAIN]
    start = v8.N_TRAIN + gap
    pt = truth[start:start + v8.N_PROBE]

    h = list(hist)
    per_phase = defaultdict(lambda: [0, 0])   # 相位 -> [对, 错]
    rows = []
    for step in range(len(pt)):
        counts = [0] * p
        for t, v in enumerate(h):
            counts[t % p] += 1 if v == 1 else -1
        idx = len(h) % p
        pred = 1 if counts[idx] > 0 else 0
        want = pt[step]
        ok = (pred == want)
        per_phase[idx][0 if ok else 1] += 1
        rows.append((step, idx, counts[idx], pred, want, ok))
        h.append(want)
    return pattern, rows, per_phase


def main():
    v8 = load("mion_mem_text_vs_state_v8.py")
    print("== 我做了什么 ==")
    print("  对固定的 (P, pattern, gap) 逐步打印，再按相位汇总对错数。")
    print(f"  环境 CPython {sys.version.split()[0]}")
    print()

    cases = [
        (7, 0, 1),
        (7, 0, 3),
        (5, 0, 1),
        (11, 0, 4),
    ]
    for p, seed, gap in cases:
        pattern, rows, per_phase = trace_one(v8, p, seed, gap)
        print("=" * 78)
        print(f"P={p}  seed={seed}  pattern={pattern}  gap={gap}")
        print("=" * 78)
        print(f"  {'step':<5}{'phase':<7}{'counts':>8}{'pred':>6}{'want':>6}{'ok':>4}")
        for (step, idx, c, pred, want, ok) in rows[:14]:
            print(f"  {step:<5}{idx:<7}{c:>8}{pred:>6}{want:>6}{'✓' if ok else '✗':>4}")
        print("  ...")
        print(f"  按相位汇总（相位: 对/错, 总计）")
        for idx in sorted(per_phase):
            ok, bad = per_phase[idx]
            print(f"    相位 {idx}: {ok} 对 / {bad} 错   (共 {ok+bad})")
        total_ok = sum(v[0] for v in per_phase.values())
        print(f"  合计 {total_ok}/{v8.N_PROBE}")
        print()

    print("== 我没测什么 ==")
    print("  · 只 4 个 case，不是全部。")
    print("  · 我没有推出正确公式，只把现场摆出来。")


if __name__ == "__main__":
    main()
