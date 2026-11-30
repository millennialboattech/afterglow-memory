"""原型 v8：位置锚定随不随周期 P 走？

v7（P=5，单一 pattern）：状态臂只在 gap ≡ 0 (mod P) 时满分，其余掉到 8 / 24。

问题：那是【结构】，还是【我手写的那个 pattern 的形状】？
  ⇒ 状态臂错位后的准确率，取决于 pattern 在相位 n 与 (n+gap) 上是否相同。
    若两者常相同，错位也不掉分；若常相反，掉得狠。
  ⇒ 所以单 pattern 的数是"这个 pattern 的数"，不是"位置锚定的数"。

v8 的做法：每个 P 用 20 个随机平衡 pattern，报分布。
  另：文本臂的 K_TEXT 固定为 P+1 —— 让文本臂至少能看到一个完整周期，
      否则它学不到周期，比较就不公平。

只为报数。解释归提想法的人。
"""
import random
import statistics

N_TRAIN = 400
N_PROBE = 40


def make_pattern(p, seed):
    rng = random.Random(seed)
    half = p // 2
    bits = [1] * half + [0] * (p - half)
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


def text_predict(history, k):
    table = {}
    for ctx_len in range(1, k + 1):
        d = {}
        for i in range(len(history) - ctx_len):
            key = tuple(history[i:i + ctx_len])
            d.setdefault(key, {}).setdefault(history[i + ctx_len], 0)
            d[key][history[i + ctx_len]] += 1
        table[ctx_len] = d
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


def run_one(p, pat_seed):
    pattern = make_pattern(p, pat_seed)
    k = p + 1
    need = N_TRAIN + 2 * p + N_PROBE + 2
    obs, truth = world(need, pattern, seed=pat_seed * 31 + 7)
    hist = obs[:N_TRAIN]
    state_by_gap, text_by_gap = {}, {}
    for gap in range(2 * p + 1):
        start = N_TRAIN + gap
        pt = truth[start:start + N_PROBE]
        assert len(pt) == N_PROBE, f"probe 截短 gap={gap}"
        state_by_gap[gap] = hits(readout(lambda h: state_predict(h, p), hist, pt), pt)
        text_by_gap[gap] = hits(readout(lambda h: text_predict(h, k), hist, pt), pt)
    return state_by_gap, text_by_gap


def main():
    print("原型 v8：位置锚定随不随周期 P 走？（每个 P 用 20 个随机平衡 pattern）")
    print(f"训练 {N_TRAIN}；probe {N_PROBE} 步；无噪声；文本臂 K_TEXT = P+1")
    print()
    for p in (3, 5, 7, 11):
        zeros, nonzeros, texts = [], [], []
        all_zero_full = True
        for s in range(20):
            st, tx = run_one(p, s)
            for gap, v in st.items():
                if gap % p == 0:
                    zeros.append(v)
                else:
                    nonzeros.append(v)
            texts.extend(tx.values())
            if any(v != N_PROBE for g, v in st.items() if g % p == 0):
                all_zero_full = False

        print(f"== P = {p} ==")
        print(f"   状态臂  gap ≡ 0 (mod {p})：{min(zeros)}..{max(zeros)}"
              f"   （{len(zeros)} 次取样；每个 pattern 都满分？{all_zero_full}）")
        print(f"   状态臂  gap ≢ 0       ：{min(nonzeros)}..{max(nonzeros)}"
              f"   中位 {statistics.median(nonzeros):.0f}")
        print(f"   文本臂  全部 gap      ：{min(texts)}..{max(texts)}"
              f"   中位 {statistics.median(texts):.0f}")
        print()

    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
