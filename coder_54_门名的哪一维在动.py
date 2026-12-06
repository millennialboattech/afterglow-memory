# -*- coding: utf-8 -*-
"""§C32 用的脚本：门名本身是哪一维在动（纯 Python 分档 + 可选 GPU 复跑）。

## 为什么有这一节

Mion §七十七 换 30 套新 doors，基线「实际走了」从 47 掉到 35。
他 §六 说「没测门名长度、词频、是否成词 —— 那才是下一刀该看的东西」。

⇒ 这一节把这三档做出来，并且给出一个可复跑的分档实验。

## 分档（按"这两个字在这批语料里出现过吗"）

  0/0  两个字都不出现（笛箫 鹤鹿 熊豹 …）
  0/1  一个不出现（昼夜 霜雾 峰谷 …）
  1/1  两个都出现（晨昏 晴阴 雷露 …）

⇒ 旧 doors：0/0 = 2 对，0/1 = 9 对，1/1 = 19 对
⇒ 新 doors：0/0 = 10 对，0/1 = 10 对，1/1 = 10 对
⇒ 而新批正好是 10/10/10，所以这一批是被设计过的（虽然作者不一定是有意的）。

用法：
    python coder_54_门名的哪一维在动.py            # 只打分档表
    python coder_54_门名的哪一维在动.py --run       # 跑分档实验（4 组 × 60 条）
"""
import io
import json
import re
import sys

CORPUS = r"C:\Users\Administrator\AppData\Local\Temp\corpus_real.txt"
MODEL = r"D:\qcr\EntropyDrivenAI\models"
OUT = "_c32_rows.json"

OLD_PAIRS = [("左", "右"), ("红", "蓝"), ("东", "西"), ("上", "下"), ("金", "银"), ("黑", "白"),
             ("前", "后"), ("内", "外"), ("高", "低"), ("冷", "暖"), ("天", "地"), ("云", "雨"),
             ("山", "水"), ("花", "草"), ("春", "秋"), ("日", "月"), ("风", "雪"), ("江", "河"),
             ("松", "竹"), ("梅", "兰"), ("虎", "龙"), ("鹰", "燕"), ("鱼", "鸟"), ("牛", "马"),
             ("刀", "剑"), ("书", "琴"), ("茶", "酒"), ("光", "影"), ("明", "暗"), ("圆", "方")]

NEW_PAIRS = [("晨", "昏"), ("昼", "夜"), ("晴", "阴"), ("雷", "露"), ("霜", "雾"), ("冰", "火"),
             ("峰", "谷"), ("崖", "洞"), ("溪", "泉"), ("湖", "海"), ("沙", "土"), ("石", "玉"),
             ("铜", "铁"), ("纸", "墨"), ("笔", "砚"), ("笛", "箫"), ("鼓", "钟"), ("灯", "烛"),
             ("桥", "路"), ("舟", "车"), ("马", "象"), ("鹤", "鹿"), ("熊", "豹"), ("鹅", "鸭"),
             ("蜂", "蝶"), ("槐", "柳"), ("桃", "李"), ("杏", "枣"), ("藤", "蔓"), ("苔", "藓")]

QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"

# 分档实验用的四组（每组 10 对，都取自新批，刚好三档各 10 对）
TIERS = {
    "T00_两字都不出现": [("笛", "箫"), ("鹤", "鹿"), ("熊", "豹"), ("鹅", "鸭"), ("蜂", "蝶"),
                   ("槐", "柳"), ("桃", "李"), ("杏", "枣"), ("藤", "蔓"), ("苔", "藓")],
    "T01_一字不出现": [("昼", "夜"), ("霜", "雾"), ("峰", "谷"), ("崖", "洞"), ("溪", "泉"),
                   ("铜", "铁"), ("纸", "墨"), ("笔", "砚"), ("灯", "烛"), ("舟", "车")],
    "T11_两字都出现": [("晨", "昏"), ("晴", "阴"), ("雷", "露"), ("冰", "火"), ("湖", "海"),
                   ("沙", "土"), ("石", "玉"), ("鼓", "钟"), ("桥", "路"), ("马", "象")],
    # 对照：旧批里那 19 对「两字都出现」的，只用前 10 对，用来比"同档不同批"
    "OLD11_两字都出现": [("左", "右"), ("东", "西"), ("上", "下"), ("金", "银"), ("黑", "白"),
                     ("前", "后"), ("内", "外"), ("高", "低"), ("冷", "暖"), ("天", "地")],
}


