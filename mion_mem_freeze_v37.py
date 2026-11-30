"""原型 v37：先验一个推理，再换一种更新规则。

§三十四 我写「要换一个世界」把「距离」与「机会」分开。
⇒ 而这一节先验：那条路可能根本不通。

推理：
  chance(i) = #{ t : i < t < N，t ≡ i (mod k) } = ⌊gap(i) / k⌋
  ⇒ 那是纯算术，不含 pattern、不含世界的周期结构。
  ⇒ 所以换任何一个【世界】都改不了它。
  ⇒ 能改它的只有【哪些 t 会更新】—— 即更新规则。
  本节把这个推理写成 assert，跑得通就说明它成立。

然后换一种更新规则：
  standard   每个 err 非零的 t 都更新（= 今天一直在用的）
  freeze1    每个 w 分量被改过 1 次后就冻结
  freeze3    每个 w 分量被改过 3 次后就冻结
  freeze6    每个 w 分量被改过 6 次后就冻结

⇒ 看「作用大小(size)」还跟不跟 gap，以及它跟不跟「剩余可改次数」。
⇒ 若 freeze 让 size 跟「剩余」而不是 gap，那「机会」才第一次被真正分开。

只为报数。解释归提想法的人。
"""
import random

P_LIST = (5, 7)
N_TRAIN = 200
N_PROBE = 40
LR = 0.5
PATTERNS = 8


def balanced_pattern(p, seed):
    rng = random.Random(seed)
    half = p // 2
    bits = [1] * half + [0] * (p - half)
    rng.shuffle(bits)
    return bits


def world(n, pattern, seed):
    rng = random.Random(seed)
    p = len(pattern)
    obs, truth = [], []
    for t in range(n):
        v = pattern[t % p]
        truth.append(v)
        obs.append(v)
    return obs, truth


def train_param(h, k, freeze=None):
    """freeze: 每个分量最多被改几次（None = 不限）。返回 w 与每个分量的改动次数。"""
    w = [0.0] * k
    touched = [0] * k
    for t in range(k, len(h)):
        x = h[t - k:t]
        d = sum(w[i] * x[i] for i in range(k))
        err = h[t] - (1 if d > 0 else 0)
        if err:
            for i in range(k):
                if freeze is not None and touched[i] >= freeze:
                    continue
                w[i] += LR * err * x[i]
                touched[i] += 1
    return w, touched


def pred(w, h, k):
    x = h[-k:]
    d = sum(w[i] * x[i] for i in range(k))
    return 1 if d > 0 else 0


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


def check_algebra():
    """验推理：chance 只由 gap 与 k 决定，与世界无关。"""
    print("== 先验推理：chance 是不是只由 gap 与 k 决定 ==")
    ok = True
    for k in (4, 6):
        for N in (200, 201, 202, 203):
            for i in range(N - 40, N):
                brute = sum(1 for t in range(i + 1, N) if (t - i) % k == 0)
                formula = (N - 1 - i) // k
                if brute != formula:
                    ok = False
                    print(f"   不符 k={k} N={N} i={i}: brute={brute} formula={formula}")
    print(f"   assert 全过: {ok}")
    print("   ⇒ chance(i) = ⌊gap(i)/k⌋，不含 pattern、不含世界。")
    print()


def part_rules():
    print("== 换更新规则：加「冻结」==")
    for p in P_LIST:
        k = p - 1
        n = N_TRAIN + N_PROBE + 2
        print(f"== P={p}  k={k} ==")
        print(f"   {'rule':<10}{'准确率':>10}{'被改次数(中位)':>16}"
              f"{'sp(size,gap)':>15}{'sp(size,touched)':>18}")
        for rule, freeze in (("standard", None), ("freeze1", 1),
                             ("freeze3", 3), ("freeze6", 6)):
            accs, sizes, gaps, toucheds = [], [], [], []
            for s in range(PATTERNS):
                pat = balanced_pattern(p, s)
                obs, truth = world(n, pat, seed=s * 31 + 7)
                hist, pt = obs[:N_TRAIN], truth[N_TRAIN:N_TRAIN + N_PROBE]
                w0, tc0 = train_param(hist, k, freeze)
                base = probe(w0, hist, pt, k)
                accs.append(hits(base, pt))
                for i in range(max(0, N_TRAIN - 40), N_TRAIN):
                    hh = hist[:i] + [1 - hist[i]] + hist[i + 1:]
                    w2, tc2 = train_param(hh, k, freeze)
                    sizes.append(len(pt) - hits(probe(w2, hh, pt, k), base))
                    gaps.append((N_TRAIN - 1) - i)
                    # 「这条经历对应的那个 w 分量被改过多少次」
                    toucheds.append(tc0[i % k])
            tc_sorted = sorted(toucheds)
            print(f"   {rule:<10}{f'{min(accs)}..{max(accs)}/40':>10}"
                  f"{tc_sorted[len(tc_sorted)//2]:>16}"
                  f"{spearman(sizes, gaps):>15.3f}"
                  f"{spearman(sizes, toucheds):>18.3f}")
        print()


def main():
    print("原型 v37：先验一个推理，再换一种更新规则")
    print(f"N_TRAIN={N_TRAIN}  N_PROBE={N_PROBE}  LR={LR}  pattern 数={PATTERNS}  无噪声")
    print()
    check_algebra()
    part_rules()
    print("== 我没答什么 ==")
    print("  · 冻结只试了 1 / 3 / 6 三档。")
    print("  · 只取最后 40 条经历做相关。")
    print("  · 只用 balanced pattern，无噪声，P=5/7。")


if __name__ == "__main__":
    main()
