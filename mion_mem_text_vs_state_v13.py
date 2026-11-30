"""原型 v13：一个【连续】的状态臂 —— 参数量化，不是计数。

§六 说：计数型的准确率是可算量（1920/1920），因为翻符号是离散事件。
⇒ 但那是"计数型"的特权吗？

v13 造一个连续的状态臂：
  w ∈ R^P          参数，实数
  x_t = 最近 P 条的位向量
  预测 = 1 if w·x > 0 else 0
  更新 = w += lr · (真值 − 预测) · x
⇒ 每条经历都更新【全部】 P 个分量（这是与计数型的关键区别：
   计数型每条只动一格，连续型每条动全部）。

要看：
  ① 它能不能学到周期模式（gap = 0 的效果）
  ② 逐条 leave-one-out：有多少条经历能改变 probe 预测
     （对比 §二/§六 的计数型：0/400）
  ③ §六 那个"错步数可算"在它上面还成不成立

只为报数。解释归提想法的人。
"""
import random

N_PROBE = 40
PATTERNS = 20
PER_PHASE = (4, 8, 16, 36)
LRS = (0.05, 0.1, 0.5, 1.0)
NOISES = (0.0, 0.05, 0.10, 0.20)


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


def window(history, k):
    return history[-k:]


def train(history, p, lr, epochs=1):
    """w ∈ R^p；每条经历更新全部 p 个分量。"""
    k = p
    w = [0.0] * k
    for _ in range(epochs):
        for t in range(k, len(history)):
            x = window(history[:t], k)
            dot = sum(wi * xi for wi, xi in zip(w, x))
            pred = 1 if dot > 0 else 0
            err = history[t] - pred
            if err:
                for i in range(k):
                    w[i] += lr * err * x[i]
    return w


def predict(w, history, k):
    x = window(history, k)
    return 1 if sum(wi * xi for wi, xi in zip(w, x)) > 0 else 0


def probe_predictions(w, history, k, probe_truth):
    h = list(history)
    out = []
    for step in range(len(probe_truth)):
        v = predict(w, h, k)
        out.append(v)
        h.append(probe_truth[step])
    return out


def hits(pred, truth):
    return sum(1 for a, b in zip(pred, truth) if a == b)


def cell(p, per_phase, lr, noise, pat_seed):
    pattern = make_pattern(p, pat_seed)
    n_train = per_phase * p
    need = n_train + N_PROBE + 2
    obs, truth = world(need, pattern, seed=pat_seed * 31 + 7, noise=noise)
    hist = obs[:n_train]
    pt = truth[n_train:n_train + N_PROBE]
    assert len(pt) == N_PROBE
    w = train(hist, p, lr)
    return hits(probe_predictions(w, hist, p, pt), pt), w, hist, pt


def loo_count(p, per_phase, lr, noise, pat_seed):
    """逐条翻转：有多少条能改变 probe 预测。"""
    base_hits, w0, hist, pt = cell(p, per_phase, lr, noise, pat_seed)
    base_pred = probe_predictions(w0, hist, p, pt)
    n_change = 0
    max_dw = 0.0
    for i in range(len(hist)):
        h = hist[:i] + [1 - hist[i]] + hist[i + 1:]
        w = train(h, p, lr)
        pr = probe_predictions(w, h, p, pt)
        if pr != base_pred:
            n_change += 1
        dw = max(abs(a - b) for a, b in zip(w, w0))
        max_dw = max(max_dw, dw)
    return n_change, max_dw


def main():
    print("原型 v13：连续的状态臂（w ∈ R^P，每条经历更新全部 P 个分量）")
    print(f"probe {N_PROBE}；每格 {PATTERNS} 个 pattern；gap = 0；epochs = 1")
    print()

    # ① 效果：lr × noise
    for p in (5, 11):
        print(f"== P = {p} ==  每相位 8 条、无噪声时，各 lr 的效果（满分 {N_PROBE}）")
        for lr in LRS:
            vals = [cell(p, 8, lr, 0.0, s)[0] for s in range(PATTERNS)]
            print(f"   lr={lr:<5} min={min(vals):>3} max={max(vals):>3} "
                  f"中位={sorted(vals)[len(vals)//2]:>3}  满分率="
                  f"{sum(1 for v in vals if v == N_PROBE) / PATTERNS:.0%}")
        print()

    print("== 噪声（取该 P 下效果最好的 lr = 0.5）==")
    for p in (5, 11):
        print(f"   P = {p}")
        for per_phase in PER_PHASE:
            row = []
            for noise in NOISES:
                vals = [cell(p, per_phase, 0.5, noise, s)[0] for s in range(PATTERNS)]
                full = sum(1 for v in vals if v == N_PROBE) / PATTERNS
                row.append(f"{min(vals):>3}..{max(vals):<3}({full:.0%}满)")
            print(f"     每相位{per_phase:>3}  " + "  ".join(f"{c:>18}" for c in row))
        print()

    # ② 逐条 leave-one-out（这是与计数型对照的那一栏）
    print("== 逐条 leave-one-out：有多少条经历能改变 probe 预测 ==")
    print(f"   {'P':>3} {'每相位':>6} {'lr':>5} {'有影响的条数/总数':>22} {'max|Δw|':>10}")
    for p, per_phase, lr in ((5, 8, 0.5), (5, 36, 0.5), (11, 8, 0.5), (11, 36, 0.5)):
        n_ch, mdw = loo_count(p, per_phase, lr, 0.0, 0)
        print(f"   {p:>3} {per_phase:>6} {lr:>5} "
              f"{f'{n_ch} / {per_phase * p}':>22} {mdw:>10.4f}")
    print()
    print("   对照（§二 的计数型，P=5、每相位 80）：逐条翻转 0 / 400")
    print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
