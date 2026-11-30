"""原型 v20：把「只更新一次时是 107 而不是 180」从观察变成算式。

§十二 观察：只更新一次时，能改变 probe 预测的条数 ≈ 107（不是 180）。

但看代码就发现一件事：
  批量更新时，整批里 w 一直是 0
  ⇒ pred 恒为 0 ⇒ err_t = history[t] − 0 = history[t]，与 w 无关
  ⇒ w = lr · Σ_t history[t] · x_t          ← 可以直接写出来

于是「翻转第 i 条会不会改变 probe 预测」也可以解析算：
  Δw = 解析地算出翻转前后的差
  判据：∃ step k，使 sign((w+Δw)·x_k) ≠ sign(w·x_k)

v20 逐条比对：
  解析算出的判据  vs  真跑 train_batch 的结果
  若一致 ⇒ 107 是可算量（像 §六 那次）。

只为报数。解释归提想法的人。
"""
import random

N_PROBE = 40
LR = 0.5
P_FIX = 5
PER_PHASE = 36
PATTERNS = 5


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


def analytic_w_single(history, p, lr=LR):
    """只更新一次（整批里 w=0）⇒ w = lr · Σ_t history[t] · x_t。"""
    w = [0.0] * p
    for t in range(p, len(history)):
        if history[t]:
            x = history[t - p:t]
            for j in range(p):
                w[j] += lr * x[j]
    return w


def train_batch_once(history, p, lr=LR):
    """真跑：等价于上面那个式子，但用累加器走一遍。"""
    w = [0.0] * p
    buf = [0.0] * p
    for t in range(p, len(history)):
        x = history[t - p:t]
        dot = sum(w[i] * x[i] for i in range(p))
        err = history[t] - (1 if dot > 0 else 0)
        if err:
            for i in range(p):
                buf[i] += err * x[i]
    for i in range(p):
        w[i] += lr * buf[i]
    return w


def probe_windows(hist, p, pt):
    """probe 每一步用的窗口（把预测值 append 进去之前先取窗口）。"""
    h = list(hist)
    wins = []
    for s in range(len(pt)):
        wins.append(h[-p:])
        h.append(pt[s])
    return wins


def predict_dot(w, x):
    return sum(a * b for a, b in zip(w, x))


def changed_analytic(w, w_new, wins0, wins1):
    """⚠ 两个渠道都要算：
       ① w 变了（训练）
       ② probe 的【输入窗口】也变了（当被翻转的那条落在最近 P 条内）"""
    for x0, x1 in zip(wins0, wins1):
        a = predict_dot(w, x0)
        b = predict_dot(w_new, x1)
        if (a > 0) != (b > 0):
            return True
    return False


def changed_simulated(hist, p, pt, i):
    h = hist[:i] + [1 - hist[i]] + hist[i + 1:]
    w0 = train_batch_once(hist, p)
    w1 = train_batch_once(h, p)
    wins0 = probe_windows(hist, p, pt)
    wins1 = probe_windows(h, p, pt)
    for xa, xb in zip(wins0, wins1):
        if (predict_dot(w0, xa) > 0) != (predict_dot(w1, xb) > 0):
            return True
    return False


def main():
    p, per_phase = P_FIX, PER_PHASE
    n = p * per_phase
    print("原型 v20：只更新一次时的 107，是可算量吗？")
    print(f"P={p}，共 {n} 条；probe {N_PROBE}；无噪声；lr={LR}；每档 {PATTERNS} 个 pattern")
    print()
    print(f"   {'pattern':>8} {'解析判为能改变':>16} {'真跑判为能改变':>16} {'逐条一致':>10}")
    total = same = 0
    for s in range(PATTERNS):
        pattern = make_pattern(p, s)
        obs, truth = world(n + N_PROBE + 2, pattern, seed=s * 31 + 7)
        hist = obs[:n]
        pt = truth[n:n + N_PROBE]
        w = analytic_w_single(hist, p)
        ws = train_batch_once(hist, p)
        ok_w = all(abs(a - b) < 1e-12 for a, b in zip(w, ws))
        wins = probe_windows(hist, p, pt)

        ana_cnt = 0
        sim_cnt = 0
        agree = 0
        for i in range(n):
            h = hist[:i] + [1 - hist[i]] + hist[i + 1:]
            w_new = analytic_w_single(h, p)
            wins1 = probe_windows(h, p, pt)
            a_ch = changed_analytic(w, w_new, wins, wins1)
            s_ch = changed_simulated(hist, p, pt, i)
            ana_cnt += a_ch
            sim_cnt += s_ch
            agree += (a_ch == s_ch)
        total += n
        same += agree
        print(f"   {s:>8} {ana_cnt:>16} {sim_cnt:>16} {f'{agree}/{n}':>10}"
              f"   {'解析式==真跑' if ok_w else '⚠ 解析式不等'}")
    print()
    print(f"   逐条一致合计：{same} / {total}  （{same / total:.1%}）")
    print()
    print("   —— 各 pattern 的「能改变」条数 ——")
    for s in range(PATTERNS):
        pattern = make_pattern(p, s)
        obs, truth = world(n + N_PROBE + 2, pattern, seed=s * 31 + 7)
        hist = obs[:n]
        pt = truth[n:n + N_PROBE]
        w = analytic_w_single(hist, p)
        wins = probe_windows(hist, p, pt)
        cnt = 0
        for i in range(n):
            h = hist[:i] + [1 - hist[i]] + hist[i + 1:]
            w_new = analytic_w_single(h, p)
            wins1 = probe_windows(h, p, pt)
            if changed_analytic(w, w_new, wins, wins1):
                cnt += 1
        print(f"   pattern {s}：{cnt} / {n}    pattern={pattern}")
    print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
