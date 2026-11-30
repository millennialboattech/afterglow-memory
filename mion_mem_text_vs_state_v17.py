"""原型 v17：换初始值 —— 「末尾决定」是零初始的产物吗？

§七 / §九 的「末尾决定」有一个可能的来源：
  w 从 0 起步 ⇒ 前 P 条几乎是被"烧进去"的，之后进入稳态。
⇒ 若换随机初始，稳态更早到达 ⇒ 末尾窗口可能变窄或变宽。

【跑之前的预测，先写下来】
  预测：「末尾决定」不会消失（吸收机制还在）。
        但窗口宽度可能变。

做法：
  init ∈ { zero, random×3 }     ×    rule ∈ { perceptron, logistic }
  每格 20 个 pattern；报：能改变预测的位置范围与个数、Δw 前后比值、||w||。

只为报数。解释归提想法的人。
"""
import math
import random

N_PROBE = 40
PATTERNS = 20
LR = 0.5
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


def window(h, k):
    return h[-k:]


def sigmoid(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def init_w(p, init, seed):
    if init == "zero":
        return [0.0] * p
    rng = random.Random(seed * 977 + 13)
    return [rng.uniform(-1.0, 1.0) for _ in range(p)]


def train(history, p, rule, w_init, lr=LR):
    w = list(w_init)
    for t in range(p, len(history)):
        x = window(history[:t], p)
        dot = sum(wi * xi for wi, xi in zip(w, x))
        if rule == "perceptron":
            err = history[t] - (1 if dot > 0 else 0)
            if err:
                for i in range(p):
                    w[i] += lr * err * x[i]
        elif rule == "logistic":
            g = history[t] - sigmoid(dot)
            for i in range(p):
                w[i] += lr * g * x[i]
        else:
            raise ValueError(rule)
    return w


def predict(w, h, k):
    x = window(h, k)
    return 1 if sum(wi * xi for wi, xi in zip(w, x)) > 0 else 0


def probe_pred(w, h, k, pt):
    hh = list(h)
    out = []
    for s in range(len(pt)):
        out.append(predict(w, hh, k))
        hh.append(pt[s])
    return out


def norm(w):
    return math.sqrt(sum(x * x for x in w))


def analyze(rule, init, init_seed, p, per_phase, pat_seed):
    pattern = make_pattern(p, pat_seed)
    n_train = per_phase * p
    obs, truth = world(n_train + N_PROBE + 2, pattern, seed=pat_seed * 31 + 7)
    hist = obs[:n_train]
    pt = truth[n_train:n_train + N_PROBE]
    w0init = init_w(p, init, init_seed)
    w0 = train(hist, p, rule, w0init)
    base = probe_pred(w0, hist, p, pt)
    hit = []
    dmax = []
    for i in range(len(hist)):
        h = hist[:i] + [1 - hist[i]] + hist[i + 1:]
        w = train(h, p, rule, w0init)
        dmax.append(max(abs(a - b) for a, b in zip(w, w0)))
        if probe_pred(w, h, p, pt) != base:
            hit.append(i)
    return hit, dmax, norm(w0), n_train


def main():
    p, per_phase = P_FIX, PER_PHASE
    n = p * per_phase
    print("原型 v17：换初始值 —— 「末尾决定」是零初始的产物吗？")
    print(f"P={p}，每相位 {per_phase}（共 {n} 条）；probe {N_PROBE}；无噪声；lr={LR}；gap=0")
    print()
    print("【跑之前的预测】随机初始不会让「末尾决定」消失；窗口宽度可能变。")
    print()

    for rule in ("perceptron", "logistic"):
        print(f"== {rule} ==")
        print(f"   {'init':>10} {'能改变预测的位置':>22} {'位置数':>7} "
              f"{'Δw 前/后':>12} {'||w||':>8}")
        for init, iseed in (("zero", 0), ("random", 1), ("random", 2), ("random", 3)):
            all_hit, all_d, all_norm = [], [], []
            for s in range(PATTERNS):
                hit, dmax, nw, _ = analyze(rule, init, iseed, p, per_phase, s)
                all_hit.append(hit)
                all_d.append(dmax)
                all_norm.append(nw)
            pos = sorted({i for h in all_hit for i in h})
            d0 = sum(sum(v) / len(v) for v in all_d) / len(all_d)
            third = n // 3
            early = sum(sum(d[:third]) / third for d in all_d) / len(all_d)
            late = sum(sum(d[-third:]) / third for d in all_d) / len(all_d)
            label = f"{init}({iseed})" if init != "zero" else "zero"
            rng_s = f"{min(pos)}..{max(pos)}" if pos else "-"
            print(f"   {label:>10} {rng_s:>22} {len(pos):>7} "
                  f"{late / early if early else float('inf'):>12.2f} "
                  f"{sum(all_norm) / len(all_norm):>8.3f}")
        print()

    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
