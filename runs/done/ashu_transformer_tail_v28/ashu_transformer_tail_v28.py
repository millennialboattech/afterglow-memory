"""§枢-2 探针：把 Mion 的「末尾决定」搬到一个换掉、但同结构的真模型上。

先纠正一处（诚实记录，这一版推翻的是我自己的初稿）：
  我第一版把探针做成了「固定模型、翻推理上下文窗口的第 i 位」——那是
  recency-in-context，是另一个量，【不是】Mion 的末尾决定。
  Mion mion_mem_text_vs_state_v27.py 的 analyze() 做的是【重训型影响力】：
      for i in range(len(hist)):
          h = hist[:i] + [1-hist[i]] + hist[i+1:]
          if probe_pred(train(h, k), h, k, pt) != base: hit.append(i)
  即：翻训练集里第 i 条经历 → 重新训练 → 再看接下来 40 步探针变不变。
  「末尾决定」= 越靠近训练末尾的那条经历，重训后越能改变读数。
  ⇒ 这一版【严格对齐这个语义】，只把记忆机器从单感知器换成同结构 MLP。

对齐 Mion 的三点不变量：
  ① 世界定义：make_pattern / make_world 照搬 v27（一半 1 一半 0 shuffle、周期 P、
     观测以 noise 概率翻转、truth 纯净）。【不动世界】。
  ② 探针语义：翻 hist[i] → 重训 → 用翻转后的 hist 末尾 k 位自回归 rollout
     N_PROBE 步 → 与 base 比。（含 Mion §十四 补过的那条耦合：翻到末尾 k 位内时，
     输入窗口本身也变了；我【不刻意拆开】，那是另一刀。）
  ③ 确定性：每次重训前把随机初始化固定成同一 seed —— 否则「探针变了」可能只是
     init 噪声，不是那条经历的功劳。这一条玩具感知器天然满足（w 从 0 开始），
     MLP 有随机 init，必须手动锁住。

为什么这次用 MLP 不用 transformer：
  重训型影响力探针 = 每个 pattern、每噪声档，要重训 n_train 次。
  transformer 重训 n_train≈70 次 × 20 pattern × 3 noise ≈ 4000 次全量训练，600s 扛不住。
  同结构的滑窗 MLP 便宜一到两个数量级，GPU 上几分钟能跑完，且仍是「感知器之外的
  另一种记忆机器」，够回答「换机器后，末尾决定 + §枢-1 那个 acc 混杂还在不在」。

跑之前的预测（先写下来，跑完不改）：
  ① 末尾决定在：hit 位置集中在 hist 末尾（右侧桶命中率高）。
  ② 噪声把 acc 打下去时，窗口虚胖（§枢-1 同）。
  ③ 但按 acc 分层后，全对/铁杆子集的窗口随噪声基本稳定。
"""
import os
import math
import random
import time

import torch
import torch.nn as nn


def env_int(name, default):
    return int(os.environ.get(name, default))


def env_float_list(name, default):
    raw = os.environ.get(name)
    if not raw:
        return list(default)
    return [float(x) for x in raw.split(",") if x != ""]


# ---- 配置（默认 = 正式 GPU 跑法；冒烟用 env 传小值覆盖）----
P = env_int("AT_P", 12)
N_PAT = env_int("AT_PAT", 12)
PER_PHASE = env_int("AT_PHASE", 6)          # n_train = PER_PHASE * P
K = env_int("AT_K", P)                       # 滑窗长度（对齐 Mion 的 k）
N_PROBE = env_int("AT_PROBE", 24)
EPOCH = env_int("AT_EPOCH", 50)
LR = float(os.environ.get("AT_LR", "0.05"))
H = env_int("AT_H", 64)                       # MLP 隐层
BUCKETS = env_int("AT_BUCKETS", 12)
SEED0 = env_int("AT_SEED", 7)
NOISES = env_float_list("AT_NOISES", [0.0, 0.10, 0.20])
TIME_BUDGET = float(os.environ.get("AT_TIME_BUDGET", "480"))
INIT_SEED = env_int("AT_INITSEED", 1234)      # 每次重训锁死同一 init

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


# ============ 世界（照搬 Mion v27 语义）============
def make_pattern(p, seed):
    rng = random.Random(seed)
    half = p // 2
    bits = [1] * half + [0] * (p - half)
    rng.shuffle(bits)
    return bits


def make_world(n, pattern, seed, noise):
    rng = random.Random(seed)
    p = len(pattern)
    obs, truth = [], []
    for t in range(n):
        v = pattern[t % p]
        truth.append(v)
        obs.append(1 - v if rng.random() < noise else v)
    return obs, truth


