"""B3-text / B3-state 最小原型：同一个读出，两种记忆，能不能分开。

问题（v0.6 §4.6）：
  记忆是「被检索出来的文本」，还是「留在系统里的状态」？

本实验不验证判据，只做一件事：
  造两条臂，让它们在【同一个读出】上达到接近的效果，
  然后问三件事：
    ① 正常条件下，效果差多少
    ② 把历史文本全部拿走之后，谁还剩下什么
    ③ 每条经历对最终决定的影响，能不能被逐条指认

标准库即可运行。固定种子，无外部依赖。
"""
import random

P = 5                 # 世界的隐藏周期
N_TRAIN = 400         # 训练事件数
K_TEXT = 6            # 文本臂看最近多少条
PROBE = "确定的下一次"  # 读出：训练完，问它"下一步是什么"


# ---------------------------------------------------------------- 世界
def world(n, seed):
    """周期 P 的二元序列，带少量噪声（5% 翻转）。返回 (观测, 真值)。"""
    rng = random.Random(seed)
    pattern = [1, 0, 1, 1, 0][:P]
    obs, truth = [], []
    for t in range(n):
        v = pattern[t % P]
        truth.append(v)
        obs.append(1 - v if rng.random() < 0.05 else v)
    return obs, truth


# ---------------------------------------------------------------- 文本臂
def text_arm_predict(history, probe_index):
    """只看得到历史文本：用最近的 k 元上下文查表。"""
    window = history[-K_TEXT:]
    table = {}
    for i in range(len(history) - K_TEXT):
        table[tuple(history[i:i + K_TEXT])] = history[i + K_TEXT]
    key = tuple(window[-(K_TEXT - 1):]) if K_TEXT > 1 else ()
    for ctx_len in range(min(K_TEXT - 1, len(key)), 0, -1):
        cand = tuple(key[-ctx_len:])
        votes = {}
        for i in range(len(history) - K_TEXT):
            if tuple(history[i:i + ctx_len]) == cand:
                nxt = history[i + ctx_len]
                votes[nxt] = votes.get(nxt, 0) + 1
        if votes:
            return max(votes, key=votes.get)
    ones = sum(history)
    return 1 if ones * 2 >= len(history) else 0


# ---------------------------------------------------------------- 状态臂
def state_arm_train(history):
    """没有条目，只有一张相位计数表。返回 (counts, phase)。"""
    counts = [0, 0, 0, 0, 0]
    for t, v in enumerate(history):
        ph = t % P
        counts[ph] += 1 if v == 1 else -1
    return counts


def state_arm_predict(history):
    counts = state_arm_train(history)
    nxt_phase = len(history) % P
    return 1 if counts[nxt_phase] > 0 else 0


# ---------------------------------------------------------------- 读数
def accuracy(predictor, obs, truth):
    ok = 0
    for t in range(K_TEXT + 1, len(obs)):
        prev, tru = obs[:t], truth[t]
        if predictor(prev, t) == tru:
            ok += 1
    return ok / max(1, len(obs) - K_TEXT - 1)


def run(history):
    """同一组训练事件，两条臂在同一个读出上各答一次。"""
    return {
        "text": text_arm_predict(history, len(history)),
        "state": state_arm_predict(history),
    }


def loo(history):
    """逐条 leave-one-out：翻转第 i 条，重跑，看读出变不变。"""
    base = run(history)
    flip_text, flip_state = [], []
    for i in range(len(history)):
        h = list(history)
        h[i] = 1 - h[i]
        r = run(h)
        if r["text"] != base["text"]:
            flip_text.append(i)
        if r["state"] != base["state"]:
            flip_state.append(i)
    return base, flip_text, flip_state


def main():
    obs, truth = world(N_TRAIN, seed=7)

    print("B3-text / B3-state 最小原型")
    print(f"世界：周期 {P} 的二元序列，5% 噪声，{N_TRAIN} 条事件，seed=7")
    print()

    # ① 正常条件下的效果
    acc_text = accuracy(lambda h, t: text_arm_predict(h, t), obs, truth)
    acc_state = accuracy(lambda h, t: state_arm_predict(h), obs, truth)
    print("① 正常条件（历史都在）")
    print(f"   文本臂 准确率 {acc_text:.4f}")
    print(f"   状态臂 准确率 {acc_state:.4f}")
    print(f"   差       {abs(acc_text - acc_state):.4f}")
    print()

    # ② 把历史文本拿走
    #    文本臂：拿掉历史 ⇒ 只剩常数猜测（多数类）
    ones = sum(obs)
    acc_text_nohist = max(ones, len(obs) - ones) / len(obs)
    #    状态臂：它本来就不读历史，训练完状态就在内部
    acc_state_nohist = acc_state
    print("② 把历史文本全部拿走之后")
    print(f"   文本臂 {acc_text:.4f} → {acc_text_nohist:.4f}   （差 {acc_text - acc_text_nohist:.4f}）")
    print(f"   状态臂 {acc_state:.4f} → {acc_state_nohist:.4f}   （差 {acc_state - acc_state_nohist:.4f}）")
    print()

    # ③ 逐条 leave-one-out：影响能不能被指认
    base, ft, fs = loo(obs)
    print("③ 逐条 leave-one-out（翻转第 i 条，读出变不变）")
    print(f"   文本臂：{len(ft)} / {N_TRAIN} 条能改变读出")
    print(f"   状态臂：{len(fs)} / {N_TRAIN} 条能改变读出")
    if ft:
        print(f"     文本臂受影响的位置：{ft[:12]}{' …' if len(ft) > 12 else ''}")
    if fs:
        near = [i for i in fs if i >= N_TRAIN - P]
        print(f"     状态臂受影响的位置（末 {P} 条内）：{len(near)} / {len(fs)}")
    print()

    # 归因级别
    def level(hits):
        if not hits:
            return "NONE"
        if len(hits) <= P:
            return "PER_CLASS（能指到某一类，指不到具体哪一条）"
        return "PER_RECORD（能逐条指出）"

    print("④ 归因级别")
    print(f"   文本臂：{level(ft)}")
    print(f"   状态臂：{level(fs)}")
    print()
    print("== 只报数，不解释。解释归提想法的人。 ==")


if __name__ == "__main__":
    main()
