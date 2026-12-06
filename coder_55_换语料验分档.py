# -*- coding: utf-8 -*-
"""§C33 用的脚本：换一份语料，验 §C32 那个分档是不是「中文的性质」（纯 Python，零 GPU）。

## 为什么有这一节

§C32 我按「这两个字在这批语料里出现过吗」把 30 对 door 分成 10/10/10。
⇒ 但那"语料"只是三篇徒步游记（21,978 字）。

⇒ 这一节换一份题材完全不同的中文（中文维基 19,424 字），看分档还在不在。

## 结果（2026-12-06 实跑）

                    0/0   0/1   1/1
    游记（21978字）   10    10    10
    技术（19424字）   19     9     2

  ⇒ 30 对里 14 对换档。
  ⇒ 但 10 对「真生字」在两个语料里都是 0/0，一对没变。
  ⇒ 而「只在游记 0/0、技术里认得」的对数是 0。
  ⇒ 所以：生字档硬（不依赖语料），熟字档软（就是游记用词）。

## 语料怎么来

游记：agent-reach web read 三篇 8264 / timeit / ameow（见 §七十四）
技术：agent-reach web read 三条中文维基（毛细胞 / 雷达 / 光学）

⚠ 别用 PowerShell 的 Out-File 存 agent-reach 的输出 —— 中文会坏。
   用 Python 的 open(..., "w", encoding="utf-8") 写，见 fetch_tech_corpus()。
"""
import io
import json
import os
import re
import subprocess
import sys

TRAVEL = r"C:\Users\Administrator\AppData\Local\Temp\corpus_real.txt"
TECH = r"C:\Users\Administrator\AppData\Local\Temp\corpus_tech.txt"

TECH_URLS = (
    ("毛细胞", "https://zh.wikipedia.org/wiki/%E6%AF%9B%E7%BB%86%E8%83%9E"),
    ("雷达", "https://zh.wikipedia.org/wiki/%E9%9B%B7%E8%BE%BE"),
    ("光学", "https://zh.wikipedia.org/wiki/%E5%85%89%E5%AD%A6"),
)

# Mion §七十七 新批 30 对
NEW_PAIRS = [("晨", "昏"), ("昼", "夜"), ("晴", "阴"), ("雷", "露"), ("霜", "雾"), ("冰", "火"),
             ("峰", "谷"), ("崖", "洞"), ("溪", "泉"), ("湖", "海"), ("沙", "土"), ("石", "玉"),
             ("铜", "铁"), ("纸", "墨"), ("笔", "砚"), ("笛", "箫"), ("鼓", "钟"), ("灯", "烛"),
             ("桥", "路"), ("舟", "车"), ("马", "象"), ("鹤", "鹿"), ("熊", "豹"), ("鹅", "鸭"),
             ("蜂", "蝶"), ("槐", "柳"), ("桃", "李"), ("杏", "枣"), ("藤", "蔓"), ("苔", "藓")]

# §C32 用过的两档（各 10 对）
C32_T00 = [("笛", "箫"), ("鹤", "鹿"), ("熊", "豹"), ("鹅", "鸭"), ("蜂", "蝶"),
           ("槐", "柳"), ("桃", "李"), ("杏", "枣"), ("藤", "蔓"), ("苔", "藓")]
C32_T11 = [("晨", "昏"), ("晴", "阴"), ("雷", "露"), ("冰", "火"), ("湖", "海"),
           ("沙", "土"), ("石", "玉"), ("鼓", "钟"), ("桥", "路"), ("马", "象")]


