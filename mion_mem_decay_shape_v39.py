"""原型 v39：作用随「离末尾的距离」怎么衰减 —— 形状是什么。

§三十六 的结论：作用跟的是【位置】，不跟【被改次数】。
⇒ 而从没说过：作用随位置【怎么衰减】。

本脚本把那条曲线整个画出来：
  对每个 d（离末尾的距离，0 = 最后一条），翻转那个位置，量读数改变的条数。
  ⇒ size(d) 作为 d 的函数。

如果它是平滑衰减 ⇒ "稍微靠后一点"也还行。
如果它是阶梯 / 悬崖 ⇒ 只有某一小段区间有作用，之外是零。

P = 5 / 7 / 11；balanced 与 unbalanced 两种 pattern；无噪声。

只为报数。解释归提想法的人。
"""
import random

P_LIST = (5, 7, 11)
N_TRAIN = 200
N_PROBE = 40
LR = 0.5
PER_CONFIG = 4


def make_pattern(p, k_ones, seed):
    rng = random.Random(seed)
    bits = [1] * k_ones + [0] * (p - k_ones)
    rng.shuffle(bits)
    return bits


def world_obs(n, pattern):
    p = len(pattern)
    return [pattern[t % p] for t in range(n)]


def train(h, k, lr=LR):
    w = [0.0] * k
    for t in range(k, len(h)):
        x = h[t - k:t]
        d = sum(w[i] * x[i] for i in range(k))
        err = h[t] - (1 if d > 0 else 0)
        if err:
            for i in range(k):
                w[i] += lr * err * x[i]
    return w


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


def curve(p, k_ones):
    """返回 [size(d) for d in 0..max_d]，按 PER_CONFIG 个 pattern 取平均。"""
    k = p - 1
    n = N_TRAIN + N_PROBE + 2
    max_d = N_TRAIN - k - 1
    acc = [0.0] * (max_d + 1)
    accs = []
    for s in range(PER_CONFIG):
        pat = make_pattern(p, k_ones, seed=s * 41 + 13)
        obs = world_obs(n, pat)
        hist, pt = obs[:N_TRAIN], obs[N_TRAIN:N_TRAIN + N_PROBE]
        w0 = train(hist, k)
        base = probe(w0, hist, pt, k)
        accs.append(hits(base, pt))
        for d in range(max_d + 1):
            i = N_TRAIN - 1 - d
            if i < 0:
                break
            hh = hist[:i] + [1 - hist[i]] + hist[i + 1:]
            w2 = train(hh, k)
            acc[d] += len(pt) - hits(probe(w2, hh, pt, k), base)
    return [v / PER_CONFIG for v in acc], accs


def describe(curve_vals):
    """压缩成：前 5、后 5、非零区间、最大、有几种取值。"""
    nz = [d for d, v in enumerate(curve_vals) if v > 0]
    vals = sorted({round(v, 6) for v in curve_vals})
    return dict(
        head=[round(v, 2) for v in curve_vals[:6]],
        tail=[round(v, 2) for v in curve_vals[-6:]],
        nonzero_span=(min(nz), max(nz)) if nz else None,
        n_nonzero=len(nz),
        max_val=round(max(curve_vals), 2),
        n_distinct=len(vals),
        distinct_top=vals[-6:],
    )


def main():
    print("原型 v39：作用随距离怎么衰减")
    print(f"N_TRAIN={N_TRAIN}  N_PROBE={N_PROBE}  LR={LR}  "
          f"每个配置 {PER_CONFIG} 个 pattern  无噪声")
    print("d = 离末尾的距离（0 = 最后一条经历）；size = 翻转它之后读数改变条数")
    print()
    for p in P_LIST:
        for k_ones, label in ((p // 2, "balanced"), (1, "ones=1"),
                              (p - 1, f"ones={p-1}")):
            vals, accs = curve(p, k_ones)
            info = describe(vals)
            print(f"== P={p}  {label}  (k={p-1})  准确率 {min(accs)}..{max(accs)}/40 ==")
            print(f"   d=0..5   {info['head']}")
            print(f"   d=末尾   {info['tail']}")
            print(f"   非零区间 {info['nonzero_span']}  非零个数 {info['n_nonzero']}  "
                  f"最大 {info['max_val']}  取值种类 {info['n_distinct']}")
            print(f"   最大的几个取值 {info['distinct_top']}")
            # 粗看形状：把 d 分成 10 段，报每段均值
            n = len(vals)
            seg = max(1, n // 10)
            bins = []
            for b in range(10):
                chunk = vals[b * seg:(b + 1) * seg] if b < 9 else vals[9 * seg:]
                bins.append(round(sum(chunk) / len(chunk), 2) if chunk else 0.0)
            print(f"   分 10 段均值（d 从大到小）{bins}")
            print()
    print("== 我没答什么 ==")
    print("  · 只 4 个 pattern / 配置；无噪声。")
    print("  · 只 balanced 与 ones=1 / ones=P-1 三种 pattern 类型。")


if __name__ == "__main__":
    main()
