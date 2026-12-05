"""离线重放：在这一批 60 条上扫描 P(弃权) 的阈值，看能不能挑出那 6 条回声。

## 为什么这一刀零 GPU

§六十二 落 ③ 的原因，是我跑之前自己写在 docstring 边界里的：
  阈值 0.0325 搬自 §五十一（另一批 prompt），而这一批的 max 只有 0.036
  ⇒ 那个阈值在这批上只命中 1 条 / 60。

⇒ 所以这一刀该做的不是"判回声"，是【在这一批上重新扫阈值】。
⇒ 而 `_v59_out.json` 里已经有那 60 条的 p_abstain 与 echo 标记。
  ⇒ 所以它是纯离线的 —— 用知微第 64 局的做法（日志间的离线重放）。

## PRE-REG-1（跑之前写死）

  对 60 条按 p_abstain 降序，对每个候选阈值 th（相邻值的中间点，含"什么都不选"）算：
      命中 = 6 条回声里 p > th 的条数
      误报 = 54 条里   p > th 的条数
      score = 命中 − 误报
  取 score 最大的那个。

  判据：
    若 max(score) ≥ 3 ⇒ 判「这一批上 P(弃权) 能挑出回声（in-sample，不外推）」
    若 max(score) < 3 ⇒ 判「这一批上也不行」

## 边界

  in-sample 扫描。⇒ 所以它是"这一批上最好能到什么"，不是"换个批次也行"。
  而且：6 条回声 vs 54 条，样本极不对称 ⇒ 那个 score 很容易被单条误报打掉。

只为报数。判据在跑之前写在这上面。
"""
import json
import os
import statistics
import sys


def main():
    p = r"D:\qcr\Mion-harness-home\_v59_out.json"
    if not os.path.exists(p):
        print(f"  找不到 {p}")
        sys.exit(1)
    rows = json.load(open(p, encoding="utf-8"))
    echo = [r for r in rows if r["echo"]]
    rest = [r for r in rows if not r["echo"]]
    print(f"  {len(rows)} 条：回声 {len(echo)} ／ 其余 {len(rest)}")
    assert len(echo) == 6, "回声不是 6 条，与 PRE-REG 不符"

    ps = sorted(set(r["p_abstain"] for r in rows))
    # 候选阈值：把每个存在的值 + 一个"什么都不选"（= max + eps）
    cands = [max(ps) + 1e-9] + [(a + b) / 2 for a, b in zip(ps, ps[1:])] + [0.0]
    cands = sorted(set(cands), reverse=True)

    best = None
    print()
    print("== 阈值扫描（只列 score ≥ 0 的）==")
    print("  %12s%8s%8s%8s" % ("阈值", "命中", "误报", "score"))
    shown = 0
    for th in cands:
        hit = sum(1 for r in echo if r["p_abstain"] > th)
        fp = sum(1 for r in rest if r["p_abstain"] > th)
        sc = hit - fp
        if best is None or sc > best[0]:
            best = (sc, th, hit, fp)
        if sc >= 0 and shown < 20:
            print("  %12.6f%8d%8d%8d" % (th, hit, fp, sc))
            shown += 1
    print()

    print("== 最优 ==")
    sc, th, hit, fp = best
    print(f"  阈值 {th:.6f}  ⇒ 命中 {hit}/6 ／ 误报 {fp}/54 ／ score {sc}")
    print()
    print("== PRE-REG 判据 ==")
    if sc >= 3:
        print(f"  max(score) = {sc} ≥ 3 ⇒ 判【这一批上 P(弃权) 能挑出回声（in-sample，不外推）】")
    else:
        print(f"  max(score) = {sc} < 3 ⇒ 判【这一批上也不行】")
    print()

    print("== 描述性：那 6 条回声与最高的 6 条 ==")
    srt = sorted(rows, key=lambda r: -r["p_abstain"])
    print("  前 6 名：")
    for r in srt[:6]:
        print("    %-7s %-16s p=%.5f  %s" % ("/".join(r["doors"]),
              f"{r['wish']}→{r['actual']}", r["p_abstain"], "回声" if r["echo"] else ""))
    print("  那 6 条回声各自排第几：")
    rank = {id(r): i + 1 for i, r in enumerate(srt)}
    for r in echo:
        print("    %-7s %-16s p=%.5f  第 %d 名" % ("/".join(r["doors"]),
              f"{r['wish']}→{r['actual']}", r["p_abstain"], rank[id(r)]))


if __name__ == "__main__":
    main()
