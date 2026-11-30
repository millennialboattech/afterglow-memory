"""原型 v24：用 k = P−1 重跑 §七 与 §八 —— 把前面的结论过筛子。

§十五 发现：k = P 时 w 只有两个非零分量（退化）。
§十六 发现：k = P − 1 时 w 有 4/4 全非零，而且正确率仍满分。

⇒ 于是在【不退化的】k = 4 上重跑 §七 与 §八 那两个测量：
  ① 逐条 leave-one-out：有多少条能改变 probe 预测，落在哪
  ② Δw 的大小分布：前 1/3 与后 1/3 的比值

对照：k = 5（§七 / §八 的原设定）。

【跑之前的预测，先写下来】
  ① 「末尾决定」还在 —— 吸收机制与 k 无关。
  ② Δw 的平权可能变 —— w 现在 4 个分量全非零，更新路径更复杂。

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


def analyze(k, p, per_phase, pat_seed):
    pattern = make_pattern(p, pat_seed)
    n_train = per_phase * p
    obs, truth = world(n_train + N_PROBE + 2, pattern, seed=pat_seed * 31 + 7)
    hist = obs[:n_train]
    pt = truth[n_train:n_train + N_PROBE]
    w0 = train(hist, k)
    base = probe_pred(w0, hist, k, pt)
    acc = hits(base, pt)
    hit = []
    dmax = []
    for i in range(len(hist)):
        h = hist[:i] + [1 - hist[i]] + hist[i + 1:]
        w = train(h, k)
        dmax.append(max(abs(a - b) for a, b in zip(w, w0)))
        if probe_pred(w, h, k, pt) != base:
            hit.append(i)
    return hit, dmax, acc, w0, n_train


def main():
    p, per_phase = P_FIX, PER_PHASE
    n = p * per_phase
    print("原型 v24：用 k = P−1 重跑 §七 / §八（过筛子）")
    print(f"P={p}，共 {n} 条；probe {N_PROBE}；无噪声；lr={LR}；每格 {PATTERNS} 个 pattern")
    print()
    print("【跑之前的预测】① 末尾决定还在；② Δw 平权可能变。")
    print()
    print(f"   {'k':>3} {'非零分量(w)':>12} {'准确率':>10} {'能改变的位置':>18} "
          f"{'位置数':>7} {'Δw 前/后':>10}")
    for k in (p, p - 1):
        all_pos = set()
        accs = []
        ratios = []
        nz = []
        for s in range(PATTERNS):
            hit, dmax, acc, w0, n_train = analyze(k, p, per_phase, s)
            all_pos.update(hit)
            accs.append(acc)
            nz.append(sum(1 for v in w0 if v != 0))
            third = n // 3
            early = sum(dmax[:third]) / third
            late = sum(dmax[-third:]) / third
            ratios.append(late / early if early else float("inf"))
        pos = sorted(all_pos)
        rng_s = f"{min(pos)}..{max(pos)}" if pos else "-"
        print(f"   {k:>3} {f'{sum(nz)/len(nz):.1f}/{k}':>12} "
              f"{f'{min(accs)}..{max(accs)}/40':>10} {rng_s:>18} "
              f"{len(pos):>7} {sum(ratios)/len(ratios):>10.2f}")
    print()
    print("   —— 逐 pattern 明细（k = P−1）——")
    for s in range(min(8, PATTERNS)):
        hit, dmax, acc, w0, n_train = analyze(p - 1, p, per_phase, s)
        third = n // 3
        early = sum(dmax[:third]) / third
        late = sum(dmax[-third:]) / third
        print(f"   pattern {s}: 非零 {sum(1 for v in w0 if v != 0)}/{p-1}  "
              f"准确 {acc}/40  能改变 {len(hit)} 条 "
              f"{f'{min(hit)}..{max(hit)}' if hit else '-'}  "
              f"Δw 前/后 {late / early if early else float('inf'):.2f}")
    print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
