# -*- coding: utf-8 -*-
"""第二刀：我的先验算 gap=1 得 40/40，而 §三 报的是 8..24。谁错？

先复核我的算式：
  gap=1 时，探针第 s 步 → len(history)=N_TRAIN+1+s
  state_predict 查 counts[(N_TRAIN+1+s) % p]
  该步真值 = pattern[(N_TRAIN+1+s) % p]
  ⇒ 如果 counts 符号 = pattern 真值（无噪声下恒成立），
    那么【任何】gap 都该是 40/40。

⇒ 那 §三 的 8..24 是从哪来的？

可能性 A：readout 期间 hist 被 append，state_predict 看到的是【含 probe 真值】的历史。
          那么 counts 会持续被 probe 真值污染 —— 但仍与 truth 一致。
可能性 B：§三 的 8..24 来自【不同 pattern seed】，不是 seed=0。
可能性 C：我看错了 —— v8 里根本不是按 gap 平移 probe 起点。
"""
import random
import importlib.util
import sys
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "v8", os.path.join(HERE, "mion_mem_text_vs_state_v8.py"))
v8 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v8)

print("=" * 72)
print("A · 直接用 v8 的 run_one 跑，看 gap=1 到底多少")
print("=" * 72)
for p in (3, 5, 7, 11):
    st, tx = v8.run_one(p, 0)
    zeros = [v for g, v in st.items() if g % p == 0]
    nonzero = [v for g, v in st.items() if g % p != 0]
    print("P=%-2d  gap≡0: %s   gap=1: %s   gap≢0 范围: %d..%d"
          % (p, zeros, st[1], min(nonzero), max(nonzero)))

print()
print("=" * 72)
print("B · 我那步算式 vs v8：state_predict 收到的是什么历史？")
print("=" * 72)
p = 5
pat = v8.make_pattern(p, 0)
need = v8.N_TRAIN + 2 * p + v8.N_PROBE + 2
obs, truth = v8.world(need, pat, seed=0 * 31 + 7)
hist = obs[:v8.N_TRAIN]
print("pattern:", pat)
print("N_TRAIN % p =", v8.N_TRAIN % p)

# 复刻 readout，但记录每步 state_predict 看到的 counts
for gap in (0, 1):
    h = list(hist)
    start = v8.N_TRAIN + gap
    pt = truth[start:start + v8.N_PROBE]
    preds = []
    signs = []
    wants = []
    for step in range(len(pt)):
        counts = v8.state_predict.__globals__  # 只是为了拿到函数；下面自己算
        c = [0] * p
        for t, v in enumerate(h):
            c[t % p] += 1 if v == 1 else -1
        idx = len(h) % p
        signs.append(c[idx])
        preds.append(1 if c[idx] > 0 else 0)
        wants.append(pt[step])
        h.append(pt[step])
    hit = sum(1 for a, b in zip(preds, wants) if a == b)
    print("gap=%d  →  %d/40" % (gap, hit))
    print("   前 6 步查的 counts 符号:", signs[:6])
    print("   前 6 步真值            :", wants[:6])
    print("   前 6 步预测            :", preds[:6])
