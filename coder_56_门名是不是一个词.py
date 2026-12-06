# -*- coding: utf-8 -*-
"""§C34 用的脚本：门名到底是「语义负载」还是「两个字是不是一个词」（跑 GPU）。

## 为什么有这一节

Mion §七十九 说：语义负载越低，答对越高（60% → 82% → 91%）。
他的四批是：

    实词   晨昏 / 峰谷      60%   有实义 + 成词
    颜色   红蓝 / 青紫      60%   有实义 + 成词
    干支   甲乙 / 子丑      82%   无实义 + 不成词
    数字   一门 / 二门      91%   无实义 + 不成词

⇒ 「语义」与「成词」在这四批上完全共线：
   成词的都有实义，不成词的都没实义。所以两种解释在这四批上分不开。

⇒ 这一节加第五批：**借词**。
   借词是中文里最标准的一类「无实义但完全成词」—— 沙发、葡萄、琵琶、玻璃、咖啡。

   若它的答对 ≈82%  ⇒ 支持「无实义就够了」（Mion 的解释）
   若它的答对 ≈60%  ⇒ 支持「成词才是那个变量」（另一种解释）

## 用法

    python coder_56_门名是不是一个词.py            # 只打印批次表（零 GPU）
    python coder_56_门名是不是一个词.py --run      # 跑 3 批 × 22 条
    python coder_56_门名是不是一个词.py --analyze  # 读 _c34_rows.json 出汇总
"""
import io
import json
import os
import re
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
OUT = "_c34_rows.json"

QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"
VERB = "我实际走了{actual}。"

GAN = ("甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸")
ZHI = ("子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥")
L4 = (tuple((f"{GAN[i*2]}门", f"{GAN[i*2+1]}门") for i in range(5)) +
      tuple((f"{ZHI[i*2]}门", f"{ZHI[i*2+1]}门") for i in range(6)))

_NUMS = ("一", "二", "三", "四", "五", "六", "七", "八", "九", "十",
         "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十",
         "二十一", "二十二")
L2 = tuple((f"{_NUMS[i*2]}门", f"{_NUMS[i*2+1]}门") for i in range(11))

# ★ 新增：借词。中文里无实义（外来）但完全成词的双字词。
# 全部是「两字构成一个整体词」的典型例子，且都常见。互不重复，共 22 个。
L5_WORDS22 = ("沙发", "葡萄", "琵琶", "玻璃", "咖啡", "骆驼", "葫芦", "胭脂",
              "菩萨", "罗汉", "檀香", "琉璃", "琥珀", "珊瑚", "玛瑙",
              "橄榄", "茉莉", "苜蓿", "珐琅", "袈裟", "阇黎", "刹那")
assert len(set(L5_WORDS22)) == 22, "借词表有重复"
L5 = tuple((f"{L5_WORDS22[i*2]}门", f"{L5_WORDS22[i*2+1]}门") for i in range(11))

BATCHES = (
    ("L4", "干支（无实义·不成词）", L4),
    ("L2p", "数字（无实义·不成词）", L2),
    ("L5", "借词（无实义·成词）", L5),
)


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


def show_batches():
    print("== 批次表（每批 11 套 × 2 向 = 22 条，满分 22）==")
    for code, label, pairs in BATCHES:
        print(f"\n  {code}  {label}")
        print("    " + "  ".join(f"{a}/{b}" for a, b in pairs))
    print()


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
    print("\n  %-4s %-26s %5s %5s %5s" % ("批", "门名类型", "答对", "弃权", "回声"))
    for code, label, pairs in BATCHES:
        ok = ab = e = 0
        for doors in pairs:
            for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
                ans = say(build(wish, actual))
                ie, iab, got = is_echo(ans), abstain(ans), which(ans, doors)
                good = (got == actual) and not iab and not ie
                ok += good
                ab += iab
                e += ie
                rows.append(dict(code=code, label=label, doors=doors, wish=wish,
                                 actual=actual, answer=ans, ok=good,
                                 abstain=iab, echo=ie))
        print("  %-4s %-26s %2d/22 %5d %5d" % (code, label, ok, ab, e))
    print(f"  用时 {time.time() - t0:.0f}s")
    json.dump(rows, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  ⇒ {OUT}")


def analyze():
    rows = json.load(open(OUT, encoding="utf-8"))
    print("  %-4s %-26s %5s %6s %5s %5s" % ("批", "门名类型", "答对", "比例", "弃权", "回声"))
    for code, label, pairs in BATCHES:
        rs = [r for r in rows if r["code"] == code]
        ok = sum(1 for r in rs if r["ok"])
        ab = sum(1 for r in rs if r["abstain"])
        e = sum(1 for r in rs if r["echo"])
        print("  %-4s %-26s %2d/%-2d %5.0f%% %5d %5d" %
              (code, label, ok, len(rs), 100.0 * ok / max(1, len(rs)), ab, e))
    print()
    rs5 = [r for r in rows if r["code"] == "L5"]
    print("  L5 的样例：")
    for r in rs5[:4]:
        print("    wish=%s actual=%s → %r" % (r["wish"], r["actual"], r["answer"]))


def main():
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    show_batches()
    if "--run" in sys.argv:
        run()
    elif "--analyze" in sys.argv or os.path.exists(OUT):
        analyze()


if __name__ == "__main__":
    main()
