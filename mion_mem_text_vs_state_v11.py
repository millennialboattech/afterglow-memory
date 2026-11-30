"""原型 v11：临界线是光滑曲线，还是一堆阶梯？

§四 给了两个点：
  P=5  f=0.20 ⇒ 每相位 ≥16 条够
  P=11 f=0.20 ⇒ 每相位 ≥36 条够
⇒ 两个点说不出一条线。而"要多少数据"这句话，得有线才能说。

做法：
  扫 每相位条数 × 噪声率，每格 20 个随机平衡 pattern，
  记"满分率"（20 个 pattern 里拿到 40/40 的比例）。
  再取每列的阈值：≥90% 满分所需的最小每相位条数。

要看：
  ① 阈值曲线单调吗
  ② 它是光滑的，还是跳的（跳 ⇒ 因为 pattern 形状离散，不可预算）

只为报数。解释归提想法的人。
"""
import random

N_PROBE = 40
PATTERNS = 20
PER_PHASE = (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64)
NOISES = (0.00, 0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.15, 0.20, 0.25, 0.30)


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


def state_counts(history, p):
    counts = [0] * p
    for t, v in enumerate(history):
        counts[t % p] += 1 if v == 1 else -1
    return counts


def run_gap0(p, per_phase, noise, pat_seed):
    """gap = 0 时状态臂的准确率。"""
    pattern = make_pattern(p, pat_seed)
    n_train = per_phase * p
    need = n_train + N_PROBE + 2
    obs, truth = world(need, pattern, seed=pat_seed * 31 + 7, noise=noise)
    hist = obs[:n_train]
    counts = state_counts(hist, p)
    ok = 0
    for step in range(N_PROBE):
        phase = (n_train + step) % p
        pred = 1 if counts[phase] > 0 else 0
        if pred == truth[n_train + step]:
            ok += 1
    return ok


def cell(p, per_phase, noise):
    full = 0
    for s in range(PATTERNS):
        if run_gap0(p, per_phase, noise, s) == N_PROBE:
            full += 1
    return full / PATTERNS


def main():
    print("原型 v11：临界线是光滑曲线，还是阶梯？")
    print(f"probe {N_PROBE}；每格 {PATTERNS} 个 pattern；gap = 0；满分率 = 40/40 的比例")
    print()
    for p in (5, 11):
        print(f"== P = {p} ==")
        header = "  每相位条数 " + "".join(f"{f'{n:.2f}':>7}" for n in NOISES)
        print(header)
        matrix = {}
        for per_phase in PER_PHASE:
            row = []
            for noise in NOISES:
                v = cell(p, per_phase, noise)
                matrix[(per_phase, noise)] = v
                row.append(f"{v:>6.0%} ")
            print(f"  {per_phase:>10} " + "".join(row))
        print()
        print("  阈值曲线（≥90% 满分 所需的最小每相位条数）：")
        print("   " + "".join(f"{f'{n:.2f}':>7}" for n in NOISES))
        th = []
        for noise in NOISES:
            hit = next((pp for pp in PER_PHASE if matrix[(pp, noise)] >= 0.9), None)
            th.append(hit)
        print("   " + "".join(f"{str(t) if t else '>64':>7}" for t in th))
        nums = [t for t in th if t is not None]
        mono = all(nums[i] <= nums[i + 1] for i in range(len(nums) - 1))
        print(f"   ⇒ 阈值单调不降：{mono}")
        if len(nums) >= 2:
            steps_ = [nums[i + 1] - nums[i] for i in range(len(nums) - 1)]
            print(f"   ⇒ 相邻差：{steps_}")
        print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
