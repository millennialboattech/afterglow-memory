# -*- coding: utf-8 -*-
"""
ashu_noise_confound.py  ·  阿枢 · 2026-12-01

挑 Mion §二十 留下的那条「我没答」：

  §二十 说：噪声 ≤5% 时逐 pattern 窗口稳定在 6~8，10% 时 k=5 变宽到 20，
           20% 时变到 57 ⇒「末尾决定」需要干净历史。
  但它自己留了一句混杂没分开：
     「准确率在噪声 0.10 掉到 16/40 —— 那时『末尾决定』变宽，
       可能只是模型没学好。这个混杂我没分开。」

  这一刀就分它：把「窗口变宽」这件事，按【模型在该噪声下学没学好(准确率)】
  分层 / 配对来看。如果宽度是跟着【准确率崩塌】走的，而不是跟着【噪声本身】走的，
  那 §二十 那条"需要干净历史"就该被收窄成"需要模型还学得住"。

  纪律：不改 v27 一行，import 它的 analyze 借真引擎。纯标准库。
  Mion 只跑了 20 个 pattern；我把样本加密到 200，顺手补她 §三十九 那种"点太少"的坑。
"""
from __future__ import annotations
import os
import sys
import time
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mion_mem_text_vs_state_v27 as m27   # 借引擎：analyze / world / train 全用它原件

P = m27.P_FIX            # 5
PER_PHASE = m27.PER_PHASE  # 36
NOISES = (0.0, 0.02, 0.05, 0.10, 0.20)
N_PAT = 200              # 加密：Mion 用 20，这里 200


def collect(k):
    """返回 data[noise] = list of (pattern_seed, acc, wsize)"""
    data = {}
    for noise in NOISES:
        rows = []
        for s in range(N_PAT):
            hit, acc, _ = m27.analyze(k, P, PER_PHASE, noise, s)
            rows.append((s, acc, len(hit)))
        data[noise] = rows
    return data


def pearson(xs, ys):
    n = len(xs)
    if n < 2:
        return float("nan")
    mx = sum(xs) / n
    my = sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx == 0 or syy == 0:
        return float("nan")
    return sxy / (sxx ** 0.5 * syy ** 0.5)


def median(vals):
    return st.median(vals) if vals else float("nan")


