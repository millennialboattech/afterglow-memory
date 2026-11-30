"""原型 v10：噪声免疫，是性质还是"数据太多"？

v9（N_TRAIN = 400）：四个 P、噪声 0→10%，状态臂 gap≡0 全部 40/40，一个没掉。

我的怀疑：400 条 ÷ P 个相位 = 每相位至少 36 条；
噪声 10% 只翻 3~4 条，改不了计数的符号。
⇒ 所以那不是"状态型免疫噪声"，是【我的训练数据够多】。

v10 缩训练长度，看噪声在哪一点开始咬进去。
⇒ 若存在一个清楚的边界，那"免疫"就是【那个数据量的性质】，不是普遍性质。
⇒ 若没有边界，那我的怀疑错了。

只看 P = 5 与 P = 11（最短与最长）。每格 20 个 pattern。
只为报数。解释归提想法的人。
"""
import random
import statistics

N_PROBE = 40
PATTERNS = 20


def make_pattern(p, seed):
    rng = random.Random(seed)
    half = p // 2
    bits = [1] * half + [0] * (p - half)
    rng.shuffle(bits)
    return bits


def world(n, pattern, seed, noise):
    rng = random.Random(seed)
    p = len(pattern)
    obs, truth = [], []
    for t in range(n):
        v = pattern[t % p]
        truth.append(v)
        obs.append(1 - v if rng.random() < noise else v)
    return obs, truth


def state_predict(history, p):
    counts = [0] * p
    for t, v in enumerate(history):
        counts[t % p] += 1 if v == 1 else -1
    return 1 if counts[len(history) % p] > 0 else 0


def readout(fn, history, probe_truth):
    h = list(history)
    out = []
    for step in range(len(probe_truth)):
        v = fn(h)
        out.append(v)
        h.append(probe_truth[step])
    return out


def hits(pred, truth):
    return sum(1 for a, b in zip(pred, truth) if a == b)


def cell(p, n_train, noise):
    """gap = 0 时状态臂的准确率（满分 N_PROBE），跨 20 个 pattern。"""
    vals = []
    for s in range(PATTERNS):
        pattern = make_pattern(p, s)
        need = n_train + N_PROBE + 2
        obs, truth = world(need, pattern, seed=s * 31 + 7, noise=noise)
        hist = obs[:n_train]
        pt = truth[n_train:n_train + N_PROBE]
        assert len(pt) == N_PROBE
        vals.append(hits(readout(lambda h: state_predict(h, p), hist, pt), pt))
    return vals


def main():
    print("原型 v10：噪声免疫，是性质还是数据太多？")
    print(f"probe {N_PROBE}；每格 20 个 pattern；gap = 0；只看 gap≡0 那一格")
    print()
    for p in (5, 11):
        print(f"== P = {p} ==")
        print(f"   {'N_TRAIN':>8} {'每相位条数':>10} "
              f"{'noise=0':>16} {'noise=0.05':>16} {'noise=0.10':>16} {'noise=0.20':>16}")
        for n_train in (20, 40, 80, 160, 400):
            per_phase = n_train // p
            cols = []
            for noise in (0.0, 0.05, 0.10, 0.20):
                v = cell(p, n_train, noise)
                full = sum(1 for x in v if x == N_PROBE) / len(v)
                cols.append(f"{min(v)}..{max(v)} ({full:.0%}满)")
            print(f"   {n_train:>8} {per_phase:>10} "
                  + " ".join(f"{c:>16}" for c in cols))
        print()
    print("== 只报数，不解释。解释归提想法的人。 ==")
    print("（括号里是该档 20 个 pattern 中拿到满分的比例）")


if __name__ == "__main__":
    main()
