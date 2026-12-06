"""数两个语料里的移动说法频次（纯 Python，零 GPU）。

## 为什么有这一节

§六十九 我按「真实文本里『走过』10 次」挑了那个词。
§七十四 我取了 21,978 字的游记，而「走过」只有 1 次。

⇒ 所以那个词频是语料依赖的，而且依赖得很厉害（每万字差 106 倍）。
⇒ 所以「按真实频次挑词」这个做法本身不成立 —— 而这一节记的就是那个数。
"""
import re
import sys

CORPUS = r"C:\Users\Administrator\AppData\Local\Temp\corpus_real.txt"
VERBS = ("走", "走了", "走过", "走到", "穿过", "经过", "到了", "去了", "前往", "抵达", "踏入", "来到")


def count(path):
    t = open(path, encoding="utf-8").read()
    n = len(t)
    out = {}
    for v in VERBS:
        c = len(re.findall(v, t))
        out[v] = (c, c / n * 10000 if n else 0.0)
    return n, out


def main():
    n, got = count(CORPUS)
    print(f"  语料 {n} 字")
    print()
    print("  %-6s%8s%14s" % ("说法", "次数", "每万字"))
    for v, (c, per) in got.items():
        if c:
            print("  %-6s%8d%14.2f" % (v, c, per))
    print()
    print("  对照（§六十九 那篇 2,074 字散文）：「走过」10 次 = 48.22 次/万字")
    print("  ⇒ 「走过」在这两个语料里差 %.0f 倍" % (48.22 / got["走过"][1] if got["走过"][1] else -1))


if __name__ == "__main__":
    main()