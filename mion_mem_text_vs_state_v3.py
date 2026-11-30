"""B3-text / B3-state 最小原型 v3：加「整块翻转」。

v2 的结果：
  两个世界（无噪声 / 5% 噪声），两条臂在同一个读出上都是 40/40 —— 效果分不开。
  逐条 leave-one-out：文本臂 2/400 有影响，状态臂 0/400。
  ⇒ 状态臂一条都指不出来。而这有两种读法：
     ① 不可归因（没有哪一条能单独指认）
     ② 太冗余（400 条计数，一条被平均掉）
  ⇒ v3 加【整块翻转】：把同一相位的经历全翻掉，看读出变不变。
     整块翻转有影响 ⇒ 可归因到【类】，不到【条】。
     整块翻转也无影响 ⇒ 连类都指不出。

本实验不验证判据，只报数。
"""
import random

P = 5
N_TRAIN = 400
N_PROBE = 40
K_TEXT = 6


def world(n, seed, noise):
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
    for step in range(N_PROBE):
        v = fn(h)
        out.append(v)
        h.append(probe_truth[step])
    return out


def hits(pred, truth):
    return sum(1 for a, b in zip(pred, truth) if a == b)


def diff(pred_a, pred_b):
    return sum(1 for a, b in zip(pred_a, pred_b) if a != b)


def loo_single(fn, history, probe_truth):
    base = readout(fn, history, probe_truth)
    return [diff(base, readout(fn, history[:i] + [1 - history[i]] + history[i + 1:],
                              probe_truth))
            for i in range(len(history))]


def loo_block(fn, history, probe_truth, phase, window=None):
    """整块翻转：把所有 t ≡ phase (mod P) 的事件翻掉。window 可按相位内第几次切。"""
    base = readout(fn, history, probe_truth)
    h = list(history)
    n_flipped = 0
    for t in range(len(h)):
        if t % P != phase:
            continue
        if window is not None and (t // P) not in window:
            continue
        h[t] = 1 - h[t]
        n_flipped += 1
    return n_flipped, diff(base, readout(fn, h, probe_truth))


def one_world(noise, label):
    obs, truth = world(N_TRAIN + N_PROBE, seed=7, noise=noise)
    hist = obs[:N_TRAIN]
    probe_truth = truth[N_TRAIN:N_TRAIN + N_PROBE]

    ht = hits(readout(text_predict, hist, probe_truth), probe_truth)
    hs = hits(readout(state_predict, hist, probe_truth), probe_truth)
    print(f"== {label}（noise={noise}）==")
    print(f"   效果：文本臂 {ht}/{N_PROBE}   状态臂 {hs}/{N_PROBE}")
    print()

    for name, fn in (("文本臂", text_predict), ("状态臂", state_predict)):
        single = loo_single(fn, hist, probe_truth)
        nz = sum(1 for v in single if v > 0)
        print(f"   {name}")
        print(f"     A 逐条翻转：{nz} / {N_TRAIN} 条有影响")
        blocks = []
        for ph in range(P):
            nf, d = loo_block(fn, hist, probe_truth, ph)
            blocks.append((ph, nf, d))
        print(f"     B 整相位翻转（每块约 {N_TRAIN // P} 条）：")
        for ph, nf, d in blocks:
            print(f"        phase {ph}: 翻 {nf} 条 → 读出变 {d} 位")
        worst = max(blocks, key=lambda x: x[2])
        print(f"     ⇒ 最大整块影响 {worst[2]} 位（phase {worst[0]}）")
        print()
    print()


def main():
    print("B3-text / B3-state 最小原型 v3（加整块翻转）")
    print(f"周期 {P}；训练 {N_TRAIN}；读出 = 连续 {N_PROBE} 步预测；seed=7")
    print()
    one_world(0.00, "A 无噪声")
    one_world(0.05, "B 有噪声 5%")
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
