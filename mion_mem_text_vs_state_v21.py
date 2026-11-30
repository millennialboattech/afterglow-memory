"""原型 v21：渠道②在「末尾决定」里占多少？

§十三 发现：「翻转一条经历」改两样东西：
  ① 参数 w（通过训练）
  ② 探针的输入窗口（当那条在最近 P 条内）

§七~§十二 一直在算 ①。⇒ 那"末尾决定"是 ① 的性质，还是也掺了 ②？

做法：造一个【输入不随翻转改变】的探针。
  固定输入向量 x（不从历史里取），预测 = sign(w·x)。
  ⇒ 翻转任何一条都只通过渠道 ① 影响。
  取全部 2^P 个固定输入，逐个量窗口宽度。

【跑之前的预测，先写下来】
  固定输入下，窗口宽度还是 ≈ P（和正常探针一样）。
  ⇒ 若对：渠道 ② 不是"末尾决定"的来源。
  ⇒ 若错（变宽或消失）：「末尾」下面确实压着两件事。

只为报数。解释归提想法的人。
"""
import itertools
import random

LR = 0.5
P_FIX = 5
PER_PHASE = 36
PATTERNS = 5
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


def train(history, p, lr=LR):
    w = [0.0] * p
    for t in range(p, len(history)):
        x = history[t - p:t]
        dot = sum(w[i] * x[i] for i in range(p))
        err = history[t] - (1 if dot > 0 else 0)
        if err:
            for i in range(p):
                w[i] += lr * err * x[i]
    return w


def dot(w, x):
    return sum(a * b for a, b in zip(w, x))


def window_fixed(hist, p, x):
    """固定输入 x：窗口 = 能翻转 sign(w·x) 的条数。"""
    w0 = train(hist, p)
    base = dot(w0, x) > 0
    cnt = 0
    for i in range(len(hist)):
        h = hist[:i] + [1 - hist[i]] + hist[i + 1:]
        if (dot(train(h, p), x) > 0) != base:
            cnt += 1
    return cnt


def window_history(hist, p, pt):
    """正常探针：窗口 = 能改变 40 步预测序列中任何一步的条数。"""
    def probe(w, h):
        hh = list(h)
        out = []
        for s in range(len(pt)):
            out.append(1 if dot(w, hh[-p:]) > 0 else 0)
            hh.append(pt[s])
        return out
    w0 = train(hist, p)
    base = probe(w0, hist)
    cnt = 0
    for i in range(len(hist)):
        h = hist[:i] + [1 - hist[i]] + hist[i + 1:]
        if probe(train(h, p), h) != base:
            cnt += 1
    return cnt


def main():
    p, per_phase = P_FIX, PER_PHASE
    n = p * per_phase
    print("原型 v21：渠道② 在「末尾决定」里占多少？")
    print(f"P={p}，共 {n} 条；perceptron 在线；无噪声；lr={LR}；每格 {PATTERNS} 个 pattern")
    print()
    print("【跑之前的预测】固定输入下，窗口宽度还是 ≈ P")
    print()

    all_inputs = list(itertools.product((0, 1), repeat=p))
    hist_windows = []
    fixed_counts = []
    for s in range(PATTERNS):
        pattern = make_pattern(p, s)
        obs, truth = world(n + N_PROBE + 2, pattern, seed=s * 31 + 7)
        hist = obs[:n]
        pt = truth[n:n + N_PROBE]
        hw = window_history(hist, p, pt)
        hist_windows.append(hw)
        for x in all_inputs:
            fixed_counts.append((s, x, window_fixed(hist, p, list(x))))

    print("  ① 正常探针（渠道 ①② 都在）：")
    print(f"     五个 pattern 的窗口宽度：{hist_windows}")
    print()

    print(f"  ② 固定输入探针（只有渠道 ①）：共 {len(all_inputs)} 个输入 × {PATTERNS} pattern")
    per_input = {}
    for s, x, c in fixed_counts:
        per_input.setdefault(x, []).append(c)
    sizes = [sum(v) / len(v) for v in per_input.values()]
    sizes.sort()
    print(f"     每个输入的平均窗口宽度：min={min(sizes):.1f}  中位={sizes[len(sizes)//2]:.1f}  max={max(sizes):.1f}")
    print(f"     全部取值的分布：")
    from collections import Counter
    c = Counter(sum(v) / len(v) for v in per_input.values())
    for k in sorted(c):
        print(f"       {k:>5.1f} → {c[k]:>2} 个输入")
    print()

    print("  ③ 对照：正常探针 vs 固定输入探针（中位）")
    print(f"     正常探针中位 {sorted(hist_windows)[len(hist_windows)//2]}")
    print(f"     固定输入中位 {sizes[len(sizes)//2]:.1f}")
    print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
