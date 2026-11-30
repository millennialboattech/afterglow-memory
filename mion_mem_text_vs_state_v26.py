"""原型 v26：筛子第三格 —— §九（换规则）与 §十（换初始值）在 k = P−1 上还在不在？

§九（k=5）：三种规则的 Δw 分布不同（前/后比 1.02 / 3.42 / 2.95），
            但「能改变预测」的位置都在末尾。
§十（k=5）：四种初始值，窗口几乎不变。

§十七 已证 k=4 下「末尾决定」站住（用 perceptron + 零初始）。
⇒ 但那只筛了一个侧面。这一节筛另外两样：更新规则、初始值。

【跑之前的预测，先写下来】
  ①「末尾决定」在三种规则、四种初始值下都还在。
  ② Δw 的分布形状可能变（w 不退化之后，梯度更复杂）。

只为报数。解释归提想法的人。
"""
import math
import random

N_PROBE = 40
PATTERNS = 10
LR = 0.5
WD = 0.01
P_FIX = 5
PER_PHASE = 36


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


def sigmoid(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def init_w(k, init, seed):
    if init == "zero":
        return [0.0] * k
    rng = random.Random(seed * 977 + 13)
    return [rng.uniform(-1.0, 1.0) for _ in range(k)]


def train(history, k, rule, w_init, lr=LR):
    w = list(w_init)
    for t in range(k, len(history)):
        x = history[t - k:t]
        d = sum(w[i] * x[i] for i in range(k))
        if rule == "perceptron":
            err = history[t] - (1 if d > 0 else 0)
            if err:
                for i in range(k):
                    w[i] += lr * err * x[i]
        elif rule == "decay":
            err = history[t] - (1 if d > 0 else 0)
            if err:
                for i in range(k):
                    w[i] += lr * err * x[i]
            for i in range(k):
                w[i] *= (1.0 - WD)
        elif rule == "logistic":
            g = history[t] - sigmoid(d)
            for i in range(k):
                w[i] += lr * g * x[i]
        else:
            raise ValueError(rule)
    return w


def predict(w, h, k):
    x = h[-k:]
    return 1 if sum(w[i] * x[i] for i in range(k)) > 0 else 0


def probe_pred(w, h, k, pt):
    hh = list(h)
    out = []
    for s in range(len(pt)):
        out.append(predict(w, hh, k))
        hh.append(pt[s])
    return out


def analyze(k, rule, init, init_seed, p, per_phase, pat_seed):
    pattern = make_pattern(p, pat_seed)
    n_train = per_phase * p
    obs, truth = world(n_train + N_PROBE + 2, pattern, seed=pat_seed * 31 + 7)
    hist = obs[:n_train]
    pt = truth[n_train:n_train + N_PROBE]
    w0init = init_w(k, init, init_seed)
    w0 = train(hist, k, rule, w0init)
    base = probe_pred(w0, hist, k, pt)
    hit = []
    dmax = []
    for i in range(len(hist)):
        h = hist[:i] + [1 - hist[i]] + hist[i + 1:]
        w = train(h, k, rule, w0init)
        dmax.append(max(abs(a - b) for a, b in zip(w, w0)))
        if probe_pred(w, h, k, pt) != base:
            hit.append(i)
    return hit, dmax, n_train


def main():
    p, per_phase = P_FIX, PER_PHASE
    n = p * per_phase
    print("原型 v26：筛子第三格 —— §九（换规则）与 §十（换初始值）在 k=4 上还在不在？")
    print(f"P={p}，共 {n} 条；probe {N_PROBE}；无噪声；lr={LR}；每格 {PATTERNS} 个 pattern")
    print()
    print("【跑之前的预测】① 末尾决定在三种规则、四种初始值下都还在；② Δw 分布形状可能变。")
    print()

    for k in (p, p - 1):
        print(f"== k = {k} ==")
        print(f"   {'rule':>11} {'init':>9} {'能改变的位置':>16} {'位置数':>7} {'Δw 前/后':>10}")
        for rule in ("perceptron", "decay", "logistic"):
            for init, iseed in (("zero", 0), ("random", 1), ("random", 2), ("random", 3)):
                pos = set()
                ratios = []
                for s in range(PATTERNS):
                    hit, dmax, n_train = analyze(k, rule, init, iseed, p, per_phase, s)
                    pos.update(hit)
                    third = n // 3
                    early = sum(dmax[:third]) / third
                    late = sum(dmax[-third:]) / third
                    ratios.append(late / early if early else float("inf"))
                pos = sorted(pos)
                label = f"{init}({iseed})" if init != "zero" else "zero"
                rng_s = f"{min(pos)}..{max(pos)}" if pos else "-"
                print(f"   {rule:>11} {label:>9} {rng_s:>16} {len(pos):>7} "
                      f"{sum(ratios) / len(ratios):>10.2f}")
        print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
