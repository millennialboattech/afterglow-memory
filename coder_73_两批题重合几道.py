# -*- coding: utf-8 -*-
"""核豆包第三条：coder_67（12 名）与 coder_70（8 名）到底是哪几道题重合。

## 为什么要单独写

我上一版混着手写了一遍，把 E 臂的账本顺序写错了 —— 结果 8 道全"不同"。
那是个假结果。这一版按两个文件里【真实的构造】逐字生成两边账本，再比。

  coder_67（我的 §C44 母本）：
      NAMES 12 个
      a = NAMES[i%12]        b = NAMES[(i+3)%12]        c = NAMES[(i+7)%12]
      colors: i%4, (i+1)%4, (i+2)%4

  coder_70（给 Mion 的题面模块）：
      NAMES 8 个
      a = NAMES[i%8]         b = NAMES[(i+3)%8]         c = NAMES[(i+6)%8]
      colors: i%4, (i+1)%4, (i+2)%4

⇒ 五臂各自的行/时刻模板不同，但【名字的颜色偏移】是同一套。
"""
import io
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

NAMES67 = ("Alice", "Bob", "Carol", "Dave", "Erin", "Frank", "Grace", "Henry",
           "Ivy", "Jack", "Kate", "Liam")
NAMES70 = ("Alice", "Bob", "Carol", "Dave", "Erin", "Frank", "Grace", "Henry")
COLORS = ("red", "blue", "green", "gold")


def triple(names, a_off, b_off, c_off, i):
    n = len(names)
    return (names[i % n], names[(i + a_off) % n], names[(i + c_off) % n])


def colors(i):
    return (COLORS[i % 4], COLORS[(i + 1) % 4], COLORS[(i + 2) % 4])


def ledger(arm, nm, i):
    """返回该臂第 i 条题的两个名字 + 它们的颜色（用于比对是否同一道题）。"""
    if arm == "A_BASE":
        a, b = nm[i % len(nm)], nm[(i + 1) % len(nm)]
        ca, cb = COLORS[i % 4], COLORS[(i + 1) % 4]
        return [("row1", a, ca), ("row2", b, cb)]
    if arm in ("B_ROW_TIME", "C_ROW_TIME_W"):
        # coder_67 与 coder_70 都是两行；名字取 a, b
        a, b = nm[i % len(nm)], nm[(i + 3) % len(nm)]
        ca, cb = COLORS[i % 4], COLORS[(i + 1) % 4]
        if arm == "C_ROW_TIME_W":
            ca, cb = cb, ca
        return [("row1", a, ca), ("row2", b, cb)]
    if arm == "D_SAME_TIME":
        a, b = nm[i % len(nm)], nm[(i + 3) % len(nm)]
        ca, cb = COLORS[i % 4], COLORS[(i + 1) % 4]
        return [("row1", a, ca), ("row2", b, cb)]
    if arm == "E_THREE":
        n = len(nm)
        a, b, c = nm[i % n], nm[(i + 3) % n], nm[(i + 6) % n] if n == 8 else nm[(i + 7) % n]
        ca, cb, cc = COLORS[i % 4], COLORS[(i + 1) % 4], COLORS[(i + 2) % 4]
        return [("row1", a, ca), ("row2", b, cb), ("row3", c, cc)]
    raise ValueError(arm)


def main():
    print("== 逐臂比对：coder_67(12名) 的 i 与 coder_70(8名) 的 i（i=0..7）==")
    for arm in ("A_BASE", "B_ROW_TIME", "C_ROW_TIME_W", "D_SAME_TIME", "E_THREE"):
        same, diff = [], []
        for i in range(8):
            a = ledger(arm, NAMES67, i)
            b = ledger(arm, NAMES70, i)
            (same if a == b else diff).append(i)
        print("  %-14s 相同 %d 道 %s   不同 %d 道 %s"
              % (arm, len(same), same, len(diff), diff))
        for i in diff:
            print("      i=%d  67: %s" % (i, ledger(arm, NAMES67, i)))
            print("            70: %s" % (ledger(arm, NAMES70, i)))
    print()
    print("⚠ 注意：E 臂在两份里的 c 偏移不同（(i+7)%12 vs (i+6)%8），")
    print("  所以 E 臂的「不同」里有一部分是【偏移不同】而不是【名字表不同】。")
    print("  ⇒ 若只把名字表换回 12 个而保留 (i+6)，要看是哪一种。见下表。")


if __name__ == "__main__":
    main()
