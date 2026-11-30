"""原型 v22：那两个簇，是不是 |dot| 造成的？

v21 的结果：
  正常探针（渠道 ①②）窗口中位 5
  固定输入（只有渠道 ①）窗口中位 15.2，范围 0..59
  分布是两簇：0.0~1.8 一小簇，7.6~59.0 一大簇，中间空。

我的怀疑：固定输入的窗口宽度，主要由【|dot| 离 0 有多远】决定。
  dot ≈ 0 ⇒ 任何微小扰动都能翻符号 ⇒ 窗口巨大
  |dot| 远  ⇒ 翻不动 ⇒ 窗口小甚至 0

⇒ 若成立，v21 那个"中位 15.2 vs 5"是两个不同东西的比，不是公平对照。

v22 把每个固定输入的 |dot| 与窗口一起打出来，按 |dot| 排序。
并把正常探针 40 步的 |dot| 也报出来，看它落在哪一档。

只为报数。解释归提想法的人。
"""
import itertools
import random

LR = 0.5
P_FIX = 5
PER_PHASE = 36
PATTERNS = 5
N_PROBE = 40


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


def train(history, p, lr=LR):
    w = [0.0] * p
    for t in range(p, len(history)):
        x = history[t - p:t]
        d = sum(w[i] * x[i] for i in range(p))
        err = history[t] - (1 if d > 0 else 0)
        if err:
            for i in range(p):
                w[i] += lr * err * x[i]
    return w


def dot(w, x):
    return sum(a * b for a, b in zip(w, x))


def main():
    p, per_phase = P_FIX, PER_PHASE
    n = p * per_phase
    print("原型 v22：那两个簇，是不是 |dot| 造成的？")
    print(f"P={p}，共 {n} 条；perceptron 在线；无噪声；lr={LR}")
    print()

    rows = []
    probe_dots = []
    for s in range(PATTERNS):
        pattern = make_pattern(p, s)
        obs, truth = world(n + N_PROBE + 2, pattern, seed=s * 31 + 7)
        hist = obs[:n]
        pt = truth[n:n + N_PROBE]
        w0 = train(hist, p)

        # 正常探针 40 步的 |dot|
        h = list(hist)
        for k in range(N_PROBE):
            probe_dots.append(abs(dot(w0, h[-p:])))
            h.append(pt[k])

        # 全部固定输入
        for x in itertools.product((0, 1), repeat=p):
            x = list(x)
            d0 = dot(w0, x)
            base = d0 > 0
            cnt = 0
            for i in range(n):
                hh = hist[:i] + [1 - hist[i]] + hist[i + 1:]
                if (dot(train(hh, p), x) > 0) != base:
                    cnt += 1
            rows.append((abs(d0), cnt, s, tuple(x)))

    rows.sort()
    print(f"   {'|dot|':>8} {'窗口':>6} {'pattern':>8} {'输入':>14}")
    for d, c, s, x in rows:
        print(f"   {d:>8.3f} {c:>6} {s:>8} {str(x):>14}")

    print()
    print("   —— 按 |dot| 分档 ——")
    for lo, hi, name in ((0, 0.001, "|dot| = 0（正好在边界）"),
                         (0.001, 0.5, "0 < |dot| < 0.5"),
                         (0.5, 2.0, "0.5 <= |dot| < 2"),
                         (2.0, 1e9, "|dot| >= 2")):
        g = [c for d, c, _, _ in rows if lo <= d < hi]
        if g:
            print(f"   {name:<24} 共 {len(g):>3} 个；窗口 min={min(g)} "
                  f"中位={sorted(g)[len(g)//2]} max={max(g)}")
    print()

    probe_dots.sort()
    print(f"  正常探针 40 步的 |dot|：min={probe_dots[0]:.3f} "
          f"中位={probe_dots[len(probe_dots)//2]:.3f} max={probe_dots[-1]:.3f}")
    n_small = sum(1 for d in probe_dots if d < 2.0)
    print(f"  其中 |dot| < 2 的步数：{n_small} / {len(probe_dots)}")
    print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
