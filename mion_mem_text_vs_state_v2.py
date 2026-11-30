"""B3-text / B3-state 最小原型 v2。

v1 的 ③ 是空转的：两条臂都 0/400。
那是【读出没有分辨力】，不是"没有可归因性"。
⇒ v2 把读出从「单点预测」换成「一段预测序列」，
  并把世界分两档：无噪声（两臂效果相同）与有噪声。

问题（v0.6 §4.6）：
  记忆是「被检索出来的文本」，还是「留在系统里的状态」？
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


# ---------------------------------------------------------------- 文本臂
def text_predict(history):
    """只用历史文本：按最长可用上下文查表做多数投票，预测下一位。"""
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


# ---------------------------------------------------------------- 状态臂
def state_predict(history):
    """没有条目，只有一张相位计数表（对历史顺序有损）。"""
    counts = [0] * P
    for t, v in enumerate(history):
        counts[t % P] += 1 if v == 1 else -1
    return 1 if counts[len(history) % P] > 0 else 0


# ---------------------------------------------------------------- 读出
def readout(train_pred_fn, history, probe_truth):
    """把 history 喂给它，然后让它连续预测 N_PROBE 步（把猜到的接回历史）。"""
    h = list(history)
    out = []
    for step in range(N_PROBE):
        v = train_pred_fn(h)
        out.append(v)
        h.append(probe_truth[step])   # 真值回灌，误差不累积
    return out


def hits(pred, truth):
    return sum(1 for a, b in zip(pred, truth) if a == b)


def loo_influence(fn, history, probe_truth):
    """逐条翻转，看读出的【预测序列】有多少位变。返回每个位置的影响位数。"""
    base = readout(fn, history, probe_truth)
    infl = []
    for i in range(len(history)):
        h = list(history)
        h[i] = 1 - h[i]
        got = readout(fn, h, probe_truth)
        infl.append(sum(1 for a, b in zip(base, got) if a != b))
    return infl


def summarize(name, infl, n):
    nonzero = [(i, v) for i, v in enumerate(infl) if v > 0]
    total = sum(infl)
    far = [i for i, _ in nonzero if i < n - P]
    print(f"   {name}")
    print(f"     有位改变的经历：{len(nonzero)} / {n}    总影响位数 {total}")
    if nonzero:
        peak = max(v for _, v in nonzero)
        print(f"     单条最大影响 {peak} 位    最后 {P} 条以内被影响 {len(nonzero) - len(far)} 条")
        near_end = [i for i, _ in nonzero if i >= n - 20]
        print(f"     末 20 条内被影响：{len(near_end)} 条")


def one_world(noise, label):
    obs, truth = world(N_TRAIN + N_PROBE, seed=7, noise=noise)
    hist = obs[:N_TRAIN]
    probe_truth = truth[N_TRAIN:N_TRAIN + N_PROBE]

    pt = readout(text_predict, hist, probe_truth)
    ps = readout(state_predict, hist, probe_truth)
    ht, hs = hits(pt, probe_truth), hits(ps, probe_truth)

    print(f"== {label}（noise={noise}）==")
    print(f"   效果：文本臂 {ht}/{N_PROBE}   状态臂 {hs}/{N_PROBE}   差 {abs(ht - hs)}")
    print(f"   移除历史后：文本臂只能给常数猜测；状态臂不受影响"
          f"（它本来就不读历史）")
    print()
    print("   逐条 leave-one-out（读出 = 连续 40 步预测序列）")
    summarize("文本臂", loo_influence(text_predict, hist, probe_truth), N_TRAIN)
    summarize("状态臂", loo_influence(state_predict, hist, probe_truth), N_TRAIN)
    print()
    return ht, hs


def main():
    print("B3-text / B3-state 最小原型 v2")
    print(f"世界：周期 {P} 二元序列；训练 {N_TRAIN} 条；读出 = 连续 {N_PROBE} 步预测；seed=7")
    print()
    one_world(0.00, "A 无噪声")
    one_world(0.05, "B 有噪声 5%")
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
