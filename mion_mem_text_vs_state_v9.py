"""原型 v9：噪声 × 周期 —— 位置锚定在有噪声时还成不成立。

v8（无噪声）：P = 3/5/7/11，gap ≡ 0 (mod P) 时状态臂 240 次全部满分；
              gap ≢ 0 时中位 13..18；文本臂 35..40。

问题：那个结论需不需要「历史是干净的」？
⇒ 扫噪声 0 / 0.02 / 0.05 / 0.10，每档仍用 20 个随机 pattern。

要看的：
  ① gap ≡ 0 时，噪声到多少，状态臂的满分破掉
  ② gap ≢ 0 时，那个"系统性偏移"在噪声下还在不在
  ③ 文本臂对噪声的敏感度

只为报数。解释归提想法的人。
"""
import random
import statistics

N_TRAIN = 400
N_PROBE = 40
NOISES = (0.0, 0.02, 0.05, 0.10)
PERIODS = (3, 5, 7, 11)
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


def build_text_table(history, k):
    """表格只依赖 history，不依赖 probe ⇒ 每格建一次就够。"""
    table = {}
    for ctx_len in range(1, k + 1):
        d = {}
        for i in range(len(history) - ctx_len):
            key = tuple(history[i:i + ctx_len])
            d.setdefault(key, {}).setdefault(history[i + ctx_len], 0)
            d[key][history[i + ctx_len]] += 1
        table[ctx_len] = d
    return table


def text_predict(table, history, k):
    for ctx_len in range(min(k, len(history)), 0, -1):
        key = tuple(history[-ctx_len:])
        votes = table[ctx_len].get(key)
        if votes:
            return max(sorted(votes), key=lambda x: votes[x])
    return 1 if sum(history) * 2 >= len(history) else 0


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


def run_cell(p, noise):
    """返回 (gap≡0 的状态臂准确率列表, gap≢0 的列表, 文本臂列表, 文本臂 gap≡0 列表)"""
    z_state, nz_state, all_text, z_text = [], [], [], []
    for s in range(PATTERNS):
        pattern = make_pattern(p, s)
        k = p + 1
        need = N_TRAIN + 2 * p + N_PROBE + 2
        obs, truth = world(need, pattern, seed=s * 31 + 7, noise=noise)
        hist = obs[:N_TRAIN]
        tt = build_text_table(hist, k)
        for gap in range(2 * p + 1):
            start = N_TRAIN + gap
            pt = truth[start:start + N_PROBE]
            assert len(pt) == N_PROBE, f"probe 截短: p={p} s={s} gap={gap}"
            sv = hits(readout(lambda h: state_predict(h, p), hist, pt), pt)
            tv = hits(readout(lambda h: text_predict(tt, h, k), hist, pt), pt)
            all_text.append(tv)
            if gap % p == 0:
                z_state.append(sv)
                z_text.append(tv)
            else:
                nz_state.append(sv)
    return z_state, nz_state, all_text, z_text


def main():
    print("原型 v9：噪声 × 周期")
    print(f"训练 {N_TRAIN}；probe {N_PROBE}；每格 20 个随机平衡 pattern；文本臂 K_TEXT = P+1")
    print()
    for p in PERIODS:
        print(f"== P = {p} ==")
        print(f"   {'noise':>6} {'gap≡0 状态臂':>22} {'gap≢0 状态臂':>18} "
              f"{'文本臂(全 gap)':>18} {'满分率 gap≡0':>14}")
        for noise in NOISES:
            zs, nzs, at, zt = run_cell(p, noise)
            full = sum(1 for v in zs if v == N_PROBE) / len(zs)
            print(f"   {noise:>6.2f} "
                  f"{f'{min(zs)}..{max(zs)} (中位 {statistics.median(zs):.0f})':>22} "
                  f"{f'{min(nzs)}..{max(nzs)} (中位 {statistics.median(nzs):.0f})':>18} "
                  f"{f'{min(at)}..{max(at)} (中位 {statistics.median(at):.0f})':>18} "
                  f"{full:>13.0%}")
        print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