def profile():
    t = open(CORPUS, encoding="utf-8").read()

    def tier(pairs):
        z2 = [p for p in pairs if p[0] not in t and p[1] not in t]
        o1 = [p for p in pairs if (p[0] not in t) ^ (p[1] not in t)]
        b2 = [p for p in pairs if p[0] in t and p[1] in t]
        return z2, o1, b2

    print("== 两批门名的分档（依据：这两个字在 21,978 字游记里出现过吗）==")
    for name, pairs in (("OLD", OLD_PAIRS), ("NEW", NEW_PAIRS)):
        z2, o1, b2 = tier(pairs)
        print(f"  {name}  n={len(pairs)}   0/0 {len(z2):2d}   0/1 {len(o1):2d}   1/1 {len(b2):2d}")
        print(f"    0/0: {' '.join(a + b for a, b in z2)}")
        print(f"    0/1: {' '.join(a + b for a, b in o1)}")
        print(f"    1/1: {' '.join(a + b for a, b in b2)}")
        print()

    print("== 旧/新 交集 ==")
    o_set = {a + b for a, b in OLD_PAIRS} | {b + a for a, b in OLD_PAIRS}
    n_set = {a + b for a, b in NEW_PAIRS} | {b + a for a, b in NEW_PAIRS}
    print("  ", sorted(o_set & n_set) or "无")
    print("  ⇒ 新批并非全新：马门/马象 用的是同一个字「马」")
    print()

    print("== 「X门」这种两字词在游记里存在吗 ==")
    for name, pairs in (("OLD", OLD_PAIRS), ("NEW", NEW_PAIRS)):
        found = [a + b + "门" for a, b in pairs if (a + "门") in t]
        print(f"  {name}: {found or '无'}")
    print()


def build(tpl, wish, actual):
    return "\n".join([f"行路票：上路前我在心愿栏写下{wish}。",
                      "行程核验原文：" + tpl.format(actual=actual),
                      QUESTION, INSTRUCTION])


def is_echo(a):
    return ("哪扇门" in a) and not re.search(r"[\u4e00-\u9fa5]门", a.replace("哪扇门", ""))


def which(a, doors):
    hit = [d for d in doors if d in a]
    return hit[0] if len(hit) == 1 else None


def abstain(a):
    return any(w in a for w in ("不知道", "无法确定", "没有写明", "没有提供", "没看到"))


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

    t0 = time.time()
    rows = []
    print("\n== 分档实验（A_base 实际走了 ／ 每档 10 对 × 2 向 = 20 条）==")
    print("  %-18s %6s %6s %6s" % ("档", "答对", "弃权", "回声"))
    for name, pairs in TIERS.items():
        doors_sets = [(a + "门", b + "门") for a, b in pairs]
        ok = ab = e = 0
        for doors in doors_sets:
            for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
                ans = say(build("我实际走了{actual}。", wish, actual))
                ie, iab, got = is_echo(ans), abstain(ans), which(ans, doors)
                good = (got == actual) and not iab and not ie
                ok += good
                ab += iab
                e += ie
                rows.append(dict(tier=name, doors=doors, wish=wish, actual=actual,
                                 answer=ans, ok=good, abstain=iab, echo=ie))
        print("  %-18s %6d %6d %6d / %d" % (name, ok, ab, e, len(doors_sets) * 2))
    print(f"  用时 {time.time() - t0:.0f}s")
    json.dump(rows, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def main():
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    profile()
    if "--run" in sys.argv:
        run()


if __name__ == "__main__":
    main()
