"""原型 v6：验一个预测。

v5（修好切片 bug 之后）：
  组内完全一致 ⇒ 起点相位决定一切，不是运气。
  start mod 5 = 0/1/2/3/4 时：
     文本臂 40 / 39 / 39 / 39 / 38      ⇒ 几乎不敏感（跨 2 分）
     状态臂 40 /  8 / 24 / 24 /  8      ⇒ 极度敏感（跨 32 分）

  而 v3 的起点是 400，400 mod 5 = 0 —— 状态臂唯一满分的相位。

⇒ 预测：把训练长度改成 401，起点就是 phase 1，状态臂应当掉到 8 附近。
   若预测成立，"状态臂效果"不是它自己的性质，
   是【训练长度 mod 周期】决定的。

只为报数。解释归提想法的人。
"""
import random

P = 5
K_TEXT = 6
N_PROBE = 40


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
    print("原型 v6：验「训练长度 mod 周期」这个预测")
    print(f"周期 {P}；probe {N_PROBE} 步；seed=7；无噪声")
    print()
    print(f"  {'N_TRAIN':>8} {'N mod P':>8} {'文本臂':>8} {'状态臂':>8}")
    rows = []
    for n_train in range(400, 410):
        need = n_train + N_PROBE + 1
        obs, truth = world(need, seed=7)
        hist = obs[:n_train]
        pt = truth[n_train:n_train + N_PROBE]
        assert len(pt) == N_PROBE, f"probe 截短: n_train={n_train}"
        a = hits(readout(text_predict, hist, pt), pt)
        b = hits(readout(state_predict, hist, pt), pt)
        rows.append((n_train, n_train % P, a, b))
        print(f"  {n_train:>8} {n_train % P:>8} {a:>8} {b:>8}")
    print()

    # 按 N mod P 归并
    by_phase = {}
    for n_train, ph, a, b in rows:
        by_phase.setdefault(ph, set()).add((a, b))
    print("  按 N mod P 归并（每组应只有一个值对）：")
    ok = True
    for ph in sorted(by_phase):
        vals = by_phase[ph]
        mark = "✓" if len(vals) == 1 else "✗"
        if len(vals) != 1:
            ok = False
        print(f"    N mod {P} = {ph}：{sorted(vals)}  {mark}")
    print()
    print(f"  ⇒ 「两臂准确率只由 N mod P 决定」：{ok}")
    print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
