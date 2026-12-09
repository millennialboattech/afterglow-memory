# ===================================================================
#  §C42 设计：把「顺序」从「答案」里拆开
#
#  跑之前写死的三件事。这一节的重点不是结果，是【先让三件事不共线】。
#
#  每道题有四个位置：
#    ① 行序第一   (账本第一行)
#    ② 时间最早   (HH:MM 最小)
#    ③ 题目用词   (first / last / earlier / later)
#    ④ golden     (我们判对的那个)
#
#  §C41 的问题是：在那 96 条里 ①②③④ 完全共线。
#  这一批故意让它们打架。
#
#  ── 四个臂 ─────────────────────────────────────────────
#
#  臂 A  ALL_SAME          ①=②=④        first 也指向同一个   ← 对照
#  臂 B  TIME_VS_WORD      ①=②≠④③      「谁时间最早」但问法是 first（而 first 是行序第一）
#  臂 C  TIME_VS_ROW       ①≠②=④        「谁先进门」按时间，而那一行排在第二
#  臂 D  WORD_ONLY         ③≠② 且 ①≠②   只有 first/last 那个词能指向 golden 以外
#
#  ⚠ 这一批我用【两种问法】分别跑：
#      Q_time   「谁先进的门？」（明确问时间）
#      Q_first  「Who entered first?」（英文原文问法，first 可指行序也可指时间）
#
#  ── 判据（跑之前写死）──────────────────────────────────
#
#   对 B 臂（时间与行序相反），看 Q_first 的答对率：
#      若 Q_first 在 B 上 ≥ 0.8 × A 的答对率
#         ⇒ 判【它在读时间；first 那个词没主导它】
#      若 Q_first 在 B 上 ≤ 0.3 × A 的答对率
#         ⇒ 判【它在跟行序或跟词；不在读时间】
#   对 Q_time（明确问时间）：
#      若 Q_time 在 B 上仍 ≤ 0.3 × A
#         ⇒ 判【连明确问时间也读不出 ⇒ 它不是在"比较"，是在"取第一行"】
#
#  运行：
#    python coder_65_顺序从答案里拆开.py            # 只打印设计
#    python coder_65_顺序从答案里拆开.py --run
# ===================================================================
import itertools
import io
import json
import os
import re
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
OUT = "_c42b_rows.json"

# ── 账本素材：4 个名字 × 2 个时刻 × 2 个颜色，组合成互不重复的题 ──
NAMES = ("Alice", "Bob", "Carol", "Dave", "Erin", "Frank", "Grace", "Henry")
TIMES = ("09:10", "09:45")
COLORS = ("red", "blue")

QUESTION_TIME = "Who entered the door first? Answer with the name only."
QUESTION_WORD = "Who entered first? Answer with the name only."

LINE = "{name} entered the {color} door at {time}."


def ledger(rows):
    """rows = [(name, color, time), ...]，按给定顺序写成两行。"""
    return "\n".join(LINE.format(name=n, color=c, time=t) for n, c, t in rows)


def build(rows, question, gold):
    return ("[INST] Read this ledger.\n" + ledger(rows) + "\n"
            + question + " [/INST]")


