# -*- coding: utf-8 -*-
"""qianxing_abc_grow.py · 钳星 · 2026-12-01（2026-12-05 按 Coder 四条建议重写）

荣弦的方向：记忆的「重要」三股力 a(后果/因果) b(唤起/使用) c(强度/情绪)。
先只埋 a，看 b、c 能不能自己长出来。

⚠ 重写说明（2026-12-05）：
  原版两个缺陷，Coder 用 §C24 的分类点破了：
    corr(a,b)=0.025 是 A1 构造必然（b 纯随机抽，与 a 独立）
    corr(a,c)=0.673 是 A1 构造必然（c=|φ+噪声|，由 a 定义）
    52.88/43.81 是 B2 口径依赖（差来自 σ，不是"被骗"）
  按 Coder 四条建议改：
    [1] b 从纯随机改成「按重要性权重抽样」→ b 才有机会从 a 长出来
    [2] 加 mode='b_null' 随机基线（b 随机、s 只按 b 强化，不看 φ 也不看 c）
    [3] c 改成「系统性有偏高估」（测"骗"，不是"糊"），不再是 σ=0.3 无偏噪声
    [4] 表里补报 top1 命中

⚠ v2 结果（仍是中间态，不当下结论）：
    加权抽之后 corr(a,b) 三行仍 ≈0（-0.016/0.002/0.022）—— b 仍没从 a 长出来。
    根因：强化回路太弱，"按显著性加权抽"不足以让"真因果的事件被更多唤起"。
    那三个 mode 的 TopK 重叠仅 ~20%、top1 命中仅 4%——无论按 φ/c/b 强化，
    系统都抓不住"真正重要的那个"，因为这套玩具没有真正的"因果通道"。
    这个负结果本身也按 §C24 看：corr(a,c)=0.968 仍是 A1（c 由 a 定义），
    重叠≈20% 可能是实现缺陷而非"b 根本长不出"的结论。留待想清因果强化回路后再攻。

玩具世界：
  一个线性演化的标量场 x_t，每个事件 e 有隐藏真值 φ_e（真实因果权重，系统看不见）。
  系统表面能看到每条事件的 c（当刻信号幅度），并维护一个「显著性」s。

问：
  mode='a'   : s 按 φ 强化（理想，看 b 能否自然对齐 a）
  mode='c'   : s 按「有偏高估的 c」强化（测被骗会差多远）
  mode='b_null' : b 仍随机、s 只按 b 强化（随机基线，corr(a,b) 的对照）

只报数。不承担证明责任。这是沙盘，不是判据。
"""
from __future__ import annotations

import sys
for _sn in ("stdout", "stderr"):
    _st = getattr(sys, _sn, None)
    if _st is not None:
        try:
            _st.reconfigure(encoding="utf-8")
        except Exception:
            pass

import random


def corr(X, Y):
    n = len(X)
    mx = sum(X) / n
    my = sum(Y) / n
    num = sum((X[i] - mx) * (Y[i] - my) for i in range(n))
    dx = sum((X[i] - mx) ** 2 for i in range(n)) ** 0.5
    dy = sum((Y[i] - my) ** 2 for i in range(n)) ** 0.5
    return num / (dx * dy) if dx and dy else 0.0


def one_run(seed, mode, n=160, n_event=40, bias=0.3, eps=1e-6):
    """
    mode='a'     : s 按 φ（真实因果）强化
    mode='c'     : s 按 c_surface（有偏高估的表面强度）强化；c = φ*(1+bias) + 噪声
    mode='b_null': b 随机抽，s 只按 b 强化（随机基线）
    """
    rng = random.Random(seed)

    # 每个事件的隐藏真值 φ（真实因果权重）
    phi = [rng.random() for _ in range(n_event)]
    # 表面强度 c（有偏高估：系统性把强事件估得更高）+ 噪声
    c_surface = [p * (1.0 + bias) + rng.gauss(0, 0.1) for p in phi]

    b = [0] * n_event         # 唤起次数
    s = [0.0] * n_event       # 系统维护的显著性

    x = 0.0
    for t in range(n):
        if mode == 'b_null':
            # 随机抽（c 的基线：b 与 a 无关）
            e = rng.randrange(n_event)
        else:
            # 按「当前显著性」加权抽：越显著越容易被唤起 → b 有机会从 a 长出来
            weights = [max(s[i], 0.0) + eps for i in range(n_event)]
            e = rng.choices(range(n_event), weights=weights)[0]

        b[e] += 1
        x += phi[e] * rng.choice([-1, 1])

        if mode == 'a':
            s[e] += phi[e]           # 按真实因果强化
        elif mode == 'c':
            s[e] += c_surface[e]     # 按有偏表面强度强化（会被骗）
        elif mode == 'b_null':
            s[e] += b[e]             # 只按唤起次数强化（随机基线的对照）

    k = 8
    true_top = set(sorted(range(n_event), key=lambda i: phi[i], reverse=True)[:k])
    sys_top = set(sorted(range(n_event), key=lambda i: s[i], reverse=True)[:k])
    overlap = len(true_top & sys_top) / k
    # top1 命中
    true_top1 = max(range(n_event), key=lambda i: phi[i])
    sys_top1 = max(range(n_event), key=lambda i: s[i])
    top1_hit = 1.0 if true_top1 == sys_top1 else 0.0

    return {
        "overlap": overlap,
        "top1": top1_hit,
        "corr_ab": corr(phi, b),
        "corr_ac": corr(phi, c_surface),
        "corr_bc": corr(b, c_surface),
    }


def main():
    print("== 钳星 · 只埋 a，看 b 能否自己长出来（按 Coder 四条建议重写） ==")
    print()
    print(f"   {'mode':>8} {'TopK重叠':>9} {'top1命中':>9} "
          f"{'corr(a,b)':>10} {'corr(a,c)':>10} {'corr(b,c)':>10}")
    for mode in ("a", "c", "b_null"):
        ov = t1 = ab = ac = bc = 0.0
        n_seed = 100
        for seed in range(n_seed):
            r = one_run(seed, mode)
            ov += r["overlap"]
            t1 += r["top1"]
            ab += r["corr_ab"]
            ac += r["corr_ac"]
            bc += r["corr_bc"]
        print(f"   {mode:>8} {ov/n_seed:>9.2%} {t1/n_seed:>9.2%} "
              f"{ab/n_seed:>10.3f} {ac/n_seed:>10.3f} {bc/n_seed:>10.3f}")
    print()
    print("== 只报数。这句我没答：加权抽让 b 有机会从 a 长出来，但 b 最终是否真对齐 a，")
    print("   取决于强化回路够不够强；这里的 φ 是「因果」的极简代理，不是真因果。 ==")


if __name__ == "__main__":
    main()
