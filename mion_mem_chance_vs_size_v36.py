"""原型 v36：记忆的【作用大小】与【作用机会】是不是同一件事。

今天一直在测「作用大小」：翻转一条经历，最终读数变多少（§一~§三十一）。
从没测「作用机会」：这条经历存进去之后，还有多少次会被再次经过。

而这两件事在标准世界里总是同向的（越近 ⇒ 之后被更新越多）。
⇒ 要分开它们，得让「近」与「机会」解耦。

两个世界：
  uniform       每个 t 都更新（标准）
  phase_masked  只更新 t mod P ∈ S（S 是偶数相位）
  ⇒ 在 phase_masked 里，某条经历可能离末尾很远，但它之后被更新很多次
     （只要它的相位还在 S 里），也可能离末尾很近却再也不会被更新。

对每条经历 i，算三个量：
  gap(i)     = (N_TRAIN-1) - i          离末尾多远
  chance(i)  = 之后有多少个 t 会更新到同一相位
  size(i)    = 翻转它之后，读数改变的条数

⇒ 看 size 跟的是 gap 还是 chance。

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


def train_param(h, k, update_set, lr=LR):
    """update_set: 允许更新的 t 的集合；None = 全部。"""
    w = [0.0] * k
    updates = 0
    for t in range(k, len(h)):
        if update_set is not None and t not in update_set:
            continue
        x = h[t - k:t]
        d = sum(w[i] * x[i] for i in range(k))
        err = h[t] - (1 if d > 0 else 0)
        if err:
            for i in range(k):
                w[i] += lr * err * x[i]
            updates += 1
    return w, updates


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


def chance_of(i, n, k, update_set):
    """位置 i 之后，有多少个 t 会更新到同一相位。"""
    if update_set is None:
        return sum(1 for t in range(max(k, i + 1), n) if (t - i) % 1 == 0 and t % 1 == 0
                   and (t - i) % (1) == 0) if False else sum(
            1 for t in range(max(k, i + 1), n))
    return sum(1 for t in range(max(k, i + 1), n) if t in update_set)


def run(p, masked):
    k = p - 1
    n = N_TRAIN + N_PROBE + 2
    rows = []
    for s in range(PATTERNS):
        pat = balanced_pattern(p, s)
        obs, truth = world(n, pat, seed=s * 31 + 7)
        hist, pt = obs[:N_TRAIN], truth[N_TRAIN:N_TRAIN + N_PROBE]

        if masked:
            S = {t for t in range(p) if t % 2 == 0}
            update_set = {t for t in range(k, N_TRAIN) if t % p in S}
        else:
            update_set = None

        w_base, n_upd = train_param(hist, k, update_set)
        base = probe(w_base, hist, pt, k)
        acc = hits(base, pt)

        for i in range(len(hist)):
            hh = hist[:i] + [1 - hist[i]] + hist[i + 1:]
            w2, _ = train_param(hh, k, update_set)
            size = len(pt) - hits(probe(w2, hh, pt, k), base)
            gap = (N_TRAIN - 1) - i
            if masked:
                ch = sum(1 for t in update_set if t > i and (t % p) == (i % p))
            else:
                ch = sum(1 for t in range(max(k, i + 1), N_TRAIN) if (t % p) == (i % p))
            rows.append(dict(seed=s, i=i, gap=gap, chance=ch, size=size,
                             acc=acc, n_upd=n_upd))
    return rows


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
    mx = sum(rx) / n
    my = sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    dx = sum((a - mx) ** 2 for a in rx) ** 0.5
    dy = sum((b - my) ** 2 for b in ry) ** 0.5
    return num / (dx * dy) if dx and dy else float("nan")


def part2():
    """第一部分（phase_masked）不够：它把学习弄坏了。
    换个不破坏学习的解耦手段：让 N_TRAIN mod P ≠ 0。
    ⇒ 那时不同相位的「离末尾距离」与「之后还剩几次同相位更新」自然错开。
    """
    print("=" * 72)
    print("第二部分：不解耦学习，只错开相位 —— 换 N_TRAIN mod P")
    print()
    for p in P_LIST:
        k = p - 1
        print(f"== P={p}  k={k} ==")
        print(f"   {'N':>4}{'N mod P':>9}{'准确率':>9}"
              f"{'sp(size,gap)':>15}{'sp(size,chan)':>15}{'sp(gap,chan)':>15}")
        for n_train in range(200, 200 + p):
            n = n_train + N_PROBE + 2
            accs, sizes, gaps, chs = [], [], [], []
            for s in range(PATTERNS):
                pat = balanced_pattern(p, s)
                obs, truth = world(n, pat, seed=s * 31 + 7)
                hist, pt = obs[:n_train], truth[n_train:n_train + N_PROBE]
                w0, _ = train_param(hist, k, None)
                base = probe(w0, hist, pt, k)
                accs.append(hits(base, pt))
                for i in range(max(0, n_train - 40), n_train):
                    hh = hist[:i] + [1 - hist[i]] + hist[i + 1:]
                    w2, _ = train_param(hh, k, None)
                    sizes.append(len(pt) - hits(probe(w2, hh, pt, k), base))
                    gaps.append((n_train - 1) - i)
                    chs.append(sum(1 for t in range(max(k, i + 1), n_train)
                                   if (t % p) == (i % p)))
            print(f"   {n_train:>4}{n_train % p:>9}"
                  f"{f'{min(accs)}..{max(accs)}/40':>9}"
                  f"{spearman(sizes, gaps):>15.3f}"
                  f"{spearman(sizes, chs):>15.3f}"
                  f"{spearman(gaps, chs):>15.3f}")
        print()


def main():
    print("原型 v36：作用大小 vs 作用机会")
    print(f"N_TRAIN={N_TRAIN}  N_PROBE={N_PROBE}  LR={LR}  pattern 数={PATTERNS}  无噪声")
    print()
    for p in P_LIST:
        k = p - 1
        for masked in (False, True):
            rows = run(p, masked)
            # 只取最后 40 条经历（太老的 size 恒 0，会污染相关）
            recent = [r for r in rows if r["gap"] < 40]
            sizes = [r["size"] for r in recent]
            gaps = [r["gap"] for r in recent]
            chs = [r["chance"] for r in recent]
            name = "phase_masked" if masked else "uniform"
            accs = sorted({r["acc"] for r in rows})
            print(f"== P={p} k={k}  {name} ==")
            print(f"   准确率范围 {accs[0]}..{accs[-1]}/40   更新次数 "
                  f"{sorted({r['n_upd'] for r in rows})}")
            print(f"   最后 40 条经历里：size 非零 {sum(1 for s in sizes if s)}/{len(recent)}  "
                  f"chance 取值 {sorted(set(chs))}")
            print(f"   spearman(size, gap)    = {spearman(sizes, gaps):+.3f}")
            print(f"   spearman(size, chance) = {spearman(sizes, chs):+.3f}")
            print(f"   spearman(gap, chance)  = {spearman(gaps, chs):+.3f}")
            print()
    part2()
    print("== 我没答什么 ==")
    print("  · phase_masked 只试了偶数相位这一种掩码。")
    print("  · 只取最后 40 条经历做相关；更老的那批 size 恒 0。")
    print("  · 只用 balanced pattern，无噪声。")


if __name__ == "__main__":
    main()
