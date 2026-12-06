# -*- coding: utf-8 -*-
"""§C35 用的脚本：随机音节门名 —— 把「不成词」和「无实义」真正分开（跑 GPU）。

## 为什么有这一节

Mion §七十九 §六 自己写了没做的那一条：
    「没测『无实义 + 非序列』的第三种（如随机音节）。」

⇒ 而现在我们已经有一排档，但它们「无实义」和「不成词」总是绑在一起：

    批            有实义   成词   整词在语料里
    借词（沙发）   否      是     0 次        §C34: 73%
    真生字（苔藓） 否      否     0 次        §C32: 55%
    干支（甲）     否      否     常见字       §七十九: 82%
    数字（一）     否      否     常见字       §七十九: 91%

⇒ 随机音节（「嘎门 / 喀门」）是第五格：
    否（无实义）· 否（不成词）· 0 次（语料里没有）

⇒ 它和「真生字（苔藓）」在三个属性上完全一样。
⇒ 所以它俩的差，就是**「这两个字是不是汉字」**这一个变量。

   若随机音节 ≈ 55% ⇒ 说明「是不是真汉字」不重要，只要"整词没见过"就掉。
   若随机音节 ≈ 90% ⇒ 说明"见过这个字本身"才是那个变量。

## 用法

    python coder_57_随机音节门名.py            # 只打印批次表（零 GPU）
    python coder_57_随机音节门名.py --run      # 跑 4 批
    python coder_57_随机音节门名.py --analyze  # 读 _c35_rows.json 出汇总
"""
import io
import json
import os
import re
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
OUT = "_c35_rows.json"

QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"
VERB = "我实际走了{actual}。"

# ★ 随机音节：取两个不构成词、也无实义、但拼写像中文的双字
# 用「嘎 / 喀 / 嘟 / 嘀 / 咔 / 咕 / 滋 / 嗤 / 噗 / 咕 / 咚 / 锵 …」这类拟声字
# ⚠ 这些字本身是汉字（语料里也常见），但它们两两组合不成词。
ONO22 = ("嘎", "喀", "嘟", "嘀", "咔", "咕", "滋", "嗤",
         "噗", "咕", "咚", "锵", "啪", "唰", "哐", "啷",
         "嗡", "咻", "哔", "叭", "嘎", "喳")
# 去重后不够 22 个，补几个
ONO22 = ("嘎", "喀", "嘟", "嘀", "咔", "咕", "滋", "嗤",
         "噗", "咚", "锵", "啪", "唰", "哐", "啷",
         "嗡", "咻", "哔", "叭", "喳", "吱", "呀")
assert len(set(ONO22)) == 22, "拟声字表有重复: %s" % (len(set(ONO22)),)
L6 = tuple((f"{ONO22[i*2]}门", f"{ONO22[i*2+1]}门") for i in range(11))

# 对照批（复用 §C32 / §C34 的定义）
RARE22 = ("笛箫 鹤鹿 熊豹 鹅鸭 蜂蝶 槐柳 桃李 杏枣 藤蔓 苔藓".replace(" ", ""))
RARE_PAIRS = [("笛", "箫"), ("鹤", "鹿"), ("熊", "豹"), ("鹅", "鸭"), ("蜂", "蝶"),
              ("槐", "柳"), ("桃", "李"), ("杏", "枣"), ("藤", "蔓"), ("苔", "藓")]
LOAN22 = ("沙发", "葡萄", "琵琶", "玻璃", "咖啡", "骆驼", "葫芦", "胭脂",
          "菩萨", "罗汉", "檀香", "琉璃", "琥珀", "珊瑚", "玛瑙",
          "橄榄", "茉莉", "苜蓿", "珐琅", "袈裟", "阇黎", "刹那")

GAN = ("甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸")
ZHI = ("子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥")
GANZHI = (tuple((f"{GAN[i*2]}门", f"{GAN[i*2+1]}门") for i in range(5)) +
          tuple((f"{ZHI[i*2]}门", f"{ZHI[i*2+1]}门") for i in range(6)))

BATCHES = (
    ("L6", "随机音节（拟声·不成词·0次）", L6),
    ("L3", "真生字（苔藓·不成词·0次）", tuple((f"{a}门", f"{b}门") for a, b in RARE_PAIRS)),
    ("L5", "借词（沙发·成词·0次）", tuple((f"{LOAN22[i*2]}门", f"{LOAN22[i*2+1]}门") for i in range(11))),
    ("L4", "干支（甲·不成词·字常见）", GANZHI),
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
    print("== 四批（每批 11 套 × 2 向 = 22 条，满分 22）==")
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
    print("\n  %-4s %-30s %6s %5s %5s" % ("批", "类型", "答对", "弃权", "回声"))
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
        print("  %-4s %-30s %2d/22 %5d %5d" % (code, label, ok, ab, e))
    print(f"  用时 {time.time() - t0:.0f}s")
    json.dump(rows, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  ⇒ {OUT}")


def analyze():
    rows = json.load(open(OUT, encoding="utf-8"))
    print("  %-4s %-30s %6s %6s %5s %5s" % ("批", "类型", "答对", "比例", "弃权", "回声"))
    for code, label, pairs in BATCHES:
        rs = [r for r in rows if r["code"] == code]
        ok = sum(1 for r in rs if r["ok"])
        ab = sum(1 for r in rs if r["abstain"])
        e = sum(1 for r in rs if r["echo"])
        print("  %-4s %-30s %2d/%-2d %5.0f%% %5d %5d" %
              (code, label, ok, len(rs), 100.0 * ok / max(1, len(rs)), ab, e))
    print()
    for code in ("L6", "L3"):
        rs = [r for r in rows if r["code"] == code]
        print(f"  {code} 样例：")
        for r in rs[:3]:
            print("    %s→%s  %r" % (r["wish"], r["actual"], r["answer"][:50]))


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
