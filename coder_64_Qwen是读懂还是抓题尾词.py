# -*- coding: utf-8 -*-
"""§C41：Qwen 96/96 是靠比较时间，还是靠题尾那个词？（纯 Python，零 GPU）

## 为什么有这一节

`zhiwei_78_cross_model/paired_readback.md` 里最诚实的一句：

  「一个仅依赖题尾词的规则就能满分：first / earlier 输出 09:10，
    last / later 输出 09:45。因此数据能区分两个检查点在各自模板下的行为，
    但没有区分 Qwen 是真正比较这次的时间，还是使用某种捷径。」

⇒ 而 Qwen 的 `decoded` 字段全是 `"09:10"` / `"09:45"` 这种纯时刻，没有门色。

⇒ 所以这里有一个可以直接算的问题：
   Qwen 输出的是否只由「ordinal」决定，而与「这个 case 的 gold_time 是什么」无关？

## 三个检查（全部用 paired_scores.jsonl，96 条）

① 分布：qwen 输出过的不同值有几个？
   若只有 {09:10, 09:45} ⇒ 它没在"读账本里的其他时刻"，只是在两个常数里选。

② 决定性：把每条的 (ordinal → qwen 输出) 列成表。
   若 ordinal 完全决定输出（同一 ordinal 永远同一个值）⇒ 题尾词够解释全部。

③ 对照 Mistral：mistral 那一栏包含门色与句子，看它同一 ordinal 下会不会变。

PRE-REG：
  若 ① 只有两个值 且 ② 同一 ordinal 100% 同一输出
    ⇒ 判【"题尾词规则"能解释全部 96 条；那个 96/96 不证明比较时间】
  若 ② 存在同一 ordinal 下不同输出
    ⇒ 判【它确实读了别的东西，不只是题尾词】
"""
import io
import json
import re
import sys
from collections import Counter, defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
P = r"d:\qcr\afterglow-memory\zhiwei_78_cross_model\paired_scores.jsonl"

rows = [json.loads(l) for l in open(P, encoding="utf-8") if l.strip()]
print("共 %d 条" % len(rows))

print()
print("== ① Qwen 输出的取值分布 ==")
c = Counter(r["qwen"]["decoded"].strip() for r in rows)
for v, n in c.most_common():
    print("  %-10r %d" % (v, n))
print("  ⇒ 不同取值数：%d" % len(c))

print()
print("== ② ordinal 是否完全决定 Qwen 输出 ==")
table = defaultdict(Counter)
for r in rows:
    table[r["ordinal"]][r["qwen"]["decoded"].strip()] += 1
for k in sorted(table):
    print("  %-8s -> %s" % (k, dict(table[k])))
pure = all(len(v) == 1 for v in table.values())
print("  ⇒ 每个 ordinal 只有一种输出：%s" % pure)

print()
print("== ② b  layout（正序/倒序）会不会影响 ==")
table2 = defaultdict(Counter)
for r in rows:
    table2[(r["layout"], r["ordinal"])][r["qwen"]["decoded"].strip()] += 1
for k in sorted(table2):
    print("  %-22s -> %s" % (str(k), dict(table2[k])))

print()
print("== ③ 对照：Mistral 在同一 ordinal 下会不会变 ==")
mt = defaultdict(Counter)
for r in rows:
    d = r["mistral"]["decoded"].strip()
    # 只抽时刻，看会不会变
    m = re.search(r"\b(\d\d:\d\d)\b", d)
    mt[r["ordinal"]][m.group(1) if m else "(无时刻)"] += 1
for k in sorted(mt):
    vals = dict(mt[k])
    print("  %-8s 不同时刻数 %d  %s" % (k, len(vals), vals))

print()
print("== ④ gold_time 与 ordinal 的关系 ==")
gt = defaultdict(Counter)
for r in rows:
    gt[r["ordinal"]][r["gold_time"]] += 1
for k in sorted(gt):
    print("  %-8s -> %s" % (k, dict(gt[k])))

print()
print("== ⑤ PRE-REG 判定 ==")
if len(c) <= 2 and pure:
    print("  ① 只有 %d 个取值，且 ② ordinal 完全决定输出" % len(c))
    print("  ⇒ 判【「题尾词规则」能解释全部 96 条；那个 96/96 不证明它在比较时间】")
else:
    print("  ⇒ 判【存在 ordinal 之外的影响，它有读别的东西】")