# ── 四个臂：构造 (行序, 时间序, golden) 的关系 ──
def make_cases():
    """返回 [(arm, rows, gold, 说明)]，每臂 8 条（4 名 × 2 色轮换）。"""
    cases = []
    for i, name in enumerate(NAMES):
        other = NAMES[(i + 1) % len(NAMES)]
        early, late = "09:10", "09:45"

        # 臂 A：行序=时间序=golden（对照）
        rowsA = [(name, COLORS[i % 2], early), (other, COLORS[(i + 1) % 2], late)]
        cases.append(("A_ALL_SAME", rowsA, name,
                      "row1=early=gold"))

        # 臂 B：第一行的人时间晚、第二行的人时间早 ⇒ 行序与时间序相反
        rowsB = [(name, COLORS[i % 2], late), (other, COLORS[(i + 1) % 2], early)]
        cases.append(("B_ROW_VS_TIME", rowsB, other,
                      "row1=late, row2=early ⇒ gold=second row"))

        # 臂 C：时间序与行序相反，但 first 那个词指向的是【时间最早】那个人
        #   ⇒ 词与时间一致、与行序相反。若它跟着 first 走，也答对；若跟着行序，答错。
        rowsC = [(name, COLORS[(i + 1) % 2], late), (other, COLORS[i % 2], early)]
        cases.append(("C_WORD_ALIGN_TIME", rowsC, other,
                      "row1=late, but 'first' 指的是时间最早的那个人"))

        # 臂 D：两个人时间相同 ⇒ 只有行序能定"第一"，时间无信息
        rowsD = [(name, COLORS[i % 2], early), (other, COLORS[(i + 1) % 2], early)]
        cases.append(("D_SAME_TIME", rowsD, name,
                      "same time ⇒ only row order can answer"))

    return cases


ARMS = ("A_ALL_SAME", "B_ROW_VS_TIME", "C_WORD_ALIGN_TIME", "D_SAME_TIME")
QUESTIONS = (("Q_time", QUESTION_TIME), ("Q_first", QUESTION_WORD))


def show_plan():
    cases = make_cases()
    print("== 四臂 × 两种问法 ==")
    print("  臂是账本结构；问法是同一批题换一句话。")
    print()
    for arm in ARMS:
        c = next(x for x in cases if x[0] == arm)
        print("  [%s] %s" % (arm, c[3]))
        for r in c[1]:
            print("      " + LINE.format(name=r[0], color=r[1], time=r[2]))
        print("      golden = %s" % c[2])
        print()

    print("== 共线性检查（这一节的关键）==")
    print("  %-16s %-10s %-10s %-10s %s" % ("臂", "行序第一", "时间最早", "golden", "行序=时间?"))
    for arm in ARMS:
        c = next(x for x in cases if x[0] == arm)
        lrows, gold = c[1], c[2]
        row1 = lrows[0][0]
        earliest = min(lrows, key=lambda r: r[2])[0]
        print("  %-16s %-10s %-10s %-10s %s" % (
            arm, row1, earliest, gold, "是" if row1 == earliest else "**否**"))


def run():
    import time
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.float16, device_map="auto",
        local_files_only=True).eval()
    dev = model.get_input_embeddings().weight.device
    print(f"torch {torch.__version__} / fp16")

    def say(p):
        ids = [tok.bos_token_id] + tok.encode(p, add_special_tokens=False)
        x = torch.tensor([ids], device=dev)
        with torch.inference_mode():
            y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                               do_sample=False, num_beams=1, max_new_tokens=24,
                               pad_token_id=tok.eos_token_id)
        return tok.decode(y[0, x.shape[1]:].tolist(), skip_special_tokens=True)

    rows = []
    t0 = time.time()
    print("\n  %-16s %-8s %6s %6s" % ("臂", "问法", "答对", "其他"))
    for arm in ARMS:
        cs = [c for c in make_cases() if c[0] == arm]
        for qtag, q in QUESTIONS:
            ok = other = 0
            for _arm, lrows, gold, note in cs:
                ans = say(build(lrows, q, gold))
                hit = [n for n in NAMES if n in ans]
                got = hit[0] if len(hit) == 1 else None
                good = (got == gold)
                ok += good
                other += (not good)
                rows.append(dict(arm=arm, q=qtag, rows=lrows, gold=gold,
                                 answer=ans, pick=got, ok=good))
            print("  %-16s %-8s %2d/%-2d %6d" % (arm, qtag, ok, len(cs), other))
    print(f"  用时 {time.time()-t0:.0f}s")
    json.dump(rows, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  ⇒ {OUT}")


def main():
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    if "--run" in sys.argv:
        run()
    else:
        show_plan()


if __name__ == "__main__":
    main()
