"""原型 v14：那 6 条 / 16 条，是"重要"还是"早"？

v13 的 LOO：
  P=5  每相位 8  → 6/40      每相位 36 → 6/180      ← 分子不变
  P=11 每相位 8  → 16/88     每相位 36 → 16/396     ← 分子不变
  计数型对照：0/400

⇒ 分子不随训练长度变 ⇒ 那些条大概不是"重要"，是【在收敛前被看到的】。

v14 把位置打出来：
  ① 能影响 probe 预测的那几条，落在哪里
  ② 它们和 P、和窗口长度的关系

只为报数。解释归提想法的人。
"""
import random

N_PROBE = 40
PATTERNS = 20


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


def positions(p, per_phase, lr, pat_seed):
    pattern = make_pattern(p, pat_seed)
    n_train = per_phase * p
    obs, truth = world(n_train + N_PROBE + 2, pattern, seed=pat_seed * 31 + 7)
    hist = obs[:n_train]
    pt = truth[n_train:n_train + N_PROBE]
    base = probe_pred(train(hist, p, lr), hist, p, pt)
    hit = []
    for i in range(len(hist)):
        h = hist[:i] + [1 - hist[i]] + hist[i + 1:]
        if probe_pred(train(h, p, lr), h, p, pt) != base:
            hit.append(i)
    return hit, n_train


def main():
    print("原型 v14：那 6 条 / 16 条，是「重要」还是「早」？")
    print(f"probe {N_PROBE}；无噪声；lr = 0.5；每格 20 个 pattern；gap = 0")
    print()
    for p in (5, 11):
        for per_phase in (8, 36):
            print(f"== P = {p}  每相位 {per_phase}（共 {p * per_phase} 条）==")
            all_hits = []
            for s in range(PATTERNS):
                hit, n_train = positions(p, per_phase, 0.5, s)
                all_hits.append(hit)
            sizes = sorted({len(h) for h in all_hits})
            print(f"   20 个 pattern：受影响条数的取值集合 = {sizes}")
            # 前 5 个 pattern 的位置
            for s in range(min(5, PATTERNS)):
                h = all_hits[s]
                print(f"     pattern {s}: {h}"
                      f"   （min={min(h) if h else '-'} max={max(h) if h else '-'}）")
            # 是否都落在前 k 条
            first_n = [h for h in all_hits if h]
            if first_n:
                hi = max(max(h) for h in first_n)
                print(f"   所有 pattern 合起来，受影响的最大位置 = {hi}")
                hi2 = max(min(h) for h in first_n)
                print(f"   每个 pattern 里最早受影响的位置，最大是 {hi2}")
            print()

    # 关系表：受影响条数 vs P
    print("== 受影响条数 vs P（每相位 36，lr 0.5）==")
    print(f"   {'P':>3} {'受影响条数（中位）':>20} {'P+1':>6} {'最大位置':>10}")
    for p in (3, 5, 7, 11):
        sizes, maxpos = [], []
        for s in range(PATTERNS):
            hit, _ = positions(p, 36, 0.5, s)
            sizes.append(len(hit))
            if hit:
                maxpos.append(max(hit))
        sizes.sort()
        print(f"   {p:>3} {sizes[len(sizes)//2]:>20} {p+1:>6} "
              f"{max(maxpos) if maxpos else '-':>10}")
    print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
