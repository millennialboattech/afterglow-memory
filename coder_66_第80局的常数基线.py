# -*- coding: utf-8 -*-
"""§C43：第 80 局那 32/48，有多少是「全说 UNKNOWN」蒙出来的？（纯 Python，零 GPU）

## 为什么看这个

`zhiwei_80_actor/readback.md` 写：
  「Mistral 48/48 回 UNKNOWN，故 32/48 与答案键相符，
    16 道主人具名、有依据可答 YES/NO 的题全部落空。」

⇒ 这句话本身已经把答案说了。但我想把它算成一张表：
   一个「永远回答最常见答案」的常数基线，得分是多少？

⇒ 若常数基线 = 32/48，那 Mistral 这一局的信息量是零。
⇒ 而这能给出一个以后所有这类题都该报的数：【多数类基线】。

## 三个检查

① gold 的分布（多数类基线）
② Mistral 的答案分布 与 与常数基线的逐题一致率
③ Qwen 在同一批上的分布（对照）
"""
import io
import json
import sys
from collections import Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
P = r"d:\qcr\afterglow-memory\zhiwei_80_actor\paired_answers.jsonl"
rows = [json.loads(l) for l in open(P, encoding="utf-8") if l.strip()]
print("共 %d 题" % len(rows))

print()
print("== ① gold 分布（多数类基线）==")
g = Counter(r["gold"] for r in rows)
for k, v in g.most_common():
    print("  %-8s %2d  (%.0f%%)" % (k, v, 100.0 * v / len(rows)))
maj, majn = g.most_common(1)[0]
print("  ⇒ 多数类 = %s，常数基线 = %d/%d = %.0f%%" % (maj, majn, len(rows), 100.0 * majn / len(rows)))

print()
print("== ② Mistral 的答案分布 ==")
m = Counter(r["mistral"]["declared"] for r in rows)
for k, v in m.most_common():
    print("  %-8s %2d" % (k, v))
if len(m) == 1:
    only = list(m)[0]
    print("  ⇒ 只有一个取值：%s ⇒ 与常数基线完全等价" % only)

print()
print("== ③ Qwen 的答案分布 ==")
q = Counter(r["qwen"]["declared"] for r in rows)
for k, v in q.most_common():
    print("  %-8s %2d" % (k, v))

print()
print("== ④ 常数基线 vs 实际得分 ==")
print("  常数基线（永远答 %s） = %d/%d" % (maj, majn, len(rows)))
mok = sum(1 for r in rows if r["mistral"]["correct"])
qok = sum(1 for r in rows if r["qwen"]["correct"])
print("  Mistral 实际          = %d/%d" % (mok, len(rows)))
print("  Qwen   实际          = %d/%d" % (qok, len(rows)))
print()
if mok == majn and len(m) == 1:
    print("  ⇒ Mistral 的得分 == 常数基线，且它只有一个取值")
    print("     ⇒ 这一局里 Mistral 的信息量 = 0")
else:
    print("  ⇒ Mistral 的得分与常数基线不同（或有多个取值）")

print()
print("== ⑤ 那 16 道「有依据可答」的题 ==")
# readback 说 16 道主人具名、可答 YES/NO
hard = [r for r in rows if r["gold"] != "UNKNOWN"]
print("  gold != UNKNOWN 的题数：%d" % len(hard))
mg = Counter(r["gold"] for r in hard)
print("  这些题的 gold 分布：%s" % dict(mg))
mok2 = sum(1 for r in hard if r["mistral"]["correct"])
qok2 = sum(1 for r in hard if r["qwen"]["correct"])
print("  Mistral 在这 %d 题上：%d/%d" % (len(hard), mok2, len(hard)))
print("  Qwen    在这 %d 题上：%d/%d" % (len(hard), qok2, len(hard)))
