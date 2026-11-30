"""原型 v5：那 100 个 probe 起点，是不是只有 5 个不同的东西。

v4 的结果：扫 100 个起点，文本臂准确率 19..40、状态臂 4..40。
「运气」不是解释。而世界是周期 5 的 ——
⇒ 猜测：100 个起点不是 100 个不同的东西，是【5 个相位】各重复 20 次。
⇒ 若成立，v3/v4 的所有数都能被一个变量解释：起点 mod P。

只为报数。解释归提想法的人。
"""
import random

P = 5
N_TRAIN = 400
K_TEXT = 6


def world(n, seed, noise=0.0):
    rng = random.Random(seed)
    pattern = [1, 0, 1, 1, 0]
    obs, truth = [], []
    for t in range(n):
        v = pattern[t % P]
        truth.append(v)
        obs.append(1 - v if rng.random() < noise else v)
    return obs, truth


def text_predict(history):
    table = {}
    for ctx_len in range(1, K_TEXT + 1):
        d = {}
        for i in range(len(history) - ctx_len):
            key = tuple(history[i:i + ctx_len])
            d.setdefault(key, {}).setdefault(history[i + ctx_len], 0)
            d[key][history[i + ctx_len]] += 1
        table[ctx_len] = d
    for ctx_len in range(min(K_TEXT, len(history)), 0, -1):
        key = tuple(history[-ctx_len:])
        votes = table[ctx_len].get(key)
        if votes:
            return max(sorted(votes), key=lambda k: votes[k])
    return 1 if sum(history) * 2 >= len(history) else 0


def state_predict(history):
    counts = [0] * P
    for t, v in enumerate(history):
        counts[t % P] += 1 if v == 1 else -1
    return 1 if counts[len(history) % P] > 0 else 0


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


def main():
    obs, truth = world(N_TRAIN + 100 + 40 + 5, seed=7)
    hist = obs[:N_TRAIN]
    print("原型 v5：100 个起点，按 start mod 5 分组")
    print(f"周期 {P}；训练 {N_TRAIN}（{N_TRAIN} mod {P} = {N_TRAIN % P}）；seed=7；无噪声；probe 40 步")
    print()

    groups = {k: [] for k in range(P)}
    for start in range(N_TRAIN, N_TRAIN + 100):
        pt = truth[start:start + 40]
        assert len(pt) == 40, f'probe 被截短: start={start} len={len(pt)}'
        groups[start % P].append((
            hits(readout(text_predict, hist, pt), pt),
            hits(readout(state_predict, hist, pt), pt),
            start,
        ))

    print(f"  {'start mod P':>12} {'起点数':>6} {'文本臂 准确率':>28} {'状态臂 准确率':>28}")
    for k in range(P):
        g = groups[k]
        ta = [x[0] for x in g]
        sa = [x[1] for x in g]
        print(f"  {k:>12} {len(g):>6} "
              f"{f'{min(ta)}..{max(ta)}  (全同: {min(ta)==max(ta)})':>28} "
              f"{f'{min(sa)}..{max(sa)}  (全同: {min(sa)==max(sa)})':>28}")
    print()

    # 组内是否完全一致
    t_same = all(len({x[0] for x in groups[k]}) == 1 for k in range(P))
    s_same = all(len({x[1] for x in groups[k]}) == 1 for k in range(P))
    print(f"  组内是否完全一致：文本臂 {t_same}   状态臂 {s_same}")
    print()

    # 相位级明细
    print("  逐相位（每个相位 20 个起点，取该组唯一值）：")
    for k in range(P):
        ta = sorted({x[0] for x in groups[k]})
        sa = sorted({x[1] for x in groups[k]})
        print(f"    start mod {P} = {k}：文本 {ta}   状态 {sa}")
    print()

    # 换一个种子，看相位表是否稳定
    print("  换种子（seed=11 / 13），看相位表是否稳定：")
    for sd in (11, 13):
        obs2, truth2 = world(N_TRAIN + 100 + 40 + 5, seed=sd)
        hist2 = obs2[:N_TRAIN]
        row = []
        for k in range(P):
            ta, sa = set(), set()
            for start in range(N_TRAIN, N_TRAIN + 100):
                if start % P != k:
                    continue
                pt = truth2[start:start + 40]
                assert len(pt) == 40, f'probe 被截短: start={start} len={len(pt)}'
                ta.add(hits(readout(text_predict, hist2, pt), pt))
                sa.add(hits(readout(state_predict, hist2, pt), pt))
            row.append((k, sorted(ta), sorted(sa)))
        for k, ta, sa in row:
            print(f"    seed={sd}  phase {k}：文本 {ta}   状态 {sa}")
    print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