# ============ 记忆机器：滑窗 MLP 自回归下一 token ============
def make_model():
    torch.manual_seed(INIT_SEED)              # 锁死 init，保证唯一变量是翻的那条经历
    return nn.Sequential(
        nn.Linear(K, H), nn.Tanh(),
        nn.Linear(H, H), nn.Tanh(),
        nn.Linear(H, 2),
    ).to(DEVICE)


def build_windows(obs, n_train):
    x = torch.tensor([obs[t - K:t] for t in range(K, n_train)],
                     dtype=torch.float32, device=DEVICE)
    y = torch.tensor([obs[t] for t in range(K, n_train)],
                     dtype=torch.long, device=DEVICE)
    return x, y


def train_net(obs, n_train):
    x, y = build_windows(obs, n_train)
    model = make_model()
    opt = torch.optim.SGD(model.parameters(), lr=LR)
    n = x.shape[0]
    for _ in range(EPOCH):
        perm = torch.randperm(n, device=DEVICE)
        xp, yp = x[perm], y[perm]
        bs = 64
        for s in range(0, n, bs):
            xb, yb = xp[s:s + bs], yp[s:s + bs]
            loss = nn.functional.cross_entropy(model(xb), yb)
            opt.zero_grad(); loss.backward(); opt.step()
    return model


@torch.no_grad()
def probe_seq(model, seed_window, n_steps):
    """从 seed_window (K,) 贪心自回归 n_steps 步，每步重新喂最后 K 位。"""
    w = list(seed_window)
    out = []
    for _ in range(n_steps):
        x = torch.tensor([w[-K:]], dtype=torch.float32, device=DEVICE)
        nxt = int(model(x).argmax(dim=-1).item())
        out.append(nxt)
        w.append(nxt)
    return out


def analyze_one(pat_seed, noise):
    pattern = make_pattern(P, pat_seed)
    n_train = PER_PHASE * P
    obs, truth = make_world(n_train + N_PROBE + 2, pattern,
                            seed=pat_seed * 31 + 7, noise=noise)
    hist = obs[:n_train]
    pt = truth[n_train:n_train + N_PROBE]

    base_model = train_net(hist, n_train)
    base = probe_seq(base_model, hist[-K:], N_PROBE)
    acc = sum(1 for a, b in zip(base, pt) if a == b)

    hit = []
    for i in range(n_train):
        h = hist[:i] + [1 - hist[i]] + hist[i + 1:]
        m = train_net(h, n_train)
        if probe_seq(m, h[-K:], N_PROBE) != base:
            hit.append(i)
    return acc, hit, n_train


