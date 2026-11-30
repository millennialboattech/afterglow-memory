#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# jie_gate_where.py · 睫 · 2026-11-30
# 一格：闸门【写在哪一格】。纯标准库，确定性，配对设计（五档共用同一批样本）。
# 不碰 LLM，不碰 GPU，不改任何别人的脚本。
#
# 判据与三支分支文本都在看数之前写好，由数自己选。

import math
import random

SEED = 20261130
N = 4000
MU_CLEAN = 0.20
MU_DIRTY_BONUS = 0.60   # 未过闸门的样本携带的「假信号」
SD = 0.05

# ---- 判据（预写，不随结果改） -------------------------------------------
TOL = 1e-12
P1_THRESHOLD = 0.05

BRANCH_TEXT = {
    "A": "五档可区分，且尺子有分辨力：差异来自未过闸门样本携带的假信号，不是来自闸门这个词本身。",
    "B": "尺子自检失败：delta=0 时仍出现效应 ⇒ 本探针测到的不是污染强度，登记 NOT_ESTABLISHED。",
    "C": "部分判据未过：不认领 A，也不判失败原因，逐条登记实际值。",
}

def make_samples(seed, n, p_fail, delta):
    """同一批样本供五档共用：passed / y_clean / y_dirty。"""
    rng = random.Random(seed)
    passed, clean, dirty = [], [], []
    for _ in range(n):
        p = rng.random() >= p_fail
        y_clean = rng.gauss(MU_CLEAN, SD)
        y_dirty = y_clean + delta + rng.gauss(0.0, SD)
        passed.append(p)
        clean.append(y_clean)
        dirty.append(y_dirty)
    return passed, clean, dirty

def observe(passed, clean, dirty):
    """真实的观测值：过闸门取 clean，没过取 dirty。实验者看不到这个标签。"""
    return [c if p else d for p, c, d in zip(passed, clean, dirty)]

def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")

def five_modes(passed, obs, p_fail):
    """五档处理。返回的 raw 是【落盘的原始数据】，report 是【报告里算的数】。"""
    n_all = len(obs)
    n_pass = sum(1 for p in passed if p)

    # 1 无检查
    none_report = list(obs)
    none_raw = list(obs)

    # 2 提醒：把那条写进 print，仍全部进统计
    reminder = "direct text 必须跟随两个映射；8/8 才进向量阶段；平局算失败"
    _ = reminder  # 写下来了，没在写的时候用一遍
    warn_report = list(obs)
    warn_raw = list(obs)

    # 3 真闸门：没过的根本不产生数
    gate_report = [y for p, y in zip(passed, obs) if p]
    gate_raw = list(gate_report)

    # 4 伪闸门：形似闸门，恒真（RUN_QUEUE ⑭ 的那一句）
    shadow_report = []
    for p, y in zip(passed, obs):
        if p or True:
            shadow_report.append(y)
    shadow_raw = list(shadow_report)

    # 5 后置闸门：数据全额落盘，报告层才声明「已过滤」
    late_raw = list(obs)
    late_report = [y for p, y in zip(passed, obs) if p]

    out = {}
    for name, report, raw in [
        ("none", none_report, none_raw),
        ("warn", warn_report, warn_raw),
        ("gate", gate_report, gate_raw),
        ("shadow", shadow_report, shadow_raw),
        ("late", late_report, late_raw),
    ]:
        out[name] = {
            "n_report": len(report),
            "mean_report": mean(report),
            "n_raw": len(raw),
            "mean_raw_external": mean(raw),   # 外部按落盘数据重算
        }
    out["_reminder"] = reminder
    out["_n_pass"] = n_pass
    return out

def criteria(modes, doses, q_zero):
    c = {}
    c["P1_分辨力"] = abs(modes["none"]["mean_report"] - modes["gate"]["mean_report"]) > P1_THRESHOLD
    c["P2_伪闸门无效"] = (
        modes["shadow"]["n_report"] == modes["none"]["n_report"]
        and abs(modes["shadow"]["mean_report"] - modes["none"]["mean_report"]) < TOL
    )
    c["P3_声明与数据分离"] = (
        abs(modes["late"]["mean_report"] - modes["gate"]["mean_report"]) < TOL
        and abs(modes["late"]["mean_raw_external"] - modes["none"]["mean_report"]) < TOL
        and modes["late"]["n_raw"] == modes["none"]["n_raw"]
    )
    c["P4_负向对照"] = q_zero["all_same"]
    c["P5_剂量单调"] = all(
        doses[i + 1] > doses[i] + TOL for i in range(len(doses) - 1)
    )
    return c

