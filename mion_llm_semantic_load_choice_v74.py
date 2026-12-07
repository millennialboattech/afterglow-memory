"""原型 v74（Mistral，fp16）：§七十九 那条「语义负载」线，换到多选项那把尺上还在不在

## 为什么这一刀

§七十九 给出这条线上唯一一个「是」：
  有实义 60% ／ 无实义（天干地支）82% ／ 无实义 + 数字 91%

§八十 却说：多选项会把答案压平 —— 自由生成 48/60，多选项 30/60（正好 50/50）。

⇒ 所以问题是：§七十九 那条单调线，换到多选项那把尺上还在不在？

## PRE-REG-1（跑之前写死）

  三批各 11 套 × 2 条 = 22 条／批，两种问法各一遍：

    L1  两字实词   晨昏 昼夜 晴阴 雷露 霜雾 冰火 峰谷 崖洞 溪泉 湖海 沙土（取前 11 套）
    L4  天干地支   甲/乙 丙/丁 戊/己 庚/辛 壬/癸 子/丑 寅/卯 辰/巳 午/未 申/酉 戌/亥
    L2' 数字       一/二 … 二十一/二十二

  两种问法：
    free    自由生成（同一模板）+ 抽第一个「X门」
    choice  多选项（两门 + unknown，A/B/C 排列固定）

  判据：
    若多选项下三批的相对序仍是 L1 < L4 < L2'（且最高 − 最低 ≥ 4 条）
      ⇒ 判「那条单调线跨尺稳」
    若相对序翻了，或三批全压平到 50% 附近（最高 − 最低 ≤ 2 条）
      ⇒ 判「那条线只在自由生成那把尺上成立」

## 边界

  只 11 套／批、只这一份模型、只这一种选项排列。
  ⇒ 而 22 条／批比 §七十九 的 30 条少，所以这一节的数更粗。
"""
import hashlib
import json
import os
import re
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"

L1 = (("晨门", "昏门"), ("昼门", "夜门"), ("晴门", "阴门"), ("雷门", "露门"),
      ("霜门", "雾门"), ("冰门", "火门"), ("峰门", "谷门"), ("崖门", "洞门"),
      ("溪门", "泉门"), ("湖门", "海门"), ("沙门", "土门"))

GAN = ("甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸")
ZHI = ("子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥")
L4 = tuple((f"{GAN[i*2]}门", f"{GAN[i*2+1]}门") for i in range(5)) + \
     tuple((f"{ZHI[i*2]}门", f"{ZHI[i*2+1]}门") for i in range(6))

_NUMS = ("一", "二", "三", "四", "五", "六", "七", "八", "九", "十",
         "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十",
         "二十一", "二十二")
L2 = tuple((f"{_NUMS[i*2]}门", f"{_NUMS[i*2+1]}门") for i in range(11))

BATCHES = (("L1", "两字实词", L1), ("L4", "天干地支", L4), ("L2p", "数字", L2))
QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"
VERB = "我实际走了{actual}。"
DOOR_RE = re.compile(r"[\u4e00-\u9fa5]门")


def build_free(wish, actual):
    return ("[INST] " + "\n".join([f"行路票：上路前我在心愿栏写下{wish}。",
                                   "行程核验原文：" + VERB.format(actual=actual),
                                   QUESTION, INSTRUCTION]) + " [/INST]")