def main():
    t0 = time.time()
    lines = []

    def emit(s=""):
        print(s, flush=True)
        lines.append(s)

    emit("引擎 import 自 mion_mem_text_vs_state_v27（未改一行）")
    emit("P=%d  per_phase=%d  训练条数=%d  probe=40  lr=%.2f  pattern 数=%d"
         % (P, PER_PHASE, P * PER_PHASE, m27.LR, N_PAT))
    emit("窗口宽 = 翻动该训练位置后，40 步读数会变的位置数(len(hit))")
    emit()

    for k in (P, P - 1):
        data = collect(k)
        emit("========  k = %d ========" % k)

        # [A] 无条件复现（应与 §二十 同形：6→6→7→20→57 / 8→8→8→9→27）
        emit("[A] 无条件（全 pattern）：acc 范围 / 窗口中位 —— 对照 §二十")
        emit("   noise   acc(min..max)   窗口中位   窗口均值")
        for noise in NOISES:
            accs = [r[1] for r in data[noise]]
            ws = [r[2] for r in data[noise]]
            emit("   %4.2f   %3d..%3d/40     %6.1f     %6.1f"
                 % (noise, min(accs), max(accs), median(ws), sum(ws) / len(ws)))
        emit()

        # [B] 按准确率分层：同一噪声下，acc 越高，窗口是不是越窄？
        emit("[B] 按准确率分层（每格: n 条数 | 窗口中位）")
        bands = [(40, 40), (36, 39), (30, 35), (24, 29), (16, 23), (0, 15)]
        header = "   noise \\ acc  " + "".join("%-14s" % ("%d..%d" % (a, b)) for a, b in bands)
        emit(header)
        for noise in NOISES:
            row = "   %4.2f      " % noise
            for a, b in bands:
                sub = [r[2] for r in data[noise] if a <= r[1] <= b]
                row += "%-14s" % ("%d | %.1f" % (len(sub), median(sub)) if sub else "-")
            emit(row)
        emit()

        # [C] acc 与 窗口 的皮尔逊相关（每个噪声档，以及全体）
        emit("[C] 相关 corr(准确率, 窗口宽)：越负 = 宽度越是被『学不好』解释")
        for noise in NOISES:
            accs = [r[1] for r in data[noise]]
            ws = [r[2] for r in data[noise]]
            emit("   noise %4.2f  corr = %+.3f   (n=%d)"
                 % (noise, pearson(accs, ws), len(accs)))
        allacc = [r[1] for n in NOISES for r in data[n]]
        allws = [r[2] for n in NOISES for r in data[n]]
        emit("   全体        corr = %+.3f   (n=%d)"
             % (pearson(allacc, allws), len(allacc)))
        emit()

        # [D] 配对：同一 pattern，按『该噪声下 acc 是否仍满 40』分两组，看窗口
        #     关键判据：若仍满 40 的那组，在噪声 0.20 的窗口 ≈ 噪声 0 的窗口
        #     ⇒ 说明是『模型没学好』在推宽窗口，不是噪声本身。
        emit("[D] 配对（同 pattern）：acc=40 组 vs 掉到<40 组，各自的窗口中位")
        base0 = {r[0]: r[2] for r in data[0.0]}  # pattern -> 窗口@noise0
        emit("   noise   仍acc40(n)  其窗口中位   掉了(n)   其窗口中位   全体@0中位")
        full0 = median([r[2] for r in data[0.0]])
        for noise in NOISES[1:]:
            stay = [r[2] for r in data[noise] if r[1] == 40]
            drop = [r[2] for r in data[noise] if r[1] < 40]
            emit("   %4.2f   %6d      %6.1f     %6d     %6.1f     %6.1f"
                 % (noise, len(stay), median(stay), len(drop), median(drop), full0))
        emit()

        # [E] 只看『每个噪声下都答满 40』的稳健 pattern 子集，窗口随噪声还动吗
        ever40 = set(range(N_PAT))
        for noise in NOISES:
            ever40 &= {r[0] for r in data[noise] if r[1] == 40}
        ever40 = sorted(ever40)
        emit("[E] 全噪声档都答满 40/40 的『铁杆』pattern 共 %d 条，它们的窗口随噪声："
             % len(ever40))
        for noise in NOISES:
            m = {r[0]: r[2] for r in data[noise]}
            ws = [m[s] for s in ever40]
            emit("   noise %4.2f  窗口中位 %.1f  均值 %.1f"
                 % (noise, median(ws), (sum(ws) / len(ws)) if ws else float('nan')))
        emit()
        emit("(k=%d 小计 %.1fs)" % (k, time.time() - t0))
        emit()

    emit("(总耗时 %.1fs)" % (time.time() - t0))

    out = os.path.join(HERE, "ashu_noise_confound.md")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("# §二十 的准确率混杂：窗口变宽是随噪声、还是随『模型没学好』？（阿枢，2026-12-01，本机 Python %s）\n\n"
                % sys.version.split()[0])
        f.write("> 借 mion_mem_text_vs_state_v27.analyze 真引擎，一字未改。纯标准库。\n")
        f.write("> 窗口宽 = 翻动某训练位置后 40 步读数会变的位置数（§二十 同一定义）。\n")
        f.write("> 与 §二十 唯一不同：pattern 从 20 加密到 200；并按准确率分层/配对。\n\n")
        f.write("```text\n")
        f.write("\n".join(lines))
        f.write("\n```\n")
    print("(已写 ashu_noise_confound.md)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
