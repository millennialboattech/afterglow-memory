"""原型 v15：Δw 的大小，能不能分开「重要」与「近」。

v14 的 LOO 只记了「probe 预测变没变」（一个布尔）：
  能影响的那几条，全在最后 P+1 条里。

但那可能有两种样子：
  ① 早期经历的 Δw 严格为 0  ⇒ "重要"与"近"不可分，没有梯度
  ② 早期经历的 Δw 非零但小  ⇒ 有梯度，只是不足以翻转预测

v15 数 Δw（max|Δw| 与 L2），逐位置打出来。

只为报数。解释归提想法的人。
"""
import random
import math

N_PROBE = 40
PATTERNS = 20
LR = 0.5


def make_pattern(p, seed):
    rng = random.Random(seed)
    half = p // 2
    bits = [1] * half + [0] * (p - half)
    rng.shuffle(bits)
    return bits


def world(n, pattern, seed, noise=0.0):
    rng = random.Random(seed)
    p = len(pattern)
    obs, truth = [], []
    for t in range(n):
        v = pattern[t % p]
        truth.append(v)
        obs.append(1 - v if rng.random() < noise else v)
    return obs, truth


def window(history, k):
    return history[-k:]


def train(history, p, lr):
    w = [0.0] * p
    for t in range(p, len(history)):
        x = window(history[:t], p)
        dot = sum(wi * xi for wi, xi in zip(w, x))
        pred = 1 if dot > 0 else 0
        err = history[t] - pred
        if err:
            for i in range(p):
                w[i] += lr * err * x[i]
    return w


def predict(w, history, k):
    x = window(history, k)
    return 1 if sum(wi * xi for wi, xi in zip(w, x)) > 0 else 0


def probe_pred(w, history, k, pt):
    h = list(history)
    out = []
    for step in range(len(pt)):
        out.append(predict(w, h, k))
        h.append(pt[step])
    return out


def deltas(p, per_phase, pat_seed):
    pattern = make_pattern(p, pat_seed)
    n_train = per_phase * p
    obs, truth = world(n_train + N_PROBE + 2, pattern, seed=pat_seed * 31 + 7)
    hist = obs[:n_train]
    pt = truth[n_train:n_train + N_PROBE]
    w0 = train(hist, p, LR)
    base = probe_pred(w0, hist, p, pt)
    rows = []
    for i in range(len(hist)):
        h = hist[:i] + [1 - hist[i]] + hist[i + 1:]
        w = train(h, p, LR)
        mx = max(abs(a - b) for a, b in zip(w, w0))
        l2 = math.sqrt(sum((a - b) ** 2 for a, b in zip(w, w0)))
        changed = probe_pred(w, h, p, pt) != base
        rows.append((i, mx, l2, changed))
    return rows


def main():
    print("原型 v15：Δw 的大小，能不能分开「重要」与「近」")
    print(f"probe {N_PROBE}；无噪声；lr={LR}；每格 {PATTERNS} 个 pattern；gap=0")
    print()
    for p, per_phase in ((5, 36), (11, 36)):
        n = p * per_phase
        print(f"== P = {p}，每相位 {per_phase}（共 {n} 条）==")
        # 汇总 20 个 pattern：每个位置的 Δw 中位
        per_pos = [[] for _ in range(n)]
        changed_pos = [0] * n
        for s in range(PATTERNS):
            for i, mx, l2, ch in deltas(p, per_phase, s):
                per_pos[i].append(mx)
                if ch:
                    changed_pos[i] += 1
        med = [sorted(v)[len(v) // 2] for v in per_pos]
        mx_all = [max(v) for v in per_pos]

        print(f"   位置 -> max|Δw| 中位（每 20 格取一格）")
        for start in range(0, n, max(1, n // 10)):
            seg = med[start:start + max(1, n // 10)]
            segmax = mx_all[start:start + max(1, n // 10)]
            ch = sum(changed_pos[start:start + max(1, n // 10)])
            print(f"     位置 {start:>4}..{start + len(seg) - 1:>4}："
                  f"中位 {sum(seg) / len(seg):.4f}  段内最大 {max(segmax):.4f}  "
                  f"改变预测的条数 {ch}")

        zero_pos = sum(1 for v in mx_all if v == 0.0)
        tiny_pos = sum(1 for v in mx_all if 0 < v < 1e-12)
        print(f"   全范围：max|Δw| 严格为 0 的位置数 {zero_pos} / {n}"
              f"   非零但 < 1e-12 的 {tiny_pos}")
        nonzero_early = [i for i in range(n) if mx_all[i] > 0 and changed_pos[i] == 0]
        print(f"   非零但【没能改变预测】的位置数：{len(nonzero_early)}")
        if nonzero_early:
            print(f"      最小位置 {min(nonzero_early)}，最大 {max(nonzero_early)}")
        print()

    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
