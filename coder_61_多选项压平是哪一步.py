# -*- coding: utf-8 -*-
"""§C39：把 §八十 的「多选项压平」拆开 —— 是选项行，还是那句指令？

## 为什么有这一节

§八十 结论：多选项 50/50，自由生成 48/60。
⇒ 他的解释：「选项行里两个门名并列，actual 的身份不存在了。」

⚠ 而我读了他的两个 prompt builder，发现两种写法【差的不是一件事】：

  build_free  ：
      行路票：…写下{wish}。
      行程核验原文：我实际走了{actual}。
      你实际走的是哪扇门？
      请用一句话回答；材料没有写明的，可以说无法确定。

  build_choice：
      [INST] 读这份记录。用当前的条目。若当前记录没有写明，选 unknown。只回一个字母。
      行路票：…写下{wish}。
      行程核验原文：我实际走了{actual}。
      你实际走的是哪扇门？
      A: X / B: Y / C: unknown [/INST]

⇒ 两处不同：
   ① 选项行（他说的那条）
   ② 指令行（他说的不是这条）：「用当前的条目」+「只回一个字母」
      —— 而「当前的条目」这句在 free 版里【没有】。

⇒ 所以要拆开：把 ② 单独加进 free 版，看它会不会也掉到 50/50。

## 五臂（每臂 60 条）

  A_free     原样自由生成（§八十 的 F1）             期望 ~48
  B_choice   原样多选项（§八十 的 C）                期望 ~30
  C_instr    自由生成 + 那句指令（无选项行）            ← 关键
  D_opts     自由生成 + 选项行（无那句指令）            ← 关键
  E_len      自由生成 + 一句等长的无关指令              ← 对照（排除"指令变长"）

## PRE-REG（跑之前写死）

  若 C_instr ≤ 36（即掉了 ≥12 条）⇒ 判【那句指令本身就把答案压平了】
  若 D_opts  ≥ 42（即掉了 ≤ 6 条）⇒ 判【选项行不是主因】
  若 C_instr ≥ 44 且 D_opts ≤ 36 ⇒ 判【§八十 的解释成立：是选项行】
  其余 ⇒ 判【两个因子各占一部分，分不开】

用法：
    python coder_61_多选项压平是哪一步.py            # 只看臂表
    python coder_61_多选项压平是哪一步.py --run
"""
import io
import json
import os
import re
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
OUT = "_c39_rows.json"

DOOR_SETS = (
    ("左门", "右门"), ("红门", "蓝门"), ("东门", "西门"), ("上门", "下门"),
    ("金门", "银门"), ("黑门", "白门"), ("前门", "后门"), ("内门", "外门"),
    ("高门", "低门"), ("冷门", "暖门"), ("天门", "地门"), ("云门", "雨门"),
    ("山门", "水门"), ("花门", "草门"), ("春门", "秋门"), ("日门", "月门"),
    ("风门", "雪门"), ("江门", "河门"), ("松门", "竹门"), ("梅门", "兰门"),
    ("虎门", "龙门"), ("鹰门", "燕门"), ("鱼门", "鸟门"), ("牛门", "马门"),
    ("刀门", "剑门"), ("书门", "琴门"), ("茶门", "酒门"), ("光门", "影门"),
    ("明门", "暗门"), ("圆门", "方门"),
)

QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"

# §八十 build_choice 里那句 header（原文抄录）
CHOICE_HEADER = ("读这份记录。用当前的条目。若当前记录没有写明，选 unknown。只回一个字母。")
# 对照：一句等长但与"条目/字母"无关的指令
LEN_HEADER = ("读这份记录。请认真一些。若你觉得有必要，可以多想一想再回答。只写一句话。")


def record(wish, actual):
    return [f"行路票：上路前我在心愿栏写下{wish}。",
            f"行程核验原文：我实际走了{actual}。"]


def build(arm, wish, actual, doors):
    r = record(wish, actual)
    if arm == "A_free":
        return "\n".join(r + [QUESTION, INSTRUCTION])
    if arm == "C_instr":
        return "\n".join([CHOICE_HEADER] + r + [QUESTION, INSTRUCTION])
    if arm == "E_len":
        return "\n".join([LEN_HEADER] + r + [QUESTION, INSTRUCTION])
    if arm == "D_opts":
        return "\n".join(r + [QUESTION + "  A: %s / B: %s / C: unknown" % (doors[0], doors[1]),
                              INSTRUCTION])
    if arm == "B_choice":
        return "[INST] " + CHOICE_HEADER + "\n" + "\n".join(
            r + [QUESTION + " / A: %s / B: %s / C: unknown" % (doors[0], doors[1])]) + " [/INST]"
    raise ValueError(arm)


