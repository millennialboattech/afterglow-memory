"""原型 v18：批量更新 —— 「末尾决定」是不是【更新边界】的性质？

§七 / §九 / §十 都在"逐条在线更新"这一族里。
⇒ 所以"末尾决定"可能只是"最后一次更新之后"这个更基本的东西的特例。

v18 换族：攒 B 条再更新一次。
  B = 1  ⇒ 在线（应该复现 §七 的 9 个位置）
  B 增大 ⇒ 更新次数减少，每个更新覆盖更多事件
  B = 180 ⇒ 只更新一次（末尾 flush）

【跑之前的预测，先写下来】
  窗口宽度随 B 单调不减；
  且 B 大到装下全部时，窗口变成【全部】。
  ⇒ 若成立，「末尾决定」= 【最后一个更新边界之后】，B=1 只是特例。

只为报数。解释归提想法的人。
"""
import random

N_PROBE = 40
PATTERNS = 20
LR = 0.5
P_FIX = 5
PER_PHASE = 36
BATCHES = (1, 4, 8, 16, 32, 64, 180)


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


def train_batch(history, p, B, lr=LR):
    w = [0.0] * p
    buf = [0.0] * p
    cnt = 0
    n_updates = 0
    for t in range(p, len(history)):
        x = window(history[:t], p)
        dot = sum(w[i] * x[i] for i in range(p))
        err = history[t] - (1 if dot > 0 else 0)
        if err:
            for i in range(p):
                buf[i] += err * x[i]
        cnt += 1
        if cnt >= B:
            for i in range(p):
                w[i] += lr * buf[i]
            buf = [0.0] * p
            cnt = 0
            n_updates += 1
    if cnt:
        for i in range(p):
            w[i] += lr * buf[i]
        n_updates += 1
    return w, n_updates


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


def analyze(B, p, per_phase, pat_seed):
    pattern = make_pattern(p, pat_seed)
    n_train = per_phase * p
    obs, truth = world(n_train + N_PROBE + 2, pattern, seed=pat_seed * 31 + 7)
    hist = obs[:n_train]
    pt = truth[n_train:n_train + N_PROBE]
    w0, nu = train_batch(hist, p, B)
    base = probe_pred(w0, hist, p, pt)
    hit = []
    for i in range(len(hist)):
        h = hist[:i] + [1 - hist[i]] + hist[i + 1:]
        w, _ = train_batch(h, p, B)
        if probe_pred(w, h, p, pt) != base:
            hit.append(i)
    return hit, n_train, nu


def main():
    p, per_phase = P_FIX, PER_PHASE
    n = p * per_phase
    print("原型 v18：批量更新 —— 「末尾决定」是不是【更新边界】的性质？")
    print(f"P={p}，每相位 {per_phase}（共 {n} 条）；probe {N_PROBE}；无噪声；lr={LR}；gap=0")
    print()
    print("【跑之前的预测】窗口宽度随 B 单调不减；B 装下全部时窗口变成全部。")
    print()
    print(f"   {'B':>5} {'更新次数':>8} {'能改变预测的位置':>20} {'位置数':>7} "
          f"{'最早位置':>10} {'末尾距离':>10}")
    for B in BATCHES:
        pos = set()
        nu_all = []
        for s in range(PATTERNS):
            hit, n_train, nu = analyze(B, p, per_phase, s)
            pos.update(hit)
            nu_all.append(nu)
        pos = sorted(pos)
        if pos:
            from_end = n - 1 - max(pos)
            print(f"   {B:>5} {int(sum(nu_all) / len(nu_all)):>8} "
                  f"{f'{min(pos)}..{max(pos)}':>20} {len(pos):>7} "
                  f"{min(pos):>10} {from_end:>10}")
        else:
            print(f"   {B:>5} {int(sum(nu_all) / len(nu_all)):>8} {'（无）':>20} "
                  f"{0:>7} {'-':>10} {'-':>10}")
    print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
