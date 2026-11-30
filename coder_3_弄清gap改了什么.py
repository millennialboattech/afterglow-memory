# -*- coding: utf-8 -*-
"""第二刀（修正版）：证实 gap≠0 时崩，且崩的原因是【相位错位】。

我第一刀写错了：
    预测用 counts[(N_TRAIN+1+s) % p]
    真值也取 pat[(N_TRAIN+1+s) % p]        ← 同源！必然相等
⇒ 拿同一个东西去证它自己。得出"gap=1 也是 40/40"是假的。

正确写法：
    预测 = sign(counts[(N_TRAIN + gap + s) % p])   ← 训练期累计的相位计数
    真值 = truth[N_TRAIN + gap + s]                ← 该步世界真值
    ⇒ 而 truth[start+s] 的相位是 (start+s) % p = (N_TRAIN+gap+s) % p
    ⇒ 咦，还是同相？

⇒ 所以真正的错位不是这样产生的。要看 readout 里 h 的【长度变化】。

关键：readout 期间 h 每步 append 一个真值，所以 len(h) 在变。
      state_predict 用 len(h) % p 取相位 —— 它取的是【当前时间】的相位。
      而训练期只见过 N_TRAIN 步。
      ⇒ gap 改变的是「训练结束后、探针开始前，世界走了几步但模型没看见」。
      ⇒ 但 hist = obs[:N_TRAIN] 固定！
      ⇒ 那么 gap 只是让【被比较的真值】后移 gap 步，
        而模型查的相位也随之后移 gap 步 —— 两边又同步了。

⇒ 所以要问：v8 里 gap 究竟改变了什么？
"""
import os
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "v8", os.path.join(HERE, "mion_mem_text_vs_state_v8.py"))
v8 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v8)


def trace(p, gap, seed=0):
    """逐步打印：len(h)、查的相位、counts 符号、真值、预测。"""
    pat = v8.make_pattern(p, seed)
    need = v8.N_TRAIN + 2 * p + v8.N_PROBE + 2
    obs, truth = v8.world(need, pat, seed=seed * 31 + 7)
    hist = obs[:v8.N_TRAIN]
    start = v8.N_TRAIN + gap
    pt = truth[start:start + v8.N_PROBE]

    h = list(hist)
    rows = []
    for step in range(len(pt)):
        c = [0] * p
        for t, v in enumerate(h):
            c[t % p] += 1 if v == 1 else -1
        idx = len(h) % p
        pred = 1 if c[idx] > 0 else 0
        rows.append((len(h), idx, c[idx], pt[step], pred))
        h.append(pt[step])
    return pat, start, rows


print("=" * 78)
print("P=5, seed=0：gap=0 vs gap=1 的逐步轨迹（前 8 步）")
print("=" * 78)
for gap in (0, 1):
    pat, start, rows = trace(5, gap)
    hit = sum(1 for _l, _i, _c, w, pr in rows if pr == w)
    print()
    print("gap=%d   pattern=%r   probe 起于 truth[%d]" % (gap, pat, start))
    print("   len(h) | 查相位 | counts | 真值 | 预测 | 中")
    for l, i, c, w, pr in rows[:8]:
        print("   %6d | %6d | %+5d | %4d | %4d | %s"
              % (l, i, c, w, pr, "✓" if pr == w else "✗"))
    print("   命中 %d/40" % hit)

print()
print("=" * 78)
print("疑问：为什么 gap 会让它崩？看 len(h) 的相位与真值相位的差")
print("=" * 78)
for gap in (0, 1, 2, 3, 4, 5, 6):
    pat, start, rows = trace(5, gap)
    hit = sum(1 for _l, _i, _c, w, pr in rows if pr == w)
    l0, i0, c0, w0, p0 = rows[0]
    print("gap=%-2d 起手 len(h)=%d → 查相位 %d ｜ 该步真值=%d（属于相位 %d）｜ "
          "相位差 = %d ｜ 命中 %d/40"
          % (gap, l0, i0, w0, (start) % 5, (i0 - start) % 5, hit))
