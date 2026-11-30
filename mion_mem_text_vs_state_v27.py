"""原型 v27：收口前最后一刀 —— 「末尾决定」在噪声下还在不在？

前面十八节的筛子（k、批量粒度、规则 × 初始值）全在无噪声世界里做的。
⇒ 若噪声一加它就散，那"末尾"这件事只关于"干净的历史"。

【跑之前的预测，先写下来】
  ① 噪声下「末尾决定」还在（吸收机制与噪声无关）。
  ② 但窗口可能变宽（噪声让 w 更不稳定，早期扰动更容易残留）。

只为报数。解释归提想法的人。
"""
import random

N_PROBE = 40
PATTERNS = 20
LR = 0.5
P_FIX = 5
PER_PHASE = 36
NOISES = (0.0, 0.02, 0.05, 0.10, 0.20)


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


def train(history, k, lr=LR):
    w = [0.0] * k
    for t in range(k, len(history)):
        x = history[t - k:t]
        d = sum(w[i] * x[i] for i in range(k))
        err = history[t] - (1 if d > 0 else 0)
        if err:
            for i in range(k):
                w[i] += lr * err * x[i]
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


def hits(pred, truth):
    return sum(1 for a, b in zip(pred, truth) if a == b)


def analyze(k, p, per_phase, noise, pat_seed):
    pattern = make_pattern(p, pat_seed)
    n_train = per_phase * p
    obs, truth = world(n_train + N_PROBE + 2, pattern, seed=pat_seed * 31 + 7, noise=noise)
    hist = obs[:n_train]
    pt = truth[n_train:n_train + N_PROBE]
    w0 = train(hist, k)
    base = probe_pred(w0, hist, k, pt)
    acc = hits(base, pt)
    hit = []
    for i in range(len(hist)):
        h = hist[:i] + [1 - hist[i]] + hist[i + 1:]
        if probe_pred(train(h, k), h, k, pt) != base:
            hit.append(i)
    return hit, acc, n_train


def main():
    p, per_phase = P_FIX, PER_PHASE
    n = p * per_phase
    print("原型 v27：「末尾决定」在噪声下还在不在？")
    print(f"P={p}，共 {n} 条；probe {N_PROBE}；lr={LR}；每格 {PATTERNS} 个 pattern")
    print()
    print("【跑之前的预测】① 还在；② 窗口可能变宽。")
    print()
    for k in (p, p - 1):
        print(f"== k = {k} ==")
        print(f"   {'noise':>6} {'准确率':>12} {'能改变的位置':>16} {'位置数':>7} "
              f"{'逐 pattern 中位':>14}")
        for noise in NOISES:
            pos = set()
            accs = []
            counts = []
            for s in range(PATTERNS):
                hit, acc, _ = analyze(k, p, per_phase, noise, s)
                pos.update(hit)
                accs.append(acc)
                counts.append(len(hit))
            pos = sorted(pos)
            counts.sort()
            rng_s = f"{min(pos)}..{max(pos)}" if pos else "-"
            print(f"   {noise:>6.2f} {f'{min(accs)}..{max(accs)}/40':>12} "
                  f"{rng_s:>16} {len(pos):>7} {counts[len(counts)//2]:>14}")
        print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
