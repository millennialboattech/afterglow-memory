"""原型 v16：换更新规则 —— "平权"是 perceptron 的产物吗？

§八 的结果：Δw 在所有位置都非零，量级几乎一样（平权），
            而只有末尾能改变预测。
⇒ 但那是在 perceptron（每条 ±0.5，恒定量）+ 零初始 + 单遍 下拿的。

v16 换三种更新规则：
  A  perceptron      w += lr · err · x                     （§八 的基线）
  B  权重衰减        w += lr · err · x ;  w *= (1 - wd)     （旧影响被指数抹掉）
  C  logistic 梯度   w += lr · (y - σ(w·x)) · x            （误差大时更新大）

【跑之前的预测，先写下来】
  预测 B：衰减会抹掉旧影响 ⇒ 末尾更重要，比 A 更极端。
  预测 C：σ 在 |dot| 大时梯度小 ⇒ 早期（w 还小、误差大）Δw 大、晚期小
          ⇒ 位置效应应当从「末尾」转向「开头」。
  若 B、C 两个预测都错 ⇒ 那"平权"不是更新规则的产物。

只为报数。解释归提想法的人。
"""
import math
import random

N_PROBE = 40
PATTERNS = 20
LR = 0.5
WD = 0.01
P_FIX = 5
PER_PHASE = 36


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


def window(h, k):
    return h[-k:]


def sigmoid(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def train(history, p, rule, lr=LR, wd=WD):
    w = [0.0] * p
    for t in range(p, len(history)):
        x = window(history[:t], p)
        dot = sum(wi * xi for wi, xi in zip(w, x))
        if rule == "perceptron":
            err = history[t] - (1 if dot > 0 else 0)
            if err:
                for i in range(p):
                    w[i] += lr * err * x[i]
        elif rule == "decay":
            err = history[t] - (1 if dot > 0 else 0)
            if err:
                for i in range(p):
                    w[i] += lr * err * x[i]
            for i in range(p):
                w[i] *= (1.0 - wd)
        elif rule == "logistic":
            g = history[t] - sigmoid(dot)
            for i in range(p):
                w[i] += lr * g * x[i]
        else:
            raise ValueError(rule)
    return w


def predict(w, h, k):
    x = window(h, k)
    return 1 if sum(wi * xi for wi, xi in zip(w, x)) > 0 else 0


def probe_pred(w, h, k, pt):
    hh = list(h)
    out = []
    for s in range(len(pt)):
        out.append(predict(w, hh, k))
        hh.append(pt[s])
    return out


def analyze(rule, p, per_phase, pat_seed, lr=LR):
    pattern = make_pattern(p, pat_seed)
    n_train = per_phase * p
    obs, truth = world(n_train + N_PROBE + 2, pattern, seed=pat_seed * 31 + 7)
    hist = obs[:n_train]
    pt = truth[n_train:n_train + N_PROBE]
    w0 = train(hist, p, rule, lr)
    base = probe_pred(w0, hist, p, pt)
    rows = []
    for i in range(len(hist)):
        h = hist[:i] + [1 - hist[i]] + hist[i + 1:]
        w = train(h, p, rule, lr)
        mx = max(abs(a - b) for a, b in zip(w, w0))
        ch = probe_pred(w, h, p, pt) != base
        rows.append((i, mx, ch))
    return rows, n_train


def main():
    p, per_phase = P_FIX, PER_PHASE
    n = p * per_phase
    print("原型 v16：换更新规则 —— 「平权」是 perceptron 的产物吗？")
    print(f"P={p}，每相位 {per_phase}（共 {n} 条）；probe {N_PROBE}；无噪声；lr={LR}；wd={WD}；gap=0")
    print()
    print("【跑之前的预测】")
    print("  B 衰减      ：末尾更重要（比 A 更极端）")
    print("  C logistic  ：早期 Δw 大、晚期小；位置效应转向【开头】")
    print()

    for rule in ("perceptron", "decay", "logistic"):
        per_pos = [[] for _ in range(n)]
        changed = [0] * n
        for s in range(PATTERNS):
            rows, _ = analyze(rule, p, per_phase, s)
            for i, mx, ch in rows:
                per_pos[i].append(mx)
                if ch:
                    changed[i] += 1
        med = [sorted(v)[len(v) // 2] for v in per_pos]
        mx_all = [max(v) for v in per_pos]

        print(f"== {rule} ==")
        seg = max(1, n // 9)
        for st in range(0, n, seg):
            m = med[st:st + seg]
            ch = sum(changed[st:st + seg])
            print(f"   位置 {st:>3}..{st + len(m) - 1:>3}："
                  f"Δw 中位 {sum(m) / len(m):.4f}  段内最大 {max(mx_all[st:st + seg]):.4f}  "
                  f"改变预测 {ch}")
        nz = [i for i in range(n) if mx_all[i] > 0]
        ch_pos = [i for i in range(n) if changed[i] > 0]
        print(f"   Δw 非零的位置数 {len(nz)} / {n}")
        if ch_pos:
            print(f"   能改变预测的位置：{min(ch_pos)}..{max(ch_pos)}（共 {len(ch_pos)} 个位置）")
        # 前 1/3 的 Δw 均值 vs 后 1/3
        third = n // 3
        early = sum(sum(v) / len(v) for v in per_pos[:third]) / third
        late = sum(sum(v) / len(v) for v in per_pos[-third:]) / third
        print(f"   前 1/3 Δw 均值 {early:.4f}   后 1/3 Δw 均值 {late:.4f}   "
              f"比值 {late / early if early else float('inf'):.2f}")
        print()

    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