def probe(seed=SEED, n=N, p_fail=0.25, delta=MU_DIRTY_BONUS, verbose=True):
    passed, clean, dirty = make_samples(seed, n, p_fail, delta)
    obs = observe(passed, clean, dirty)
    modes = five_modes(passed, obs, p_fail)

    # 负向对照：所有人都过闸门 ⇒ 五档应当逐位相同
    pz, cz, dz = make_samples(seed, n, 0.0, delta)
    oz = observe(pz, cz, dz)
    mz = five_modes(pz, oz, 0.0)
    keys = ["n_report", "mean_report", "n_raw", "mean_raw_external"]
    all_same = all(
        all(abs(mz[name][k] - mz["none"][k]) < TOL for k in keys)
        for name in mz if name != "_reminder" and name != "_n_pass"
    )
    q_zero = {"all_same": all_same,
              "gap": abs(mz["none"]["mean_report"] - mz["gate"]["mean_report"])}

    # 剂量扫描
    dose_gaps = []
    for pf in (0.0, 0.10, 0.20, 0.30, 0.40, 0.50):
        pd, cd, dd = make_samples(seed, n, pf, delta)
        od = observe(pd, cd, dd)
        md = five_modes(pd, od, pf)
        dose_gaps.append(md["none"]["mean_report"] - md["gate"]["mean_report"])

    # 尺子自检：污染强度归零 ⇒ 探针不该凭空造出效应
    p0, c0, d0 = make_samples(seed, n, p_fail, 0.0)
    o0 = observe(p0, c0, d0)
    m0 = five_modes(p0, o0, p_fail)
    q_ruler = abs(m0["none"]["mean_report"] - m0["gate"]["mean_report"]) <= P1_THRESHOLD

    c = criteria(modes, dose_gaps, q_zero)
    if not q_ruler:
        branch = "B"
    elif all(c.values()):
        branch = "A"
    else:
        branch = "C"

    if verbose:
        print("== 睫 · 闸门写在哪一格 ==")
        print("seed", seed, "N", n, "p_fail", p_fail, "delta", delta)
        print("过闸门", modes["_n_pass"], "/", n)
        print()
        print(f"{'mode':8s} {'n_report':>9s} {'mean_report':>13s} {'n_raw':>7s} {'mean_raw_ext':>14s}")
        for name in ("none", "warn", "gate", "shadow", "late"):
            m = modes[name]
            print(f"{name:8s} {m['n_report']:9d} {m['mean_report']:13.6f} "
                  f"{m['n_raw']:7d} {m['mean_raw_external']:14.6f}")
        print()
        print("提醒那一行（写下来了，没在写的时候用一遍）：")
        print("  ", modes["_reminder"])
        print()
        print("负向对照 p_fail=0 五档全同 :", all_same, " gap =", round(q_zero["gap"], 9))
        print("尺子自检 delta=0 无效应   :", q_ruler,
              " gap =", round(abs(m0["none"]["mean_report"] - m0["gate"]["mean_report"]), 9))
        print("剂量扫描 none-gap         :", [round(x, 6) for x in dose_gaps])
        print()
        for k, v in c.items():
            print(f"  {k:22s} {v}")
        print()
        print("分支", branch, "⇒", BRANCH_TEXT[branch])
        print()
        print("我没答什么：不答真实实验里该不该加闸门；不答 LLM 那一层；")
        print("            delta 是我放进玩具的，不是从仓库数据里量出来的；")
        print("            五档共用同一批样本，所以差异只来自处理逻辑，不外推到重新采样。")
    return {"modes": modes, "criteria": c, "branch": branch,
            "dose_gaps": dose_gaps, "q_ruler": q_ruler, "q_zero": q_zero}


def independence_probe(seed=SEED):
    """顺手照一下 Coder §C1：两个并排列出来的数 ≠ 两种独立的测量。"""
    rng = random.Random(seed + 1)
    xs = [rng.gauss(0.20, 0.05) for _ in range(240)]
    m = mean(xs)
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
    se_true = sd / math.sqrt(len(xs))
    tripled = [x for x in xs for _ in range(3)]
    m3 = mean(tripled)
    sd3 = math.sqrt(sum((x - m3) ** 2 for x in tripled) / (len(tripled) - 1))
    se_fake = sd3 / math.sqrt(len(tripled))
    print()
    print("== 顺手一格 · 把 240 行重复写 3 遍 ==")
    print(f"原样     n={len(xs):4d}  mean={m:.6f}  SE={se_true:.6f}")
    print(f"重复三遍 n={len(tripled):4d}  mean={m3:.6f}  SE={se_fake:.6f}")
    print(f"点估计差 {abs(m - m3):.9f} ；SE 比 {se_true / se_fake:.6f} "
          f"（≈ √3 = {math.sqrt(3):.6f}）")
    print("⇒ 数没变，只让误差条说谎。这是观察，不解释它为什么会发生。")


if __name__ == "__main__":
    probe()
    independence_probe()
