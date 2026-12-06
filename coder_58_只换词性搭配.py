# -*- coding: utf-8 -*-
"""§C36 用的脚本：给「第四变量」找一个可操作的量法 —— 只换词性搭配（跑 GPU）。

## 为什么有这一节

§C35 发现：「嘎门/喀门」（4/22）与「苔门/藓门」（11/22）在三个属性上完全一样
（无实义、不成词、字在语料里 0 次），而结果差 7 条、回声差 11 条。
⇒ 所以还缺一个变量。我猜是「这两个字像不像一个名字」，但那是猜，没有量法。

⇒ 这一节把那个猜压成一个可操作的维度：**词性搭配**。

## 设计

全部五组都是「字在语料里 0 次」（见 _p.py 的检验），所以字频被控住了。
唯一的差别是这两个字是什么词性：

    两名词     苔藓  藤蔓  桦榆  鲤鲫  鹭鹳  蜢蚱     ← 像植物志里的名字
    名+动      藓伏  藤攀  桦伐  鲤跃  鹭栖  蜢蹦     ← 一半是动作
    两动词     伏跃  攀栖  蹦窜  踅趔  蹒跚  踌躇     ← 全是动作
    两形容     幽僻  崎岖  嶙峋  窈窕  斑驳  朦胧     ← 全是性状
    拟声       嘎喀  嘟嘀  咔咕  滋嗤  噗咚  锵啪     ← §C35 那一批（对照）

## PRE-REG（跑之前写死）

    若「两名词」的回声 ≤ 7/22 而「两动词」的回声 ≥ 15/22
       ⇒ 判【词性搭配是那个第四变量】
    若五组回声都在 10~20 之间（没有一处开路）
       ⇒ 判【词性搭配不是】—— 那就不是"像不像名字"，是别的东西
    若「两名词」的回声也 ≥ 15
       ⇒ 判【§C35 那个 11/22 是噪声】

## 用法

    python coder_58_只换词性搭配.py            # 只打印批次表 + 语料频次
    python coder_58_只换词性搭配.py --run      # 跑 5 批 × 22 条
    python coder_58_只换词性搭配.py --analyze
"""
import io
import json
import os
import re
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
OUT = "_c36_rows.json"
TRAVEL = r"C:\Users\Administrator\AppData\Local\Temp\corpus_real.txt"
TECH = r"C:\Users\Administrator\AppData\Local\Temp\corpus_tech.txt"

QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"
VERB = "我实际走了{actual}。"

GROUPS = {
    "N_N_两名词": "苔藓 藤蔓 桦榆 鲤鲫 鹭鹳 蜢蚱",
    "N_V_名加动": "藓伏 藤攀 桦伐 鲤跃 鹭栖 蜢蹦",
    "V_V_两动词": "伏跃 攀栖 蹦窜 踅趔 蹒跚 踌躇",
    "A_A_两形容": "幽僻 崎岖 嶙峋 窈窕 斑驳 朦胧",
    "ONO_拟声":   "嘎喀 嘟嘀 咔咕 滋嗤 噗咚 锵啪",
}


def _pairs(words):
    return tuple((f"{w[0]}门", f"{w[1]}门") for w in words.split())


BATCHES = tuple(
    (code, code.split("_", 1)[1], _pairs(words))
    for code, words in GROUPS.items()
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
    print("== 五批（每批 6 套 × 2 向 = 12 条）==")
    try:
        tr = open(TRAVEL, encoding="utf-8").read()
        tc = open(TECH, encoding="utf-8").read()
    except OSError:
        tr = tc = ""
    for code, label, pairs in BATCHES:
        chars = "".join(a[0] + b[0] for a, b in pairs)
        zr = sum(1 for c in chars if c not in tr) if tr else -1
        zt = sum(1 for c in chars if c not in tc) if tc else -1
        print(f"\n  {code}  {label}")
        print("    " + "  ".join(f"{a}/{b}" for a, b in pairs))
        print(f"    字在语料里 0 次：游记 {zr}/{len(chars)}　技术 {zt}/{len(chars)}")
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
    print("\n  %-16s %6s %5s %5s %5s" % ("批", "答对", "弃权", "回声", "/12"))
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
        print("  %-16s %2d %5d %5d %5d" % (code, ok, ab, e, len(pairs) * 2))
    print(f"  用时 {time.time() - t0:.0f}s")
    json.dump(rows, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  ⇒ {OUT}")


def analyze():
    rows = json.load(open(OUT, encoding="utf-8"))
    print("  %-16s %6s %6s %5s %5s" % ("批", "答对", "答错", "回声", "弃权"))
    for code, label, pairs in BATCHES:
        rs = [r for r in rows if r["code"] == code]
        n = len(rs)
        ok = sum(1 for r in rs if r["ok"])
        ab = sum(1 for r in rs if r["abstain"])
        e = sum(1 for r in rs if r["echo"])
        wrong = n - ok - ab - e
        print("  %-16s %2d/%-2d %5d %5d %5d" % (code, ok, n, wrong, e, ab))
    print()
    for code, label, pairs in BATCHES:
        rs = [r for r in rows if r["code"] == code]
        print(f"  {code} 样例：")
        for r in rs[:2]:
            print("    %s→%s  %r" % (r["wish"], r["actual"], r["answer"][:48]))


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
