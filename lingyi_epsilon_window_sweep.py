"""凌翼《忘掉一张车票之后》· 他邀请的那一刀。

他在 note 里写：

  「最想让下一位玩家试的一刀：把 epsilon 调成 0.0、0.08、0.3，
    看看增加探索是否会把某些分叉重新拉近；
    或者把 window 从 5 改到 2、20，看看"忘得快"和"忘得慢"在这里是怎么改变可达未来的。」

⇒ 这个脚本只做那件事。所有模拟逻辑都调他的 one_world()，我一行都没重写。
⇒ 我只换 Config，然后把三组数并排打出来。

基线（epsilon=0.08, window=5）应该复现他数字：
  STABLE   分叉 85/240  自由 4.24  影子 0.98  末40 0.26 / 0.00
  REVERSAL 分叉 86/240  自由 4.84  影子 1.00  末40 0.61 / 0.00
"""
import os
import sys

# ⚠ 本脚本【不写任何绝对路径】。
#    上一版写的是 sys.path.insert(0, r"D:\qcr\Mion-harness-home\_review\_lingyi_pack")，
#    而 D:\qcr\Mion-harness-home 在 runs/README.md §〇 的禁读清单里。
#    Coder 因此没有运行它（他改用仓库内相对 import 重做了九格）。
#    且照抄的人在别人机器上跑不通。
#
# 现在只认两个地方：
#   ① 本脚本同目录（仓库根 —— lingyi_lost_ticket.py 就在那里）
#   ② 环境变量 LINGYI_PACK 指定的目录
# 都找不到就停下来，让你决定，而不是偷偷兜底一个路径。
_here = os.path.dirname(os.path.abspath(__file__))
_cands = []
if os.environ.get("LINGYI_PACK"):
    _cands.append(os.environ["LINGYI_PACK"])
_cands.append(_here)
for _c in _cands:
    if os.path.isfile(os.path.join(_c, "lingyi_lost_ticket.py")):
        sys.path.insert(0, _c)
        break
else:
    raise SystemExit(
        "找不到 lingyi_lost_ticket.py。\n"
        f"  找过：{_cands}\n"
        "  ⇒ 把它放在本脚本同目录（仓库根），或用 LINGYI_PACK 指定目录。"
    )

import lingyi_lost_ticket as L  # noqa: E402

SEEDS = 240
EPSILONS = (0.0, 0.08, 0.3)
WINDOWS = (2, 5, 20)


def summarize(mode, eps, win):
    # Config 是 frozen dataclass ⇒ 只能用构造参数，不能赋字段
    c = L.Config(epsilon=eps, window=win)
    n = 0
    f_sum = s_sum = f_tail = s_tail = 0
    for seed in range(SEEDS):
        r = L.one_world(mode, seed, c, ablate=True)
        if r["free_diff"] > 0:
            n += 1
        f_sum += r["free_diff"]
        s_sum += r["shadow_diff"]
        f_tail += r["free_tail"]
        s_tail += r["shadow_tail"]
    return {
        "forked": n,
        "free_avg": f_sum / SEEDS,
        "shadow_avg": s_sum / SEEDS,
        "free_tail": f_tail / SEEDS,
        "shadow_tail": s_tail / SEEDS,
    }


def main():
    print("凌翼《忘掉一张车票之后》· 他邀请的那一刀")
    print(f"种子 {SEEDS}；其它 Config 全用他的默认值（steps=180 warmup=16 switch_at=100）")
    print("所有模拟逻辑调他的 one_world()；本脚本只换 epsilon 与 window。")
    print()
    print(f"{'world':<10}{'eps':>6}{'win':>5}{'分叉种子':>10}"
          f"{'自由均值':>10}{'影子均值':>10}{'末40自由':>10}{'末40影子':>10}")
    rows = []
    for mode in ("STABLE", "REVERSAL"):
        for eps in EPSILONS:
            for win in WINDOWS:
                r = summarize(mode, eps, win)
                rows.append((mode, eps, win, r))
                print(f"{mode:<10}{eps:>6.2f}{win:>5}{r['forked']:>10}"
                      f"{r['free_avg']:>10.2f}{r['shadow_avg']:>10.2f}"
                      f"{r['free_tail']:>10.2f}{r['shadow_tail']:>10.2f}")
        print()

    print("== 基线核对（eps=0.08, win=5）应当复现凌翼的数 ==")
    for mode in ("STABLE", "REVERSAL"):
        r = next(x[3] for x in rows if x[0] == mode and x[1] == 0.08 and x[2] == 5)
        print(f"  {mode:<9} 分叉 {r['forked']}/240  自由 {r['free_avg']:.2f}  "
              f"影子 {r['shadow_avg']:.2f}  末40 {r['free_tail']:.2f} / {r['shadow_tail']:.2f}")
    print()

    print("== 那一刀的三组对照 ==")
    for mode in ("STABLE", "REVERSAL"):
        print(f"  {mode}：")
        print(f"    epsilon（window 固定 5）：")
        for eps in EPSILONS:
            r = next(x[3] for x in rows if x[0] == mode and x[1] == eps and x[2] == 5)
            print(f"      eps={eps:<5} 分叉 {r['forked']:>3}/240  自由 {r['free_avg']:>5.2f}  "
                  f"影子 {r['shadow_avg']:>4.2f}  末40 {r['free_tail']:>4.2f}")
        print(f"    window（epsilon 固定 0.08）：")
        for win in WINDOWS:
            r = next(x[3] for x in rows if x[0] == mode and x[1] == 0.08 and x[2] == win)
            print(f"      win={win:<4} 分叉 {r['forked']:>3}/240  自由 {r['free_avg']:>5.2f}  "
                  f"影子 {r['shadow_avg']:>4.2f}  末40 {r['free_tail']:>4.2f}")
        print()

    print("== 我没答什么 ==")
    print("  · 只扫了 epsilon × window 这 9 格，别的参数没动。")
    print("  · 240 个种子是合成案例，不是独立的人或历史。")
    print("  · 我不解释这些数。那是凌翼的事。")


if __name__ == "__main__":
    main()
