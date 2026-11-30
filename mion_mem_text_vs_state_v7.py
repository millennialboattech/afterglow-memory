"""原型 v7：把变量换成正确的那个 —— gap（probe 起点 − 历史长度）。

v5 我以为是「start mod P」，实际是「gap」：
  v5 里历史恒为 obs[:400]，probe 起点从 400 走到 499
  ⇒ start=401 意味着历史停在 399、probe 从 401 开始，中间漏掉 obs[400]
  ⇒ 变的是 gap = start − 400，不是 start mod P

v6 把 probe 起点钉在历史末端（gap 恒为 0）⇒ 全 40/40，我的预测被证伪。

⇒ v7 固定 N_TRAIN，只变 gap 0..14，看：
   ① 两臂对 gap 的敏感度
   ② gap 是否以 P 为周期

只为报数。解释归提想法的人。
"""
import random

P = 5
K_TEXT = 6
N_PROBE = 40
N_TRAIN = 400


def world(n, seed, noise=0.0):
    rng = random.Random(seed)
    pattern = [1, 0, 1, 1, 0]
    obs, truth = [], []
    for t in range(n):
        v = pattern[t % P]
        truth.append(v)
        obs.append(1 - v if rng.random() < noise else v)
    return obs, truth


def text_predict(history):
    table = {}
    for ctx_len in range(1, K_TEXT + 1):
        d = {}
        for i in range(len(history) - ctx_len):
            key = tuple(history[i:i + ctx_len])
            d.setdefault(key, {}).setdefault(history[i + ctx_len], 0)
            d[key][history[i + ctx_len]] += 1
        table[ctx_len] = d
    for ctx_len in range(min(K_TEXT, len(history)), 0, -1):
        key = tuple(history[-ctx_len:])
        votes = table[ctx_len].get(key)
        if votes:
            return max(sorted(votes), key=lambda k: votes[k])
    return 1 if sum(history) * 2 >= len(history) else 0


def state_predict(history):
    counts = [0] * P
    for t, v in enumerate(history):
        counts[t % P] += 1 if v == 1 else -1
    return 1 if counts[len(history) % P] > 0 else 0


def readout(fn, history, probe_truth):
    h = list(history)
    out = []
    for step in range(len(probe_truth)):
        v = fn(h)
        out.append(v)
        h.append(probe_truth[step])
    return out


def hits(pred, truth):
    return sum(1 for a, b in zip(pred, truth) if a == b)


def main():
    need = N_TRAIN + 20 + N_PROBE + 1
    obs, truth = world(need, seed=7)
    hist = obs[:N_TRAIN]
    print("原型 v7：固定训练长度，只变 gap（probe 起点 − 历史长度）")
    print(f"周期 {P}；训练 {N_TRAIN}；probe {N_PROBE} 步；seed=7；无噪声")
    print()
    print(f"  {'gap':>5} {'gap mod P':>10} {'文本臂':>8} {'状态臂':>8}")
    rows = []
    for gap in range(15):
        start = N_TRAIN + gap
        pt = truth[start:start + N_PROBE]
        assert len(pt) == N_PROBE, f"probe 截短: gap={gap}"
        a = hits(readout(text_predict, hist, pt), pt)
        b = hits(readout(state_predict, hist, pt), pt)
        rows.append((gap, gap % P, a, b))
        print(f"  {gap:>5} {gap % P:>10} {a:>8} {b:>8}")
    print()

    by_phase = {}
    for gap, ph, a, b in rows:
        by_phase.setdefault(ph, set()).add((a, b))
    print("  按 gap mod P 归并（每组应只有一个值对）：")
    ok = True
    for ph in sorted(by_phase):
        vals = by_phase[ph]
        mark = "✓" if len(vals) == 1 else "✗"
        if len(vals) != 1:
            ok = False
        print(f"    gap mod {P} = {ph}：{sorted(vals)}  {mark}")
    print()
    print(f"  ⇒ 「两臂准确率只由 gap mod P 决定」：{ok}")
    print()

    # gap 0 与 gap P 是否同值（周期验证的正面证据）
    same = all(rows[g][2:] == rows[g + P][2:] for g in range(len(rows) - P))
    print(f"  ⇒ 「gap 与 gap+P 给出同一对值」：{same}")
    print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
