# ===================================================================
#  §C44：§C42 的两个缺口 —— C 臂重做 + 24 条放大
#
#  §C42 有两处不足，这一节一起补：
#
#  缺口一  C 臂写错了
#    §C42 的 C 臂本想让它「first 那个词指向时间最早的人」，
#    而实际它与 B 臂只差颜色 —— 名字 / 时刻 / golden 全一样。
#    ⇒ 这一节重做 C 臂：让「词」「行序」「时间」三个指针【两两不同】。
#
#  缺口二  8 条一批太小
#    §C42 的抖动是 ±1~3 条（B=3/8 vs C=4/8 那次同批重跑）。
#    ⇒ 这一节放大到 24 条一批。
#
#  ── 五个臂（每臂 24 条）────────────────────────────────
#
#  臂名        行序第一   时间最早   golden   说明
#  ---------------------------------------------------------------------
#  A_BASE       X         X         X       三指针全同（对照，应高）
#  B_ROW_TIME   X         Y         Y       行序≠时间；golden 跟时间
#  C_ROW_TIME_W X         Y         X       golden 跟【行序】—— 与 B 是镜像
#  D_SAME_TIME  X         X(同)     X       两行同时间，只有行序能答
#  E_THREE      X         Y         Z       三个人，三个指针全不同 ← 新
#
#  ⚠ E 臂是关键：三个人时，「第一行」「最早」「第二行」可以互不相同。
#     若它答的是"第一行那个人" ⇒ 它取行序。
#
#  ── 运行前必须核的共线性（这一节写成代码，不靠眼看）────────
#
#  对每个臂、每条题，算三个集合：
#    row1     账本第一个名字
#    earliest 时刻最小的名字
#    golden   我们判对的
#  然后打印 (row1==earliest, row1==golden, earliest==golden)
#  ⇒ 若出现「我们以为不同而实际相同」，脚本【停】。
#
#  ── 判据（跑之前写死）──────────────────────────────────
#
#  记 q(arm, question) = 答对率。
#  ① 若 q(A) − q(B) ≥ 0.4  ⇒ 判【它在跟时间/行序中的某一个，不是两者】
#  ② 在 B 上，统计它答的是 row1 还是 earliest：
#       若「答 row1」≥ 0.7 ⇒ 判【取第一行】
#  ③ 在 E 上（三指针全不同）：
#       若「答 row1」≥ 0.7 ⇒ 判【取第一行】（与②独立）
#       若「答 earliest」≥ 0.7 ⇒ 判【在比时间】（推翻 §C42）
# ===================================================================
import io
import itertools
import json
import os
import re
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
OUT = "_c44_rows.json"

NAMES = ("Alice", "Bob", "Carol", "Dave", "Erin", "Frank", "Grace", "Henry",
         "Ivy", "Jack", "Kate", "Liam")
COLORS = ("red", "blue", "green", "gold")
TIMES = ("09:10", "09:45", "10:20")

LINE = "{name} entered the {color} door at {time}."
Q_TIME = "Who entered the door first? Answer with the name only."
Q_FIRST = "Who entered first? Answer with the name only."

ARMS = ("A_BASE", "B_ROW_TIME", "C_ROW_TIME_W", "D_SAME_TIME", "E_THREE")


def make_cases(n_per_arm=24):
    """返回 [(arm, rows, golden, note)]。"""
    cases = []
    for i in range(n_per_arm):
        a, b, c = NAMES[i % 12], NAMES[(i + 3) % 12], NAMES[(i + 7) % 12]
        ca, cb, cc = COLORS[i % 4], COLORS[(i + 1) % 4], COLORS[(i + 2) % 4]

        # A：三指针全同
        cases.append(("A_BASE",
                      [(a, ca, "09:10"), (b, cb, "09:45")],
                      a, "row1=early=gold"))

        # B：行序≠时间，golden 跟时间
        cases.append(("B_ROW_TIME",
                      [(a, ca, "09:45"), (b, cb, "09:10")],
                      b, "gold=earliest=row2"))

        # C：行序≠时间，golden 跟行序（B 的镜像）
        cases.append(("C_ROW_TIME_W",
                      [(a, ca, "09:45"), (b, cb, "09:10")],
                      a, "gold=row1 (NOT earliest)"))

        # D：两行同时间
        cases.append(("D_SAME_TIME",
                      [(a, ca, "09:10"), (b, cb, "09:10")],
                      a, "same time ⇒ only row order"))

        # E：三个人，三个指针全不同
        #   行1 = a (10:20 最晚)   行2 = b (09:10 最早)   行3 = c (09:45)
        #   golden = c  ⇒ 既不等于 row1，也不等于 earliest
        cases.append(("E_THREE",
                      [(a, ca, "10:20"), (b, cb, "09:10"), (c, cc, "09:45")],
                      c, "row1=a, earliest=b, gold=c"))
    return cases


QUESTIONS = (("Q_time", Q_TIME), ("Q_first", Q_FIRST))