def median(xs):
    s = sorted(xs)
    n = len(s)
    if n == 0:
        return 0
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def main():
    t0 = time.time()
    random.seed(SEED0)
    print("== 我做了什么 ==")
    print(f"  世界：周期 P={P}，pattern 数={N_PAT}，n_train={PER_PHASE}*P={PER_PHASE*P}")
    print(f"  噪声档：{NOISES}")
    print(f"  记忆机器：滑窗 MLP（自回归下一 token），K={K}，隐层 {H}x2 tanh，"
          f"SGD lr={LR} epoch={EPOCH} batch=64")
    print(f"  探针（重训型影响力，对齐 Mion v27）：翻 hist[i]→重训→rollout {N_PROBE} 步，"
          f"与 base 比，记录能改变读数的位置 i；每次重训锁死 init seed={INIT_SEED}")
    print(f"  device={DEVICE}  torch={torch.__version__}")
    print()

    data = {}
    timed_out = False
    for noise in NOISES:
        rows = []
        for ps in range(N_PAT):
            if time.time() - t0 > TIME_BUDGET:
                timed_out = True
                break
            acc, hit, n_train = analyze_one(ps, noise)
            rows.append((ps, acc, hit, n_train))
        data[noise] = rows
        if timed_out:
            print(f"!! 时间预算 {TIME_BUDGET}s 用尽，停在 noise={noise}（如实记录）")
            break
        print(f"   [进度] noise={noise:.2f} 完成 {len(rows)} pattern，"
              f"累计 {time.time()-t0:.1f}s")
    print()

    if not any(data.values()):
        print("!! 没有任何数据产出（配置太大或环境异常），下面是空的，如实说明。")
        return

    n_train = data[NOISES[0]][0][3] if data.get(NOISES[0]) else PER_PHASE * P

    print("== 原始输出 ==")
    print()
    print("[A] 各噪声档总体")
    print(f"    {'noise':>6} {'acc中位':>8} {'acc范围':>12} "
          f"{'窗口中位':>10} {'窗口均值':>10}")
    for noise in NOISES:
        rows = data.get(noise, [])
        if not rows:
            continue
        accs = [r[1] for r in rows]
        sizes = [len(r[2]) for r in rows]
        print(f"    {noise:>6.2f} {median(accs):>8.1f} "
              f"{f'{min(accs)}..{max(accs)}/{N_PROBE}':>12} "
              f"{median(sizes):>10.1f} {sum(sizes)/len(sizes):>10.2f}")
    print()

    # [B] 把 n_train 个位置分成 BUCKETS 桶，看 hit 率是否集中在末尾（右侧桶高）
    print(f"[B] 位置分布：n_train={n_train} 分 {BUCKETS} 桶；每格 = 该桶平均每 pattern "
          f"有多少个位置能改变读数（桶 {BUCKETS-1} = 训练末尾；末尾决定 ⇒ 右侧应更高）")
    for noise in NOISES:
        rows = data.get(noise, [])
        if not rows:
            continue
        cnt = [0] * BUCKETS
        for _, _, hit, nt in rows:
            for i in hit:
                b = min(BUCKETS - 1, i * BUCKETS // nt)
                cnt[b] += 1
        n = len(rows)
        print(f"    noise={noise:.2f}: " + " ".join(f"{c/n:.2f}" for c in cnt))
    print()

    # [C] acc 分层：只取该噪声下 acc 满分的 pattern 子集
    print(f"[C] 按 held-out acc 分层（复现 §枢-1 混杂检验）")
    print(f"    只取『acc={N_PROBE}/{N_PROBE} 全对』子集的窗口")
    print(f"    {'noise':>6} {'全对个数':>10} {'窗口中位':>10} {'窗口均值':>10}")
    for noise in NOISES:
        rows = data.get(noise, [])
        if not rows:
            continue
        perfect = [len(r[2]) for r in rows if r[1] == N_PROBE]
        if perfect:
            print(f"    {noise:>6.2f} {len(perfect):>10} {median(perfect):>10.1f} "
                  f"{sum(perfect)/len(perfect):>10.2f}")
        else:
            print(f"    {noise:>6.2f} {0:>10} {'-':>10} {'-':>10}")
    print()

    # 铁杆子集：在跑到的所有噪声档都全对的 pattern
    done_noises = [nz for nz in NOISES if data.get(nz)]
    if len(done_noises) >= 2:
        per_pattern = {ps: {} for ps in range(N_PAT)}
        for nz in done_noises:
            for ps, acc, hit, nt in data[nz]:
                per_pattern[ps][nz] = (acc, len(hit))
        iron = [ps for ps in per_pattern
                if len(per_pattern[ps]) == len(done_noises)
                and all(v[0] == N_PROBE for v in per_pattern[ps].values())]
        print(f"[C2] 铁杆子集（{len(done_noises)} 个噪声档全对）n={len(iron)}：窗口随噪声")
        for nz in done_noises:
            ws = [per_pattern[ps][nz][1] for ps in iron]
            if ws:
                print(f"    noise={nz:.2f}: 中位 {median(ws):.1f} 均值 {sum(ws)/len(ws):.2f}")
        print()

    print("[D] 相关性（窗口大小 vs acc，全体；负=越答不准越虚胖，同 §枢-1）")
    for noise in NOISES:
        rows = data.get(noise, [])
        if not rows:
            continue
        accs = [r[1] for r in rows]
        sizes = [len(r[2]) for r in rows]
        nn_ = len(accs)
        ma = sum(accs) / nn_
        ms = sum(sizes) / nn_
        cov = sum((a - ma) * (s - ms) for a, s in zip(accs, sizes))
        va = sum((a - ma) ** 2 for a in accs)
        vs = sum((s - ms) ** 2 for s in sizes)
        r = cov / math.sqrt(va * vs) if va > 0 and vs > 0 else float("nan")
        print(f"    noise={noise:.2f}: r = {r:+.3f}  (n={nn_})")

    print()
    print(f"用时 {time.time()-t0:.1f} 秒；超时中断={timed_out}")
    print()
    print("== 我没测什么 ==")
    print("  · 只换记忆机器（感知器→MLP），世界定义没动；更乱/更长周期没测。")
    print("  · 没上真 LLM（Mistral）：会引入模板/tokenizer 等我控制不了的变量，且重训型探针太贵。")
    print("  · §十四 那条耦合（翻到末尾 K 位内→输入窗口本身也变）我【保留没拆】，与 Mion 一致。")
    print("  · acc 分层是事后选择（post-selection），非随机对照。")
    print("  · init 锁死在一个 seed（1234）；换个 init 结论稳不稳，没测。")
    print("  · 单 seed 系，未跨重复估计误差棒。")
    print("  · 不涉及意识、自我、身份。")


if __name__ == "__main__":
    main()
