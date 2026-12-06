"""§C29 用的脚本：两个「走过」的频次不是同一种数（纯 Python，零 GPU）。

## 为什么有这一节

§七十四 用「走过 10 次（那篇 2,074 字散文）⟷ 1 次（这批 21,978 字游记），差 106 倍」
来否掉 §六十九 的「按真实频次挑词」。

⇒ 而那两个数的量法不一样：
   10 是 §六十九 docstring 里的常量（手数）；
    1 是 len(re.findall("走过", t))（正则）。

⇒ 所以这一节做三件事：
   ① 重跑 Mion 的 check_corpus_freq.py 的数，确认他没数错；
   ② 把 raw 计数与"不重叠"计数分开（"走" 29 raw / 22 不重叠）；
   ③ 把 §六十九 那四个臂的措辞真的当成句子去问这段语料 —— 数它们的出现次数。
"""
import re
import sys
import io

CORPUS = r"C:\Users\Administrator\AppData\Local\Temp\corpus_real.txt"
VERBS = ("走", "走了", "走过", "走到", "穿过", "经过", "到了", "去了", "前往", "抵达", "踏入", "来到")

# ③ 那四个臂 + 第五种（"走…门"）
PHRASES = {
    "A 实际走了X": r"实际走了",
    "B 走过了X": r"走过了",
    "C 我从X穿了过去": r"穿了过去",
    "D 我到了X": r"我到了",
    "走+地名+门": r"走到?[了]?[\u4e00-\u9fa5]{1,4}门",
}


def main():
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

    t = open(CORPUS, encoding="utf-8").read()
    n = len(t)
    print(f"语料 {n} 字")
    print()

    # ---- ① raw 计数（= Mion 的算法） ----
    print("== ① raw（Mion 的算法：len(re.findall(v, t))）==")
    print("  %-6s%8s%14s" % ("说法", "次数", "每万字"))
    raw = {}
    for v in VERBS:
        c = len(re.findall(v, t))
        raw[v] = c
        if c:
            print("  %-6s%8d%14.2f" % (v, c, c / n * 10000))
    print()

    # ---- ② 不重叠计数（长串先挖掉） ----
    print("== ② 不重叠（长串先挖掉，剩下的才算短的）==")
    print("  %-6s%8s%8s" % ("说法", "raw", "不重叠"))
    tt = t
    single = {}
    for v in sorted(VERBS, key=len, reverse=True):
        single[v] = tt.count(v)
        tt = tt.replace(v, "|")
    for v in VERBS:
        mark = "  ← 子串重复计数" if raw[v] != single[v] else ""
        print("  %-6s%8d%8d%s" % (v, raw[v], single[v], mark))
    print()
    print(f"  ⇒ 「走」raw {raw['走']} ／ 不重叠 {single['走']}"
          f" ⇒ 每万字 {raw['走']/n*10000:.2f} ／ {single['走']/n*10000:.2f}")
    print(f"  ⇒ 「到了」raw {raw['到了']} ／ 不重叠 {single['到了']}")
    print()

    # ---- ③ 四个臂的措辞在这段语料里到底出现几次 ----
    print("== ③ §六十九 那四个臂的措辞，当成句子去问这段语料 ==")
    for k, p in PHRASES.items():
        c = len(re.findall(p, t))
        print("  %-16s %d" % (k, c))
    print()

    print("== ③b 「走」后面跟什么（前 10 名）==")
    bi = {}
    for m in re.finditer("走", t):
        nxt = t[m.end():m.end() + 1]
        bi[nxt] = bi.get(nxt, 0) + 1
    for k, c in sorted(bi.items(), key=lambda x: -x[1])[:10]:
        print("  走%s  %d" % (k, c))
    print()

    print("== ③c 「走过」/「走了」的原句 ==")
    for pat in ("走过", "走了"):
        print(f"  「{pat}」：")
        for m in re.finditer(pat, t):
            ctx = t[max(0, m.start() - 40):m.end() + 40].replace("\n", " ")
            print("    ..." + ctx + "...")


if __name__ == "__main__":
    main()
