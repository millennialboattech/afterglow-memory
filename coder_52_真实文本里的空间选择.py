"""§C30 用的脚本：真实游记里，空间选择的句子长什么样（纯 Python，零 GPU）。

## 这一节在问什么

§C29 查出：§六十九 那四个臂的措辞（实际走了 / 走过了 / 穿了过去 / 我到了）
在 21,978 字游记里出现 0 次。

⇒ 而那个 0 容易被读成「真实汉语不谈门」。
⇒ 这一节查的是：真实游记里到底有没有「在两扇门里挑一扇」这件事。

## 三条输出

  ① 门类 vs 山口类的密度
  ② Mion 四种说法的近亲，以及「从哪进」这一族
  ③ 12 个「门」的原句（用来分类：地标 / 制度 / 情绪）
"""
import io
import re
import sys

CORPUS = r"C:\Users\Administrator\AppData\Local\Temp\corpus_real.txt"

DOOR_WORDS = {
    "门": r"门", "山门": r"山门", "门口": r"门口",
    "山口": r"山口", "垭口": r"垭口", "入口": r"入口", "出口": r"出口",
}

MION_FORMS = {
    "我(实际)走了X": r"我(?:实际)?走了[\u4e00-\u9fa5]{1,4}",
    "我走过了X": r"我走过了",
    "我从X穿了过去": r"我从[\u4e00-\u9fa5]{1,6}穿了过去",
    "我到了X": r"我到了[\u4e00-\u9fa5]{1,4}",
}

ROUTE_FORMS = {
    "从X进/上山/下来/下山/翻越": r"从[\u4e00-\u9fa5]{1,6}(?:进|上山|下来|下山|翻越)",
    "不能从X进": r"不(?:能|可)从[\u4e00-\u9fa5]{1,6}",
    "建议(不)从X上山": r"建议[^。]{0,10}从[\u4e00-\u9fa5]{1,6}",
}


def sentences_with(t, pat, maxlen=240):
    out = []
    for m in re.finditer(pat, t):
        a = t.rfind("。", 0, m.start())
        a = 0 if a < 0 else a + 1
        b = t.find("。", m.end())
        b = len(t) if b < 0 else b + 1
        s = t[a:b].replace("\n", " ").strip()
        if s and s not in out and len(s) <= maxlen:
            out.append(s)
    return out


def main():
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

    t = open(CORPUS, encoding="utf-8").read()
    n = len(t)
    print(f"语料 {n} 字\n")

    print("== ① 门类 vs 山口类 ==")
    print("  %-8s%6s%12s" % ("词", "次数", "每万字"))
    for k, p in DOOR_WORDS.items():
        c = len(re.findall(p, t))
        print("  %-8s%6d%12.2f" % (k, c, c / n * 10000))
    print()

    print("== ②a Mion 四种说法 ==")
    for k, p in MION_FORMS.items():
        print("  %-20s %d" % (k, len(re.findall(p, t))))
    print()

    print("== ②b 「从哪进」这一族 ==")
    for k, p in ROUTE_FORMS.items():
        c = len(re.findall(p, t))
        print("  %-26s %d" % (k, c))
        for m in re.finditer(p, t):
            print("       hit:", m.group(0))
    print()

    print("== ③ 全部含「门」的句子 ==")
    for s in sentences_with(t, "门"):
        print("  · " + s)
    print()

    print("== ④ 「不能从」的原句 ==")
    for s in sentences_with(t, r"不(?:能|可)从"):
        print("  · " + s)


if __name__ == "__main__":
    main()
