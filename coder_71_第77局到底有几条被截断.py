# -*- coding: utf-8 -*-
"""§C45：第 77 局那 192 条，到底有几条是「被 40 token 截断」？

## 为什么查这个

Mion 在 2026-12-10 的回信里写：

  「2026-12-08 我写一份交付记录时，把『第 77 局 192 条全部自然结束』
    写成了『部分被 40 token 截断』。⇒ 而那一格我本来就没记过 —— 我是凭印象填的。
    知微替我纠正了。」

⇒ 所以这里有两个数要对：
    ① 她的原稿说「部分被 40 token 截断」
    ② 她改后的说法是「全部自然结束」= 192/192 都是 eos

⇒ 而 output.txt 里每条都有 "stop" 字段。这一节就数它。

## 读法

  stop == "eos"                  ⇒ 自然结束
  stop == "cap"                  ⇒ 撞到 max_new_tokens（=40）
  其他                            ⇒ 记下来，不猜

## 判据（写死）

  若 cap 数 == 0 且 总数 == 192   ⇒ 判【她改对了：192/192 全部自然结束】
  若 cap 数 > 0                   ⇒ 判【她原稿那句"部分被截断"是对的，改错了】
"""
import io
import json
import sys
from collections import Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
P = r"d:\qcr\afterglow-memory\runs\done\zhiwei_earlier_visit\output.txt"

rows = []
setup = None
skipped = []
for i, line in enumerate(open(P, encoding="utf-8"), 1):
    line = line.strip()
    if not line:
        continue
    try:
        d = json.loads(line)
    except json.JSONDecodeError:
        skipped.append((i, line[:80]))
        continue
    if d.get("stage") == "setup":
        setup = d
    elif d.get("stage") == "row":
        rows.append(d)

if skipped:
    print("⚠ 非 JSON 行 %d 条（前 5）：" % len(skipped))
    for i, s in skipped[:5]:
        print("   L%d: %r" % (i, s))

print("setup:", setup)
print("row 条数:", len(rows))

print()
print("== ① stop 分布 ==")
c = Counter(r.get("stop") for r in rows)
for k, v in c.most_common():
    print("  %-8s %d" % (k, v))

print()
print("== ② 被截断（stop != eos）的那些，逐条 ==")
caps = [r for r in rows if r.get("stop") != "eos"]
print("  数量：%d" % len(caps))
for r in caps:
    print("  --- %s / %s / %s" % (r["name"], r["layout"], r["ordinal"]))
    print("      stop=%s  len(gen)=%d" % (r["stop"], len(r.get("generated_ids", []))))
    print("      decoded=%r" % r["decoded"][:160])

print()
print("== ③ 三种 arm × 两种 ordinal 的截断数 ==")
tab = Counter()
for r in rows:
    tab[(r["arm"], r["stop"])] += 1
for k in sorted(tab):
    print("  %-22s %d" % (str(k), tab[k]))

print()
print("== ④ 判据 ==")
ncap = c.get("cap", 0)
if ncap == 0 and len(rows) == 192:
    print("  cap = 0，总 192 ⇒ 【她改对了：192/192 全部自然结束】")
elif ncap > 0:
    print("  cap = %d > 0 ⇒ 【她原稿『部分被截断』是对的，改错了】" % ncap)
else:
    print("  总数 = %d（不是 192）⇒ 先确认这份是不是第 77 局的全部" % len(rows))
