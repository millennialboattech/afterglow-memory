"""原型 v30：RUN_QUEUE 29 / 30。

29  25 那刀的设计重做 —— 上一版的 mixed 太粗：
      它「两臂一致取该值、不一致答 0」，而在无噪声下两臂几乎总一致
      ⇒ mixed ≈ param，那 15 条不是"混合臂的归因级别"。
    这一版让两臂【真的会分歧】：
      count 臂用 P 个相位（满分）
      param 臂用更短的窗口 k = 3（会犯错）
      ⇒ mixed 才有意义。
    三种混合：
      a 按置信度：|count 的计数| 与 |param 的 dot| 都归一化到 [0,1]，取大的那边
      b 加权求和：sign(count) + sign(dot)，>0 取 1，<0 取 0，=0 取 0
      c 严格分歧时取 count（"相信计数"）

30  23 那刀扩开：不平衡 pattern（1/2/3/4 个 1）与 P = 3/5/7/11，
    看 k = P−1 时「全非零」还在不在。

只为报数。解释归提想法的人。
"""
import itertools
import random

N_PROBE = 40
PATTERNS = 20
LR = 0.5
PER_PHASE = 36


def balanced_pattern(p, seed):
    rng = random.Random(seed)
    half = p // 2
    bits = [1] * half + [0] * (p - half)
    rng.shuffle(bits)
    return bits


def pattern_with_k_ones(p, k, seed):
    rng = random.Random(seed)
    bits = [1] * k + [0] * (p - k)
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


def train_count(h, p):
    c = [0] * p
    for t, v in enumerate(h):
        c[t % p] += 1 if v == 1 else -1
    return c


def pred_count(c, p, n):
    return 1 if c[n % p] > 0 else 0


def train_param(h, k, lr=LR):
    w = [0.0] * k
    for t in range(k, len(h)):
        x = h[t - k:t]
        d = sum(w[i] * x[i] for i in range(k))
        err = h[t] - (1 if d > 0 else 0)
        if err:
            for i in range(k):
                w[i] += lr * err * x[i]
    return w


def dot(w, h, k):
    x = h[-k:]
    return sum(w[i] * x[i] for i in range(k))


def pred_param(w, h, k):
    return 1 if dot(w, h, k) > 0 else 0


def probe(make_pred, history, pt):
    h = list(history)
    out = []
    for s in range(len(pt)):
        out.append(make_pred(h))
        h.append(pt[s])
    return out


def hits(a, b):
    return sum(1 for x, y in zip(a, b) if x == y)


# ---------------- 30 ----------------
def part30():
    print("== 30 · k = P−1 时「全非零」在不平衡 pattern 与别的 P 上还在吗 ==")
    print(f"   {'P':>3} {'ones':>5} {'k=P−1':>6} {'非零(中位)':>12} {'全非零比例':>10}")
    for p in (3, 5, 7, 11):
        for k_ones in range(1, p):
            nz, total = [], []
            for s in range(min(PATTERNS, 10)):
                pat = pattern_with_k_ones(p, k_ones, s)
                n_train = PER_PHASE * p
                obs, _ = world(n_train, pat, seed=s * 31 + 7)
                w = train_param(obs[:n_train], p - 1)
                c = sum(1 for v in w if v != 0.0)
                nz.append(c)
                total.append(p - 1)
            nz.sort()
            full = sum(1 for c in nz if c == p - 1) / len(nz)
            print(f"   {p:>3} {k_ones:>5} {p-1:>6} {nz[len(nz)//2]:>12} "
                  f"{full:>9.0%}")
    print()


# ---------------- 29 ----------------
def part29():
    print("== 29 · 两臂真分歧时的归因级别 ==")
    print("   count 臂用 P 相位（满分）；param 臂用 k=3（会犯错）")
    print()
    for p in (5, 11):
        n_train = PER_PHASE * p
        k_short = 3
        print(f"   == P = {p} ==")
        print(f"   {'臂':>12} {'准确率':>12} {'逐条能改变':>12} {'位置范围':>18}")
        for name in ("count", "param_k3", "mixed_conf", "mixed_weight", "mixed_prefer_count"):
            accs, pos = [], set()
            for s in range(PATTERNS):
                pat = balanced_pattern(p, s)
                obs, truth = world(n_train + N_PROBE + 2, pat, seed=s * 31 + 7)
                hist, pt = obs[:n_train], truth[n_train:n_train + N_PROBE]

                def make(h, c, w):
                    a = pred_count(c, p, len(h))
                    b = pred_param(w, h, k_short)
                    if name == "count":
                        return a
                    if name == "param_k3":
                        return b
                    if name == "mixed_conf":
                        # 两边都归一化：count 用 |c|/n 相位样本数；param 用 |dot|
                        cc = abs(c[len(h) % p]) / max(1, n_train // p)
                        dd = min(1.0, abs(dot(w, h, k_short)) / max(1e-9, LR * 4))
                        return a if cc >= dd else b
                    if name == "mixed_weight":
                        va = 1.0 if c[len(h) % p] > 0 else -1.0
                        vb = 1.0 if dot(w, h, k_short) > 0 else -1.0
                        return 1 if (va + vb) > 0 else 0
                    if name == "mixed_prefer_count":
                        return a if a != b else b
                    raise ValueError(name)

                c0 = train_count(hist, p)
                w0 = train_param(hist, k_short)
                base = probe(lambda h, c0=c0, w0=w0: make(h, c0, w0), hist, pt)
                accs.append(hits(base, pt))
                for i in range(len(hist)):
                    hh = hist[:i] + [1 - hist[i]] + hist[i + 1:]
                    c2 = train_count(hh, p)
                    w2 = train_param(hh, k_short)
                    if probe(lambda h, c2=c2, w2=w2: make(h, c2, w2), hh, pt) != base:
                        pos.add(i)
            pos = sorted(pos)
            rng_s = f"{min(pos)}..{max(pos)}" if pos else "-"
            print(f"   {name:>12} {f'{min(accs)}..{max(accs)}/40':>12} "
                  f"{len(pos):>12} {rng_s:>18}")
        print()


def main():
    part30()
    part29()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