def fetch_tech_corpus(path=TECH):
    """用 agent-reach 取三条中文维基，抽出正文，UTF-8 写盘。

    ⚠ 必须在 Python 里写文件 —— PowerShell 的 Out-File 会把中文编码搞坏。
    """
    env = dict(os.environ)
    env["HOME"] = r"D:\qcr\OpenClaw"
    env["PYTHONIOENCODING"] = "utf-8"
    env["Path"] = (r"D:\qcr\OpenClaw\.agent-reach\tools\npm-global;"
                   r"D:\qcr\OpenClaw\.local\bin;" + env.get("Path", ""))
    chunks = []
    for name, url in TECH_URLS:
        r = subprocess.run(["agent-reach", "web", "read", url],
                           capture_output=True, encoding="utf-8", errors="replace", env=env)
        d = json.loads(r.stdout)
        txt = d["items"][0]["text"]
        txt = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", txt)     # 图片
        txt = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", txt)  # 链接
        chunks.append(txt)
        print(f"  {name}: {len(txt)} chars")
    allt = "\n\n".join(chunks)
    with open(path, "w", encoding="utf-8") as f:
        f.write(allt)
    print(f"  合计 {len(allt)} 字 ⇒ {path}")
    return allt


def tier(pairs, t):
    z2 = [p for p in pairs if p[0] not in t and p[1] not in t]
    o1 = [p for p in pairs if (p[0] not in t) ^ (p[1] not in t)]
    b2 = [p for p in pairs if p[0] in t and p[1] in t]
    return z2, o1, b2


def main():
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    if not os.path.exists(TECH):
        print("取技术语料（agent-reach）…")
        fetch_tech_corpus()

    tr = open(TRAVEL, encoding="utf-8").read()
    tc = open(TECH, encoding="utf-8").read()
    print(f"游记 {len(tr)} 字 ／ 技术 {len(tc)} 字\n")

    print("== ① 30 对在两份语料里的分档 ==")
    for name, t in (("游记", tr), ("技术", tc)):
        z2, o1, b2 = tier(NEW_PAIRS, t)
        print(f"  {name}: 0/0 {len(z2):2d}   0/1 {len(o1):2d}   1/1 {len(b2):2d}")
    print()

    print("== ② 逐对：两字各自出没（1=出现 0=不出现）==")
    print("  %-6s %-8s %-8s" % ("对", "游记", "技术"))
    flip = 0
    for a, b in NEW_PAIRS:
        s1 = ("1" if a in tr else "0") + ("1" if b in tr else "0")
        s2 = ("1" if a in tc else "0") + ("1" if b in tc else "0")
        if s1 != s2:
            flip += 1
        print("  %-6s %-8s %-8s%s" % (a + b, s1, s2, "  ← 变档" if s1 != s2 else ""))
    print(f"\n  ⇒ 30 对里 {flip} 对换了档\n")

    print("== ③ 交叉：真生字 vs 游记特有 ==")
    zr = {p for p in NEW_PAIRS if p[0] not in tr and p[1] not in tr}
    zt = {p for p in NEW_PAIRS if p[0] not in tc and p[1] not in tc}
    br = {p for p in NEW_PAIRS if p[0] in tr and p[1] in tr}
    bt = {p for p in NEW_PAIRS if p[0] in tc and p[1] in tc}
    print(f"  两语料都 0/0（真生字）  {len(zr & zt):2d}  {sorted(''.join(p) for p in zr & zt)}")
    print(f"  只在游记 0/0             {len(zr - zt):2d}  {sorted(''.join(p) for p in zr - zt)}")
    print(f"  游记 1/1 且技术也 1/1     {len(br & bt):2d}  {sorted(''.join(p) for p in br & bt)}")
    print()

    print("== ④ §C32 那两个档，在技术语料里还成立吗 ==")
    t00_still = [p for p in C32_T00 if p[0] not in tc and p[1] not in tc]
    t11_still = [p for p in C32_T11 if p[0] in tc and p[1] in tc]
    print(f"  T00（生字档）仍 0/0：{len(t00_still)}/10  ⇒ 硬")
    print(f"  T11（熟字档）仍 1/1：{len(t11_still)}/10  {[''.join(p) for p in t11_still]}  ⇒ 软")


if __name__ == "__main__":
    main()
