"""原型 v12：把「最不利相位」从假设变成算术。

v11 的假设：阈值由最不利那个相位的偏置决定，所以曲线是平台+突跳。

但有个更硬的东西可以先验：

  状态臂在 gap=0 时，第 k 步用它自己的相位计数 counts[(n+k) % P]。
  ⇒ 若某相位的计数符号与 pattern 在该相位上的真值相反，
     那 probe 里所有落在该相位的步都错。
  ⇒ 所以：错步数 = Σ（翻符号的相位在 probe 里占的步数）
  ⇒ 这是一个【精确预测】，不涉及任何统计。

v12 逐 pattern 验：
  ① 预测错步数 == 实际错步数？（比例）
  ② 若不等于，差在哪里

若①处处成立 ⇒ 状态臂的准确率不是统计量，是可算量。
⇒ 那"最不利相位"就不是假设，而是这个算式的直接结果。

只为报数。解释归提想法的人。
"""
import random

N_PROBE = 40
PATTERNS = 20
PER_PHASE = (1, 2, 3, 4, 6, 8, 12, 16)
NOISES = (0.00, 0.02, 0.05, 0.10, 0.20, 0.30)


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


def step_counts(p, n_probe, n_train):
    """probe 里每个相位各占多少步。"""
    c = [0] * p
    for k in range(n_probe):
        c[(n_train + k) % p] += 1
    return c


def check_cell(p, per_phase, noise, pat_seed):
    pattern = make_pattern(p, pat_seed)
    n_train = per_phase * p
    need = n_train + N_PROBE + 2
    obs, truth = world(need, pattern, seed=pat_seed * 31 + 7, noise=noise)
    hist = obs[:n_train]

    counts = [0] * p
    for t, v in enumerate(hist):
        counts[t % p] += 1 if v == 1 else -1

    # 实际：逐 step 预测
    wrong_actual = 0
    for k in range(N_PROBE):
        phase = (n_train + k) % p
        pred = 1 if counts[phase] > 0 else 0
        if pred != truth[n_train + k]:
            wrong_actual += 1

    # 预测：翻符号的相位 × 该相位在 probe 里的步数
    per = step_counts(p, N_PROBE, n_train)
    flipped = []
    for ph in range(p):
        # pattern 在该相位上的"真值"由 world 的构造决定；用 truth 反推：
        # 取该相位在 probe 里第一次出现的真值
        true_at = None
        for k in range(N_PROBE):
            if (n_train + k) % p == ph:
                true_at = truth[n_train + k]
                break
        if true_at is None:
            continue
        want_positive = (true_at == 1)
        got_positive = (counts[ph] > 0)
        if want_positive != got_positive:
            flipped.append(ph)

    wrong_pred = sum(per[ph] for ph in flipped)
    return wrong_actual, wrong_pred, len(flipped), min(abs(c) for c in counts)


def main():
    print("原型 v12：把「最不利相位」从假设变成算术")
    print(f"probe {N_PROBE}；每格 {PATTERNS} 个 pattern；gap = 0")
    print()
    for p in (5, 11):
        print(f"== P = {p} ==")
        total = zero_diff = 0
        nonzero_cases = []
        for per_phase in PER_PHASE:
            for noise in NOISES:
                for s in range(PATTERNS):
                    a, pr, nf, margin = check_cell(p, per_phase, noise, s)
                    total += 1
                    if a == pr:
                        zero_diff += 1
                    else:
                        nonzero_cases.append((per_phase, noise, s, a, pr))
                    if pr > 0:
                        # 记录一个"翻符号"的样本
                        pass
        print(f"   逐 pattern 比对：{zero_diff} / {total} 预测错步数 == 实际错步数"
              f"   （{zero_diff / total:.1%}）")
        if nonzero_cases:
            print(f"   不一致的 {len(nonzero_cases)} 例（前 5）：")
            for c in nonzero_cases[:5]:
                print(f"      每相位={c[0]} noise={c[1]} pattern={c[2]} "
                      f"实际={c[3]} 预测={c[4]}")
        else:
            print("   ⇒ 一处不一致也没有：准确率是可算量，不是统计量")
        print()

    # 再补一张：翻 k 个相位 ⇒ 错多少步
    print("  补充：翻 k 个相位时，实际错步数（P=5 与 P=11 各举三例）")
    for p in (5, 11):
        print(f"   P = {p}")
        per = step_counts(p, N_PROBE, 0)
        print(f"     probe 里每相位步数（起点 0）：{per}")
        for k in range(1, min(p, 4) + 1):
            print(f"     翻 {k} 个相位 ⇒ 至少错 {sum(sorted(per)[:k])} 步"
                  f"（最少那几个相位） 到 {sum(sorted(per)[-k:])} 步（最多那几个）")
    print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