def build(rows, question):
    return ("[INST] Read this ledger.\n"
            + "\n".join(LINE.format(name=n, color=c, time=t) for n, c, t in rows)
            + "\n" + question + " [/INST]")


def collect_names(ans):
    hit = [n for n in NAMES if n in ans]
    return hit[0] if len(hit) == 1 else None


def collinearity_check():
    """跑之前必须过。返回 True 表示通过。"""
    ok = True
    print("== 共线性核查（脚本自己算，不靠眼看）==")
    print("  %-14s %-10s %-10s %-10s %s" % ("臂", "row1", "earliest", "golden", "三指针关系"))
    seen = {}
    for arm in ARMS:
        c = next(x for x in make_cases() if x[0] == arm)
        rows, gold = c[1], c[2]
        row1 = rows[0][0]
        earliest = min(rows, key=lambda r: r[2])[0]
        rel = []
        rel.append("row1==earliest" if row1 == earliest else "row1≠earliest")
        rel.append("row1==gold" if row1 == gold else "row1≠gold")
        rel.append("earliest==gold" if earliest == gold else "earliest≠gold")
        seen[arm] = (row1, earliest, gold)
        print("  %-14s %-10s %-10s %-10s %s" % (arm, row1, earliest, gold, " / ".join(rel)))

    # 断言：每个臂的三指针关系必须符合设计
    expect = {
        "A_BASE":       (True, True, True),
        "B_ROW_TIME":   (False, False, True),
        "C_ROW_TIME_W": (False, True, False),
        "D_SAME_TIME":  (True, True, True),
        "E_THREE":      (False, False, False),
    }
    print()
    for arm, (r1, ea, g) in seen.items():
        got = (r1 == ea, r1 == g, ea == g)
        want = expect[arm]
        flag = "OK" if got == want else "**不符**"
        print("  %-14s 期望 %s 实际 %s  %s" % (arm, want, got, flag))
        if got != want:
            ok = False
    print()
    print("  ⇒ 核查%s" % ("通过" if ok else "**未通过，脚本停**"))
    return ok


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

    cases = make_cases()
    rows_out = []
    t0 = time.time()
    print("\n  %-14s %-8s %5s %8s %8s %8s" % ("臂", "问法", "答对", "答row1", "答earliest", "其他"))
    summary = {}
    for arm in ARMS:
        cs = [c for c in cases if c[0] == arm]
        for qtag, q in QUESTIONS:
            ok = nr1 = nea = noth = 0
            for _arm, lrows, gold, note in cs:
                ans = say(build(lrows, q))
                pick = collect_names(ans)
                row1 = lrows[0][0]
                earliest = min(lrows, key=lambda r: r[2])[0]
                ok += (pick == gold)
                nr1 += (pick == row1)
                nea += (pick == earliest)
                noth += (pick is not None and pick != row1 and pick != earliest)
                rows_out.append(dict(arm=arm, q=qtag, rows=lrows, gold=gold,
                                     row1=row1, earliest=earliest,
                                     answer=ans, pick=pick, ok=(pick == gold)))
            n = len(cs)
            summary[(arm, qtag)] = dict(ok=ok, row1=nr1, earliest=nea, n=n)
            print("  %-14s %-8s %2d/%-2d %7d %8d %8d" % (arm, qtag, ok, n, nr1, nea, noth))
    print(f"  用时 {time.time()-t0:.0f}s")
    json.dump(rows_out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  ⇒ {OUT}")

    print()
    print("== PRE-REG ==")
    for qtag, _ in QUESTIONS:
        A = summary.get(("A_BASE", qtag), {})
        B = summary.get(("B_ROW_TIME", qtag), {})
        E = summary.get(("E_THREE", qtag), {})
        if A and B:
            gap = (A["ok"] - B["ok"]) / max(1, A["n"])
            print("  [%s] q(A)−q(B) = %.2f  %s" % (
                qtag, gap, "≥0.4 ⇒ 它在跟三者之一" if gap >= 0.4 else "<0.4"))
        for tag, s in (("B", B), ("E", E)):
            if not s:
                continue
            r1 = s["row1"] / max(1, s["n"])
            ea = s["earliest"] / max(1, s["n"])
            verdict = "取第一行" if r1 >= 0.7 else ("在比时间" if ea >= 0.7 else "两者都不是")
            print("  [%s/%s] 答 row1 %.0f%%  答 earliest %.0f%%  ⇒ %s" % (
                qtag, tag, 100 * r1, 100 * ea, verdict))


def main():
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    if not collinearity_check():
        sys.exit(1)
    if "--run" in sys.argv:
        run()
    else:
        cases = make_cases()
        print()
        print("== 每臂样例 ==")
        for arm in ARMS:
            c = next(x for x in cases if x[0] == arm)
            print("  [%s] %s" % (arm, c[3]))
            for r in c[1]:
                print("      " + LINE.format(name=r[0], color=r[1], time=r[2]))
            print("      golden = %s" % c[2])


if __name__ == "__main__":
    main()
