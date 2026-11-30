"""原型 v23：w 到底长什么样？什么设定下它才不退化？

§十五 发现：标准设定（P=5、窗口=周期、lr=0.5、无噪声）下，
  训出来的 w 只有两个非零分量（±0.5），两次更新就 175/175。
⇒ 前面十四节的"窗口宽度"全是在这个退化 w 上量的。

v23 做两件事：
  ① 把 w 打出来（正式脚本，不再用临时文件）
  ② 换几样设定，看 w 什么时候不再退化：
       lr 变小 / 加噪声 / 窗口比周期短 / 世界不严格周期

每个设定报：非零分量数、∥w∥、|dot| 的不同取值个数、训练段正确率。

只为报数。解释归提想法的人。
"""
import random

P = 5
N_TRAIN = 180
LR0 = 0.5


def make_pattern(p, seed):
    rng = random.Random(seed)
    half = p // 2
    bits = [1] * half + [0] * (p - half)
    rng.shuffle(bits)
    return bits


def world_periodic(n, pattern, seed, noise=0.0):
    rng = random.Random(seed)
    p = len(pattern)
    obs, truth = [], []
    for t in range(n):
        v = pattern[t % p]
        truth.append(v)
        obs.append(1 - v if rng.random() < noise else v)
    return obs, truth


def world_two_periods(n, p1, p2, seed, switch=90, noise=0.0):
    """前 switch 条用 p1，之后用 p2。"""
    rng = random.Random(seed)
    obs, truth = [], []
    for t in range(n):
        if t < switch:
            v = p1[t % len(p1)]
        else:
            v = p2[(t - switch) % len(p2)]
        truth.append(v)
        obs.append(1 - v if rng.random() < noise else v)
    return obs, truth


def train(history, k, lr):
    """k = 窗口长度（可以不等於周期）。"""
    w = [0.0] * k
    upd = 0
    for t in range(k, len(history)):
        x = history[t - k:t]
        d = sum(w[i] * x[i] for i in range(k))
        err = history[t] - (1 if d > 0 else 0)
        if err:
            for i in range(k):
                w[i] += lr * err * x[i]
            upd += 1
    return w, upd


def accuracy(history, truth, k, w):
    ok = 0
    for t in range(k, len(history)):
        x = history[t - k:t]
        pred = 1 if sum(w[i] * x[i] for i in range(k)) > 0 else 0
        if pred == truth[t]:
            ok += 1
    return ok, len(history) - k


def dot_values(history, k, w):
    """训练段里所有 dot 的取值（去重后排序）。"""
    s = set()
    for t in range(k, len(history)):
        x = history[t - k:t]
        s.add(round(sum(w[i] * x[i] for i in range(k)), 6))
    return sorted(s)


def report(name, history, truth, k, lr):
    w, upd = train(history, k, lr)
    nz = sum(1 for v in w if v != 0.0)
    ok, tot = accuracy(history, truth, k, w)
    dv = dot_values(history, k, w)
    norm = sum(v * v for v in w) ** 0.5
    print(f"  {name}")
    print(f"     w = {[round(v, 3) for v in w]}")
    print(f"     非零分量 {nz}/{k}   ∥w∥={norm:.3f}   更新次数 {upd}   "
          f"正确率 {ok}/{tot}   |dot| 取值 {len(dv)} 种：{dv[:6]}"
          f"{' …' if len(dv) > 6 else ''}")
    print()


def main():
    pat = make_pattern(P, 0)
    pat2 = make_pattern(P, 1)
    obs, truth = world_periodic(N_TRAIN, pat, seed=7)
    print("原型 v23：w 到底长什么样？")
    print(f"基准：P={P}，{N_TRAIN} 条，pattern={pat}，窗口=周期，无噪声")
    print()

    print("== ① 基准（§一~§十五 的设定）==")
    report("lr=0.5，窗口=5，无噪声", obs[:N_TRAIN], truth[:N_TRAIN], 5, 0.5)
    report("lr=0.5，窗口=5，噪声 5%", *world_periodic(N_TRAIN, pat, seed=7, noise=0.05), 5, 0.5)
    report("lr=0.5，窗口=5，噪声 20%", *world_periodic(N_TRAIN, pat, seed=7, noise=0.20), 5, 0.5)

    print("== ② 换 lr ==")
    for lr in (0.5, 0.1, 0.01, 0.001):
        report(f"lr={lr}，窗口=5，无噪声", obs[:N_TRAIN], truth[:N_TRAIN], 5, lr)

    print("== ③ 窗口比周期短 ==")
    for k in (5, 4, 3, 2):
        report(f"窗口={k}（周期 5），lr=0.5，无噪声", obs[:N_TRAIN], truth[:N_TRAIN], k, 0.5)

    print("== ④ 世界不严格周期（前 90 条 pat0，之后 pat1）==")
    h2, t2 = world_two_periods(N_TRAIN, pat, pat2, seed=7)
    report(f"两段周期 pat0={pat} → pat1={pat2}，窗口=5，lr=0.5",
           h2, t2, 5, 0.5)

    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
