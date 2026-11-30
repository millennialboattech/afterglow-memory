"""B3-text / B3-state 原型 v4：扫 probe 起点与长度，看那三个数是不是性质。

v3 报的三个数（单次 probe，40 步，起点固定在 400）：
  文本臂 逐条 2/400 ／ 整类 3~6 位
  状态臂 逐条 0/400 ／ 整类 8 位（五个相位一致）

怀疑：状态臂那个「8」可能是算术 ——
  probe 40 步、周期 5 ⇒ 每个相位正好 8 步；
  翻转某一相位 ⇒ 那 8 步全变 ⇒ 8。
⇒ v4 用两组扫来验：
  A 扫 probe 起点（长度固定 40）
  B 扫 probe 长度（起点固定），看状态臂整块影响是否恒等于 N_PROBE/P

只为报数。解释归提想法的人。
"""
import random
import statistics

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


def diff(a, b):
    return sum(1 for x, y in zip(a, b) if x != y)


def block_effects(fn, history, probe_truth):
    base = readout(fn, history, probe_truth)
    out = []
    for ph in range(P):
        h = list(history)
        for t in range(len(h)):
            if t % P == ph:
                h[t] = 1 - h[t]
        out.append(diff(base, readout(fn, h, probe_truth)))
    return out


def single_effect_count(fn, history, probe_truth):
    base = readout(fn, history, probe_truth)
    n = 0
    for i in range(len(history)):
        h = history[:i] + [1 - history[i]] + history[i + 1:]
        if diff(base, readout(fn, h, probe_truth)):
            n += 1
    return n


def hits(pred, truth):
    return sum(1 for a, b in zip(pred, truth) if a == b)


def sweep_starts():
    print("A · 扫 probe 起点（长度固定 40，起点 400..499）")
    obs, truth = world(N_TRAIN + 120, seed=7)
    hist = obs[:N_TRAIN]
    t_eff, s_eff, t_acc, s_acc = [], [], [], []
    for start in range(N_TRAIN, N_TRAIN + 100):
        pt = truth[start:start + 40]
        be_t = block_effects(text_predict, hist, pt)
        be_s = block_effects(state_predict, hist, pt)
        t_eff.append((min(be_t), max(be_t)))
        s_eff.append((min(be_s), max(be_s)))
        t_acc.append(hits(readout(text_predict, hist, pt), pt))
        s_acc.append(hits(readout(state_predict, hist, pt), pt))

    def span(vals, name):
        lo = min(v[0] for v in vals)
        hi = max(v[1] for v in vals)
        print(f"   {name}：整类影响区间  min={lo}  max={hi}  "
              f"（每个起点取五相位的最小/最大）")
    span(t_eff, "文本臂")
    span(s_eff, "状态臂")
    print(f"   准确率：文本臂 {min(t_acc)}..{max(t_acc)}  状态臂 {min(s_acc)}..{max(s_acc)}"
          f"（满分 40）")
    print()

    print("   单条翻转（只扫 5 个起点，400 次翻转太贵）：")
    for start in range(N_TRAIN, N_TRAIN + 5):
        pt = truth[start:start + 40]
        nt = single_effect_count(text_predict, hist, pt)
        ns = single_effect_count(state_predict, hist, pt)
        print(f"     起点 {start}：文本 {nt}/400   状态 {ns}/400")
    print()


def sweep_lengths():
    print("B · 扫 probe 长度（起点固定 400），验「状态臂整类影响 = N_PROBE / P」")
    obs, truth = world(N_TRAIN + 200, seed=7)
    hist = obs[:N_TRAIN]
    print(f"   {'N_PROBE':>8} {'N/P':>6} {'状态臂五相位':>22} {'文本臂五相位':>22}")
    for n_probe in (5, 10, 20, 40, 80, 120):
        pt = truth[N_TRAIN:N_TRAIN + n_probe]
        be_s = block_effects(state_predict, hist, pt)
        be_t = block_effects(text_predict, hist, pt)
        expect = n_probe // P
        print(f"   {n_probe:>8} {expect:>6} {str(be_s):>22} {str(be_t):>22}")
    print()


def main():
    print("B3-text / B3-state 原型 v4：扫 probe 起点与长度")
    print(f"周期 {P}；训练 {N_TRAIN}；seed=7；无噪声")
    print()
    sweep_starts()
    sweep_lengths()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
