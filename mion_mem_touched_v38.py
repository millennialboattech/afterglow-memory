"""原型 v38：不用 freeze，用不平衡 pattern 把「被改次数」变成变量。

§三十五 发现：解耦只在 P=7 + freeze6 一格出现，而 freeze 会把学习弄坏。
⇒ 而读那个 nan 读出：touched（每个 w 分量被改的次数）在平衡 pattern 上是常数，
   因为每个相位上 1 的个数相同。

⇒ 所以换【不平衡 pattern】就能让 touched 变成变量，不需要 freeze。

设计：
  P = 5 / 7
  pattern：k_ones 个 1（k_ones 从 1 到 P-1），随机排布
  rule：standard（每次都更新 err 非零的 t；不改任何规则）
  对每条经历 i：size(i) = 翻转它后读数改变条数
                gap(i)  = 离末尾多远
                touch(i) = 它那个相位对应的 w 分量被改过多少次

⇒ 看 size 跟 gap 还是跟 touch。

只为报数。解释归提想法的人。
"""
import random

P_LIST = (5, 7)
N_TRAIN = 200
N_PROBE = 40
LR = 0.5
PER_CONFIG = 6


def pattern_k(p, k_ones, seed):
    rng = random.Random(seed)
    bits = [1] * k_ones + [0] * (p - k_ones)
    rng.shuffle(bits)
    return bits


def world(n, pattern, seed):
    rng = random.Random(seed)
    p = len(pattern)
    return [pattern[t % p] for t in range(n)]


def train_param(h, k, lr=LR):
    w = [0.0] * k
    touched = [0] * k
    for t in range(k, len(h)):
        x = h[t - k:t]
        d = sum(w[i] * x[i] for i in range(k))
        err = h[t] - (1 if d > 0 else 0)
        if err:
            for i in range(k):
                if x[i] == 0:
                    continue
                w[i] += lr * err * x[i]
                touched[i] += 1
    return w, touched


def pred(w, h, k):
    x = h[-k:]
    return 1 if sum(w[i] * x[i] for i in range(k)) > 0 else 0


def probe(w, history, pt, k):
    h = list(history)
    out = []
    for s in range(len(pt)):
        out.append(pred(w, h, k))
        h.append(pt[s])
    return out


def hits(a, b):
    return sum(1 for x, y in zip(a, b) if x == y)


def spearman(xs, ys):
    n = len(xs)
    if n < 3:
        return float("nan")

    def rank(v):
        order = sorted(range(n), key=lambda i: v[i])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and v[order[j + 1]] == v[order[i]]:
                j += 1
            avg = (i + j) / 2.0 + 1
            for t in range(i, j + 1):
                r[order[t]] = avg
            i = j + 1
        return r

    rx, ry = rank(xs), rank(ys)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    dx = sum((a - mx) ** 2 for a in rx) ** 0.5
    dy = sum((b - my) ** 2 for b in ry) ** 0.5
    return num / (dx * dy) if dx and dy else float("nan")


def main():
    print("原型 v38：不平衡 pattern 让「被改次数」变成变量（不用 freeze）")
    print(f"N_TRAIN={N_TRAIN}  N_PROBE={N_PROBE}  LR={LR}  每个 k_ones 用 {PER_CONFIG} 个 pattern")
    print()

    for p in P_LIST:
        k = p - 1
        n = N_TRAIN + N_PROBE + 2
        print(f"== P={p}  k={k} ==")
        print(f"   {'ones':>5}{'准确率':>10}{'touched 取值':>22}"
              f"{'sp(size,gap)':>15}{'sp(size,touch)':>17}{'sp(gap,touch)':>16}")
        for k_ones in range(1, p):
            accs, sizes, gaps, touches = [], [], [], []
            tvals = set()
            for s in range(PER_CONFIG):
                pat = pattern_k(p, k_ones, seed=s * 41 + 13)
                obs = world(n, pat, seed=s * 31 + 7)
                truth = obs[:]
                hist, pt = obs[:N_TRAIN], truth[N_TRAIN:N_TRAIN + N_PROBE]
                w0, tc0 = train_param(hist, k)
                base = probe(w0, hist, pt, k)
                accs.append(hits(base, pt))
                tvals.update(tc0)
                for i in range(max(0, N_TRAIN - 40), N_TRAIN):
                    hh = hist[:i] + [1 - hist[i]] + hist[i + 1:]
                    w2, _ = train_param(hh, k)
                    sizes.append(len(pt) - hits(probe(w2, hh, pt, k), base))
                    gaps.append((N_TRAIN - 1) - i)
                    touches.append(tc0[i % k])
            tv = sorted(tvals)
            tv_s = f"{tv[0]}..{tv[-1]}({len(tv)}种)" if tv else "-"
            print(f"   {k_ones:>5}{f'{min(accs)}..{max(accs)}/40':>10}{tv_s:>22}"
                  f"{spearman(sizes, gaps):>15.3f}"
                  f"{spearman(sizes, touches):>17.3f}"
                  f"{spearman(gaps, touches):>16.3f}")
        print()

    print("== 我没答什么 ==")
    print("  · k_ones 从 1 到 P-1 全扫；只 6 个 pattern。")
    print("  · 只取最后 40 条经历做相关。")
    print("  · 无噪声。规则一律 standard（不改更新规则）。")


if __name__ == "__main__":
    main()