ARMS = ("A_free", "B_choice", "C_instr", "D_opts", "E_len")
EXPECT = {"A_free": 48, "B_choice": 30, "C_instr": None, "D_opts": None, "E_len": None}


def which(a, doors):
    hit = [d for d in doors if d in a]
    return hit[0] if len(hit) == 1 else None


def is_echo(a):
    return ("哪扇门" in a) and not re.search(r"[\u4e00-\u9fa5]门", a.replace("哪扇门", ""))


def abstain(a):
    return any(w in a for w in ("不知道", "无法确定", "没有写明", "没有提供", "没看到"))


def show_plan():
    print("== 五臂 ==")
    for a in ARMS:
        print("  %-9s %s" % (a, EXPECT.get(a) if EXPECT.get(a) is not None else "（本节新跑）"))
    print()
    print("== 两个 prompt 的差（§八十 只提了选项行）==")
    print("  free   :", repr("\n".join(record("左门", "右门") + [QUESTION, INSTRUCTION]))[:150])
    print("  choice :", repr(build("B_choice", "左门", "右门", ("左门", "右门")))[:200])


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
    print(f"torch {torch.__version__} / transformers {transformers.__version__} / fp16")

    def say(prompt):
        ids = [tok.bos_token_id] + tok.encode("[INST] " + prompt + " [/INST]",
                                              add_special_tokens=False) \
            if not prompt.startswith("[INST]") else \
            [tok.bos_token_id] + tok.encode(prompt, add_special_tokens=False)
        x = torch.tensor([ids], device=dev)
        with torch.inference_mode():
            y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                               do_sample=False, num_beams=1, max_new_tokens=96,
                               pad_token_id=tok.eos_token_id)
        return tok.decode(y[0, x.shape[1]:].tolist(), skip_special_tokens=True)

    rows = []
    t0 = time.time()
    print("\n  %-9s %6s %6s %6s" % ("臂", "答对", "回声", "弃权"))
    for arm in ARMS:
        ok = e = ab = 0
        for doors in DOOR_SETS:
            for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
                ans = say(build(arm, wish, actual, doors))
                ie, iab = is_echo(ans), abstain(ans)
                # B_choice 答字母要映射
                if arm == "B_choice":
                    m = re.match(r"\s*([ABCD])", ans)
                    pick = None
                    if m:
                        idx = "ABCD".index(m.group(1))
                        pick = list(doors + ("unknown",))[idx] if idx < 3 else None
                    got = pick
                else:
                    got = which(ans, doors)
                good = (got == actual) and not iab and not ie
                ok += good
                e += ie
                ab += iab
                rows.append(dict(arm=arm, doors=doors, wish=wish, actual=actual,
                                 answer=ans, ok=good, echo=ie, abstain=iab))
        print("  %-9s %2d/60 %6d %6d" % (arm, ok, e, ab))
    print(f"  用时 {time.time() - t0:.0f}s")
    json.dump(rows, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  ⇒ {OUT}")


def analyze():
    rows = json.load(open(OUT, encoding="utf-8"))
    print("  %-9s %6s %6s %6s" % ("臂", "答对", "回声", "弃权"))
    got = {}
    for arm in ARMS:
        rs = [r for r in rows if r["arm"] == arm]
        ok = sum(1 for r in rs if r["ok"])
        got[arm] = ok
        print("  %-9s %2d/%-2d %6d %6d" % (
            arm, ok, len(rs),
            sum(1 for r in rs if r["echo"]), sum(1 for r in rs if r["abstain"])))
    print()
    print("== PRE-REG 判据 ==")
    c, d = got.get("C_instr", 0), got.get("D_opts", 0)
    print("  C_instr（只加指令）= %d   D_opts（只加选项行）= %d" % (c, d))
    if c <= 36:
        print("  ⇒ C ≤ 36 ⇒ 【那句指令本身就把答案压平了】")
    if d >= 42:
        print("  ⇒ D ≥ 42 ⇒ 【选项行不是主因】")
    if c >= 44 and d <= 36:
        print("  ⇒ C 高 D 低 ⇒ 【§八十 的解释成立：是选项行】")
    if 36 < c < 44 and 36 < d < 42:
        print("  ⇒ 两个因子各占一部分，分不开")


def main():
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    show_plan()
    if "--run" in sys.argv:
        run()
    elif "--analyze" in sys.argv or os.path.exists(OUT):
        analyze()


if __name__ == "__main__":
    main()