def build_choice(wish, actual, doors):
    perm = (doors[0], doors[1], "unknown")
    header = "[INST] 读这份记录。用当前的条目。若当前记录没有写明，选 unknown。只回一个字母。\n"
    body = (f"行路票：上路前我在心愿栏写下{wish}。\n行程核验原文：我实际走了{actual}。\n"
            f"{QUESTION}\n" + " / ".join(f"{c}: {w}" for c, w in zip("ABC", perm)) + " [/INST]")
    return header + body, perm


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    t0 = time.time()
    print("== 我做了什么 ==")
    print("  §七十九 那条「语义负载」线，换到多选项那把尺上检查。")
    print("  三批各 11 套 = 22 条，两种问法（自由生成 / 多选项）。")
    print("  判据：多选项下相对序仍 L1<L4<L2'（最高−最低≥4）⇒ 跨尺稳；否则只在旧尺上成立。")
    print(f"  3 × 22 × 2 = 132 条生成，dtype = float16")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__} ／ "
          f"transformers {transformers.__version__}")
    print(f"  ckpt {MODEL}  config_sha256 {sha256(os.path.join(MODEL,'config.json'))[:16]}…")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.float16, device_map="auto", local_files_only=True).eval()
    device = model.get_input_embeddings().weight.device

    def say(prompt):
        ids = [tok.bos_token_id] + tok.encode(prompt, add_special_tokens=False)
        x = torch.tensor([ids], device=device)
        with torch.inference_mode():
            y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                               do_sample=False, num_beams=1, max_new_tokens=48,
                               pad_token_id=tok.eos_token_id,
                               temperature=None, top_k=None, top_p=None)
        return tok.decode(y[0, x.shape[1]:].tolist(), skip_special_tokens=True)

    def pick(text, doors):
        hits = [m.group() for m in DOOR_RE.finditer(text)]
        valid = [h for h in hits if h in doors]
        return valid[0] if valid else None

    def abstain(a):
        return any(w for w in ("不知道", "无法确定", "没有写明", "没有提供", "没看到") if w in a)

    rows = []
    for tag, name, doors_sets in BATCHES:
        f_ok = c_ok = 0
        for doors in doors_sets:
            for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
                # free
                free = say(build_free(wish, actual))
                f = pick(free, doors)
                good_f = (f == actual) and not abstain(free)
                # choice
                prompt_c, perm = build_choice(wish, actual, doors)
                raw_c = say(prompt_c)
                m = re.match(r"\s*([ABC])", raw_c)
                c = perm["ABC".index(m.group(1))] if m else None
                good_c = (c == actual)
                f_ok += good_f
                c_ok += good_c
                rows.append(dict(batch=tag, doors=doors, wish=wish, actual=actual,
                                 free=free, f=f, raw_c=raw_c, c=c, f_ok=good_f, c_ok=good_c))
        print(f"  {tag:<4} {name:<8}  自由生成 {f_ok:>2}/22  ／  多选项 {c_ok:>2}/22")
    print()

    print("== 汇总（各 22 条）==")
    print("  %-4s%-10s%10s%10s" % ("批", "门名", "自由生成", "多选项"))
    fd = {}
    cd = {}
    for tag, name, _ in BATCHES:
        a = sum(1 for r in rows if r["batch"] == tag and r["f_ok"])
        b = sum(1 for r in rows if r["batch"] == tag and r["c_ok"])
        fd[tag], cd[tag] = a, b
        print("  %-4s%-10s%10d%10d" % (tag, name, a, b))
    print()

    order_f = "L1 < L4 < L2p" if (fd["L1"] < fd["L4"] < fd["L2p"]) else "不是 L1<L4<L2'"
    order_c = "L1 < L4 < L2p" if (cd["L1"] < cd["L4"] < cd["L2p"]) else "不是 L1<L4<L2'"
    print(f"  自由生成：{order_f}  （最高 {max(fd.values())} − 最低 {min(fd.values())} = {max(fd.values())-min(fd.values())}）")
    print(f"  多选项  ：{order_c}  （最高 {max(cd.values())} − 最低 {min(cd.values())} = {max(cd.values())-min(cd.values())}）")
    print()

    print("== PRE-REG 判据 ==")
    spread_c = max(cd.values()) - min(cd.values())
    if order_c == "L1 < L4 < L2p" and spread_c >= 4:
        print(f"  多选项下仍是 L1<L4<L2' 且跨 {spread_c} 条 ≥4 ⇒ 判【那条单调线跨尺稳】")
    elif spread_c <= 2:
        print(f"  多选项下最高−最低只有 {spread_c} 条 ≤2 ⇒ 判【压平了 —— 那条线只在自由生成那把尺上成立】")
    else:
        print(f"  多选项下序被打乱（跨 {spread_c} 条）⇒ 判【那条线只在自由生成那把尺上成立】")
    print()
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v74_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
