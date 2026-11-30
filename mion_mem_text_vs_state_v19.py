"""原型 v19：质变发生在哪一档？

§十一：B=1..64 窗口在 5~12 晃；B=180 变成全部 179。中间没测。

【跑之前的预测，先写下来】
  预测：质变对应【更新次数从 2 变 3】。
    只有一次更新 ⇒ 没有"后面" ⇒ 全部影响。
    两次更新     ⇒ 第一次扰动被第二次吸收一部分。
    三次之后     ⇒ 吸收稳定。
  n = 175 条事件（180 − P）⇒ B=88 是 2 次更新，B=59 是 3 次。
  ⇒ 若窗口在 B ≈ 59~88 之间从"全部"掉到 5~12，预测成立。

只为报数。解释归提想法的人。
"""
import random

N_PROBE = 40
LR = 0.5
P_FIX = 5
PER_PHASE = 36
PATTERNS = 3          # 全扫 179 档，压到 3 个 pattern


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


def train_batch(history, p, B, lr=LR):
    w = [0.0] * p
    buf = [0.0] * p
    cnt = 0
    n_upd = 0
    for t in range(p, len(history)):
        x = window(history[:t], p)
        dot = sum(w[i] * x[i] for i in range(p))
        err = history[t] - (1 if dot > 0 else 0)
        if err:
            for i in range(p):
                buf[i] += err * x[i]
        cnt += 1
        if cnt >= B:
            for i in range(p):
                w[i] += lr * buf[i]
            buf = [0.0] * p
            cnt = 0
            n_upd += 1
    if cnt:
        for i in range(p):
            w[i] += lr * buf[i]
        n_upd += 1
    return w, n_upd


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


def cell(B, p, per_phase, pat_seed):
    pattern = make_pattern(p, pat_seed)
    n_train = per_phase * p
    obs, truth = world(n_train + N_PROBE + 2, pattern, seed=pat_seed * 31 + 7)
    hist = obs[:n_train]
    pt = truth[n_train:n_train + N_PROBE]
    w0, nu = train_batch(hist, p, B)
    base = probe_pred(w0, hist, p, pt)
    n_hit = 0
    for i in range(len(hist)):
        h = hist[:i] + [1 - hist[i]] + hist[i + 1:]
        w, _ = train_batch(h, p, B)
        if probe_pred(w, h, p, pt) != base:
            n_hit += 1
    return n_hit, nu, n_train


def main():
    p, per_phase = P_FIX, PER_PHASE
    n = p * per_phase
    print("原型 v19：质变发生在哪一档？（全扫 B = 2..180）")
    print(f"P={p}，共 {n} 条；probe {N_PROBE}；无噪声；lr={LR}；每档 {PATTERNS} 个 pattern")
    print()
    print("【跑之前的预测】质变对应「更新次数从 2 变 3」⇒ B ≈ 59~88 之间")
    print()
    print(f"   {'B':>4} {'更新次数':>8} {'窗口宽度(中位)':>14} {'窗口宽度范围':>16}")
    rows = []
    for B in range(2, n + 1):
        hits, nus = [], []
        for s in range(PATTERNS):
            h, nu, _ = cell(B, p, per_phase, s)
            hits.append(h)
            nus.append(nu)
        hits.sort()
        med = hits[len(hits) // 2]
        rows.append((B, int(sum(nus) / len(nus)), med, min(hits), max(hits)))
        if B <= 12 or B % 10 == 0 or B >= n - 3:
            print(f"   {B:>4} {rows[-1][1]:>8} {med:>14} "
                  f"{f'{min(hits)}..{max(hits)}':>16}")

    print()
    print("  —— 只列变化点（窗口中位数比上一档变了 ≥2）——")
    prev = None
    for B, nu, med, lo, hi in rows:
        if prev is not None and abs(med - prev) >= 2:
            print(f"   B={B:>4}  更新次数={nu:>3}  窗口 {prev} → {med}   "
                  f"（范围 {lo}..{hi}）")
        prev = med

    print()
    print("  —— 按更新次数归并 ——")
    by_nu = {}
    for B, nu, med, lo, hi in rows:
        by_nu.setdefault(nu, []).append((B, med, lo, hi))
    for nu in sorted(by_nu, reverse=True):
        g = by_nu[nu]
        meds = sorted(m for _, m, _, _ in g)
        print(f"   更新次数 {nu:>3}：B 范围 {g[0][0]}..{g[-1][0]}（{len(g)} 档）；"
              f"窗口中位 {meds[len(meds) // 2]}；范围 {min(l for _,_,l,_ in g)}..{max(h for _,_,_,h in g)}")
    print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
