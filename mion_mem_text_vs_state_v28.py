"""原型 v28：RUN_QUEUE 23 / 24 / 25 一次做完。

23  k = P−1 = 4 时「4/4 全非零」是不是普适？（扫 20 个 pattern）
24  噪声 20% 与 k = P−1 能不能叠加？（k=4，噪声 0 / 5 / 10 / 20%）
25  两臂混合（既有计数条目、又有参数向量）—— 归因级别落在哪？

只为报数。解释归提想法的人。
"""
import random

N_PROBE = 40
PATTERNS = 20
LR = 0.5
P = 5
PER_PHASE = 36
NOISES = (0.0, 0.05, 0.10, 0.20)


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


# ---------- 计数臂（离散条目）----------
def train_count(history, p):
    c = [0] * p
    for t, v in enumerate(history):
        c[t % p] += 1 if v == 1 else -1
    return c


def pred_count(c, p, n):
    return 1 if c[n % p] > 0 else 0


# ---------- 参数臂（连续）----------
def train_param(history, k, lr=LR):
    w = [0.0] * k
    for t in range(k, len(history)):
        x = history[t - k:t]
        d = sum(w[i] * x[i] for i in range(k))
        err = history[t] - (1 if d > 0 else 0)
        if err:
            for i in range(k):
                w[i] += lr * err * x[i]
    return w


def pred_param(w, history, k):
    x = history[-k:]
    return 1 if sum(w[i] * x[i] for i in range(k)) > 0 else 0


# ---------- 混合臂 ----------
def pred_mixed(c, w, history, p, k):
    a = pred_count(c, p, len(history))
    b = pred_param(w, history, k)
    return a if a == b else 0   # 不一致时答 0（等于"两边有一边说 0"）


def probe_seq(predictor, history, pt, p, k):
    """把 pt 逐步追加，每步问一次。predictor(hist) 返回 0/1。"""
    h = list(history)
    out = []
    for s in range(len(pt)):
        out.append(predictor(h))
        h.append(pt[s])
    return out


def hits(a, b):
    return sum(1 for x, y in zip(a, b) if x == y)


def build(history, p, k):
    c = train_count(history, p)
    w = train_param(history, k)
    return c, w


def main():
    n_train = P * PER_PHASE
    print("原型 v28：RUN_QUEUE 23 / 24 / 25")
    print(f"P={P}，训练 {n_train}；probe {N_PROBE}；每格 {PATTERNS} 个 pattern；lr={LR}")
    print()

    # ---------- 23 ----------
    print("== 23 · k=P−1 时「4/4 全非零」普适吗？==")
    counts = []
    k = P - 1
    for s in range(PATTERNS):
        pat = make_pattern(P, s)
        obs, _ = world(n_train, pat, seed=s * 31 + 7)
        w = train_param(obs[:n_train], k)
        counts.append(sum(1 for v in w if v != 0.0))
    from collections import Counter
    c23 = Counter(counts)
    print(f"   20 个 pattern 的非零分量数：{dict(sorted(c23.items()))}")
    print(f"   全是 4/4 ？ {set(counts) == {k}}")
    print()

    # ---------- 24 ----------
    print("== 24 · 噪声 20% 与 k=P−1 能叠加吗？==")
    print(f"   {'noise':>6} {'k=5 非零':>12} {'k=4 非零':>12} "
          f"{'k=5 准确':>12} {'k=4 准确':>12}")
    for noise in NOISES:
        r5, r4, a5, a4 = [], [], [], []
        for s in range(PATTERNS):
            pat = make_pattern(P, s)
            obs, truth = world(n_train + N_PROBE + 2, pat, seed=s * 31 + 7, noise=noise)
            hist, pt = obs[:n_train], truth[n_train:n_train + N_PROBE]
            w5 = train_param(hist, 5)
            w4 = train_param(hist, 4)
            r5.append(sum(1 for v in w5 if v != 0.0))
            r4.append(sum(1 for v in w4 if v != 0.0))
            a5.append(hits(probe_seq(lambda h: pred_param(w5, h, 5), hist, pt, P, 5), pt))
            a4.append(hits(probe_seq(lambda h: pred_param(w4, h, 4), hist, pt, P, 4), pt))
        print(f"   {noise:>6.2f} {sum(r5)/len(r5):>12.1f}/5 {sum(r4)/len(r4):>12.1f}/4 "
              f"{f'{min(a5)}..{max(a5)}':>12} {f'{min(a4)}..{max(a4)}':>12}")
    print()

    # ---------- 25 ----------
    print("== 25 · 两臂混合：归因级别落在哪？==")
    print(f"   {'臂':>10} {'准确率':>12} {'逐条能改变':>12} {'位置范围':>16}")
    for name in ("count", "param", "mixed"):
        pos = set()
        accs = []
        for s in range(PATTERNS):
            pat = make_pattern(P, s)
            obs, truth = world(n_train + N_PROBE + 2, pat, seed=s * 31 + 7)
            hist, pt = obs[:n_train], truth[n_train:n_train + N_PROBE]
            c, w = build(hist, P, P - 1)
            kk = P - 1
            if name == "count":
                fn = lambda h: pred_count(c, P, len(h))
            elif name == "param":
                fn = lambda h: pred_param(w, h, kk)
            else:
                fn = lambda h: pred_mixed(c, w, h, P, kk)
            base = probe_seq(fn, hist, pt, P, kk)
            accs.append(hits(base, pt))
            for i in range(len(hist)):
                hh = hist[:i] + [1 - hist[i]] + hist[i + 1:]
                c2, w2 = build(hh, P, kk)
                if name == "count":
                    fn2 = lambda h, c2=c2: pred_count(c2, P, len(h))
                elif name == "param":
                    fn2 = lambda h, w2=w2: pred_param(w2, h, kk)
                else:
                    fn2 = lambda h, c2=c2, w2=w2: pred_mixed(c2, w2, h, P, kk)
                if probe_seq(fn2, hh, pt, P, kk) != base:
                    pos.add(i)
        pos = sorted(pos)
        rng_s = f"{min(pos)}..{max(pos)}" if pos else "-"
        print(f"   {name:>10} {f'{min(accs)}..{max(accs)}/40':>12} "
              f"{len(pos):>12} {rng_s:>16}")
    print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
