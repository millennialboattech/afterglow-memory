"""原型 v25：筛子的第二格 —— §十二 那三档在 k = P−1 上还在不在？

§十二（k = P = 5，w 退化）：
  更新次数 ≥ 3  ⇒ 窗口稳定 = P（5），29 档 B 全一致
  更新次数 = 2  ⇒ 混沌（2..175），87 档 B 里剧烈跳变
  更新次数 = 1  ⇒ 大但不满（107）

§十七 发现 k = P−1 = 4 时 w 不退化（4/4 全非零），且「末尾决定」站住了。
⇒ 那三档呢？k=4 时更新次数会不同（基准 6 次 vs 2 次）。

【跑之前的预测，先写下来】
  若三档的形状（稳定 / 混沌 / 大）还在 ⇒ 那个结构是真的。
  若消失 ⇒ 它是 w 退化 + 更新次数的巧合。

只为报数。解释归提想法的人。
"""
import random

N_PROBE = 40
LR = 0.5
P_FIX = 5
PER_PHASE = 36
PATTERNS = 3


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


def train_batch(history, k, B, lr=LR):
    w = [0.0] * k
    buf = [0.0] * k
    cnt = 0
    n_upd = 0
    for t in range(k, len(history)):
        x = history[t - k:t]
        d = sum(w[i] * x[i] for i in range(k))
        err = history[t] - (1 if d > 0 else 0)
        if err:
            for i in range(k):
                buf[i] += err * x[i]
        cnt += 1
        if cnt >= B:
            for i in range(k):
                w[i] += lr * buf[i]
            buf = [0.0] * k
            cnt = 0
            n_upd += 1
    if cnt:
        for i in range(k):
            w[i] += lr * buf[i]
        n_upd += 1
    return w, n_upd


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


def cell(k, B, p, per_phase, pat_seed):
    pattern = make_pattern(p, pat_seed)
    n_train = per_phase * p
    obs, truth = world(n_train + N_PROBE + 2, pattern, seed=pat_seed * 31 + 7)
    hist = obs[:n_train]
    pt = truth[n_train:n_train + N_PROBE]
    w0, nu = train_batch(hist, k, B)
    base = probe_pred(w0, hist, k, pt)
    cnt = 0
    for i in range(len(hist)):
        h = hist[:i] + [1 - hist[i]] + hist[i + 1:]
        w, _ = train_batch(h, k, B)
        if probe_pred(w, h, k, pt) != base:
            cnt += 1
    return cnt, nu


def sweep(k, p, per_phase):
    n = p * per_phase
    rows = []
    for B in range(2, n + 1):
        hits, nus = [], []
        for s in range(PATTERNS):
            c, nu = cell(k, B, p, per_phase, s)
            hits.append(c)
            nus.append(nu)
        hits.sort()
        rows.append((B, int(sum(nus) / len(nus)), hits[len(hits) // 2],
                     min(hits), max(hits)))
    return rows


def summarize(k, rows):
    print(f"== k = {k} ==")
    by_nu = {}
    for B, nu, med, lo, hi in rows:
        by_nu.setdefault(nu, []).append((B, med, lo, hi))
    print(f"   {'更新次数':>8} {'B 范围':>14} {'档数':>5} {'窗口中位':>9} {'窗口范围':>12}")
    for nu in sorted(by_nu, reverse=True):
        g = by_nu[nu]
        meds = sorted(m for _, m, _, _ in g)
        print(f"   {nu:>8} {f'{g[0][0]}..{g[-1][0]}':>14} {len(g):>5} "
              f"{meds[len(meds) // 2]:>9} "
              f"{f'{min(l for _,_,l,_ in g)}..{max(h for _,_,_,h in g)}':>12}")
    print()


def main():
    p, per_phase = P_FIX, PER_PHASE
    print("原型 v25：筛子的第二格 —— §十二 三档在 k = P−1 上还在不在？")
    print(f"P={p}，共 {p * per_phase} 条；probe {N_PROBE}；无噪声；lr={LR}；每档 {PATTERNS} 个 pattern")
    print()
    print("【跑之前的预测】三档形状还在 ⇒ 结构是真的；消失 ⇒ 是巧合。")
    print()
    for k in (p, p - 1):
        summarize(k, sweep(k, p, per_phase))
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
