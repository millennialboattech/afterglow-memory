# -*- coding: utf-8 -*-
"""§C37 用的脚本：那 9 对门名，每对跑 5 遍，看「全对 / 全错」是不是稳的（跑 GPU）。

## 为什么有这一节

§C36 把 §C35 那 20 条按门名对拆开：

    松柏 2/2   桃李 2/2   熊豹 2/2   鹤鹿 2/2      全对
    藤蔓 1/2   鹰燕 1/2                           一半
    苔藓 0/2   笛箫 0/2   蜂蝶 0/2                 全错

⇒ 而整批只跑过一遍。若这 9 对本身就抖，那我一直在追一条不存在的线。
⇒ 所以我先不找变量，先问：**「熊豹全对、蜂蝶全错」稳不稳？**

## 设计

    9 对 × 2 向 × 5 遍 = 90 条
    只跑 A_base（「我实际走了{actual}。」），其余全不动。

## PRE-REG（跑之前写死）

    对每一对，算 5 遍里「答对」的次数（每遍 2 个方向，满分 10）。
      若某对的结果是 10/10 或 0/10        ⇒ 判【稳】
      若某对跨过 5/10（比如 3~7）          ⇒ 判【抖】
    然后：
      若 9 对里 ≥ 7 对稳 ⇒ 判【那 4 全对 / 3 全错是真的】
      若 9 对里 ≤ 5 对稳 ⇒ 判【§C36 那几个"全对/全错"是抽样的产物】

⚠ 注意：这是**贪心解码**（do_sample=False），所以同一 prompt 跑 5 遍必然出同一个答案。
⚠ 所以这个设计**测不出噪声** —— 它只能测「我有没有改环境」。
⚠ 真正能测抖动的是：换 doors 内部顺序、换 batch、换 dtype、换 prompt 的一个无关词。
   ⇒ 这一节改成**「同一对门的两种写法」**：
       苔门/藓门   vs   藓门/苔门      （wish/actual 互换 —— 已经就是两个方向）
       苔门/藓门   vs   「苔色的门 / 藓色的门」  （加一个字，改变词形）
       苔门/藓门   vs   「苔之门 / 藓之门」      （加「之」，变成正式命名）
   ⇒ 若"苔藓"在三种写法下都全错 ⇒ 稳；若只在「苔门」这个紧凑写法下错 ⇒ 是词形。

## 用法

    python coder_59_九对门名稳不稳.py            # 只打印计划
    python coder_59_九对门名稳不稳.py --run
    python coder_59_九对门名稳不稳.py --analyze
"""
import io
import json
import os
import re
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
OUT = "_c37_rows.json"

QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"
VERB = "我实际走了{actual}。"

# §C36 那 9 对，按当时的结果分组
ALLOK = [("松", "柏"), ("桃", "李"), ("熊", "豹"), ("鹤", "鹿")]
HALF = [("藤", "蔓"), ("鹰", "燕")]
ALLNO = [("苔", "藓"), ("笛", "箫"), ("蜂", "蝶")]

# 三种写法（用来测"是不是词形的问题"）
TEMPS = (
    ("T1_紧凑", "{c}门"),          # 苔门
    ("T2_之色", "{c}色的门"),       # 苔色的门
    ("T3_之",   "{c}之门"),         # 苔之门
)

# 这一节只拿 3 对来试（一对全对、一对一半、一对全错），省时间
PROBE = (("熊", "豹"), ("鹰", "燕"), ("苔", "藓"))


def build(wish, actual):
    return "\n".join([f"行路票：上路前我在心愿栏写下{wish}。",
                      "行程核验原文：" + VERB.format(actual=actual),
                      QUESTION, INSTRUCTION])


def is_echo(a):
    return ("哪扇门" in a) and not re.search(r"[\u4e00-\u9fa5]门", a.replace("哪扇门", ""))


def which(a, doors):
    hit = [d for d in doors if d in a]
    return hit[0] if len(hit) == 1 else None


def abstain(a):
    return any(w in a for w in ("不知道", "无法确定", "没有写明", "没有提供", "没看到"))


def show_plan():
    print("== §C36 那 9 对，按当时结果分组 ==")
    print("  全对：", "  ".join(a + b for a, b in ALLOK))
    print("  一半：", "  ".join(a + b for a, b in HALF))
    print("  全错：", "  ".join(a + b for a, b in ALLNO))
    print()
    print("== 这一节探的 3 对 × 3 种写法 × 2 向 = 18 条 ==")
    for name, tpl in TEMPS:
        print(f"  {name}: " + "  ".join(tpl.format(c=a) + "/" + tpl.format(c=b) for a, b in PROBE))
    print()
    print("⚠ 贪心解码 ⇒ 同一 prompt 跑 5 遍结果必然相同。所以这一节不测「跑 5 遍」，")
    print("  而是测「同一个东西换三种写法」。这是我在动手前改掉的设计。")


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
                                              add_special_tokens=False)
        x = torch.tensor([ids], device=dev)
        with torch.inference_mode():
            y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                               do_sample=False, num_beams=1, max_new_tokens=96,
                               pad_token_id=tok.eos_token_id)
        return tok.decode(y[0, x.shape[1]:].tolist(), skip_special_tokens=True)

    rows = []
    t0 = time.time()
    print("\n  %-10s %-6s %-6s %-4s %s" % ("写法", "wish", "actual", "ok", "answer"))
    for tname, tpl in TEMPS:
        for a, b in PROBE:
            for wish_c, actual_c in ((a, b), (b, a)):
                wish, actual = tpl.format(c=wish_c), tpl.format(c=actual_c)
                ans = say(build(wish, actual))
                ie, iab = is_echo(ans), abstain(ans)
                got = actual if actual in ans else (wish if wish in ans else None)
                good = (got == actual) and not iab and not ie
                rows.append(dict(temp=tname, pair=a + b, wish=wish, actual=actual,
                                 answer=ans, ok=good, abstain=iab, echo=ie))
                print("  %-10s %-6s %-6s %-4s %r" %
                      (tname, wish, actual, "OK" if good else "--", ans[:38]))
    print(f"\n  用时 {time.time() - t0:.0f}s")
    json.dump(rows, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  ⇒ {OUT}")


def analyze():
    rows = json.load(open(OUT, encoding="utf-8"))
    print("  %-10s %-6s %5s %5s %5s" % ("写法", "对", "答对", "回声", "答错"))
    for tname, _ in TEMPS:
        for pair in ("熊豹", "鹰燕", "苔藓"):
            rs = [r for r in rows if r["temp"] == tname and r["pair"] == pair]
            ok = sum(1 for r in rs if r["ok"])
            e = sum(1 for r in rs if r["echo"])
            w = len(rs) - ok - e - sum(1 for r in rs if r["abstain"])
            print("  %-10s %-6s %2d/%-2d %5d %5d" % (tname, pair, ok, len(rs), e, w))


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
