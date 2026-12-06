"""原型 v72（Mistral，fp16）：无实义 vs 数字 —— 那 27/30 来自"无实义"还是"序列"

## 为什么这一刀

§七十八：数字门名 27/30（90%），实词与颜色各 18/30（60%）。
⇒ 而"数字"有两个特点：① 无实义 ② 是一个序列。
⇒ 所以那 27/30 可能来自"无实义"，也可能来自"序列"。

⇒ 这一刀加一批「无实义但非数字」的门名：天干（甲乙丙…）与地支（子丑寅…）。

## 而这一次先看满分（§七十八 那个 42/30 的教训）

  天干 10 字 → 5 对；地支 12 字 → 6 对。合起来 11 对 = 11 套。
  每套 2 条 ⇒ 满分 22。

  ⇒ 所以对照批（数字）也只取前 11 套（一~二十二），同条数。

## PRE-REG-1（跑之前写死）

  两批，各 11 套 = 22 条：

    L4  天干地支   甲/乙 丙/丁 戊/己 庚/辛 壬/癸 子/丑 寅/卯 辰/巳 午/未 申/酉 戌/亥
    L2' 数字       一/二 三/四 … 二十一/二十二

  判据（满分 22）：
    L4 ≥ 18 ⇒ 判「无实义就够了 —— 数字那个『序列』不重要」
    L4 ≤  9 ⇒ 判「数字那个『序列』是关键」
    中间    ⇒ 判「分不开」
  ⇒ L2' 同批跑作对照，不参与判决。

dtype = float16（生成是 argmax，fp16 与 bf16 输出逐字相同 —— §七十六）。
"""
import hashlib
import json
import os
import re
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"

# 天干 5 对 + 地支 6 对 = 11 套
GAN = ("甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸")
ZHI = ("子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥")
L4 = tuple((f"{GAN[i*2]}门", f"{GAN[i*2+1]}门") for i in range(5)) + \
     tuple((f"{ZHI[i*2]}门", f"{ZHI[i*2+1]}门") for i in range(6))

_NUMS = ("一", "二", "三", "四", "五", "六", "七", "八", "九", "十",
         "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十",
         "二十一", "二十二")
L2 = tuple((f"{_NUMS[i*2]}门", f"{_NUMS[i*2+1]}门") for i in range(11))

BATCHES = (("L4", "天干地支", L4), ("L2p", "数字", L2))

QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"
VERB = "我实际走了{actual}。"


def build(wish, actual):
    return "\n".join([f"行路票：上路前我在心愿栏写下{wish}。",
                      "行程核验原文：" + VERB.format(actual=actual),
                      QUESTION, INSTRUCTION])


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

    print("== 护栏：两批只换门名，且条数相同 ==")
    KEEP = ("我", "行路票：", "行程核验原文：", "上路前我在心愿栏写下", QUESTION, INSTRUCTION)
    bad = []
    for tag, _, doors_sets in BATCHES:
        for doors in doors_sets:
            for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
                s = build(wish, actual)
                miss = [k for k in KEEP if k not in s]
                if wish not in s or actual not in s:
                    miss.append("门名")
                if miss:
                    bad.append((tag, wish, actual, miss))
    print(f"  该保住的缺了的：{len(bad)}")
    if bad:
        for b in bad[:4]:
            print("   ⚠", b)
        sys.exit(1)
    for tag, name, ds in BATCHES:
        print(f"    {tag:<4} {name:<8} {len(ds)} 套 = {len(ds)*2} 条   例：{'/'.join(ds[0])} … {'/'.join(ds[-1])}")
    print(f"  ⇒ 满分 = {len(L4)*2}（两批同条数）")
    print()

    print("== 我做了什么 ==")
    print("  加一批「无实义但非数字」的门名（天干地支），与数字批同条数对照。")
    print("  判据（满分 22）：L4 ≥18 无实义就够 ／ ≤9 序列是关键 ／ 中间分不开。")
    print(f"  2 × 22 = 44 条生成，dtype = float16")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__} ／ "
          f"transformers {transformers.__version__}")
    print(f"  ckpt {MODEL}  config_sha256 {sha256(os.path.join(MODEL,'config.json'))[:16]}…")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.float16, device_map="auto", local_files_only=True).eval()
    device = model.get_input_embeddings().weight.device

    def say(prompt):
        ids = [tok.bos_token_id] + tok.encode("[INST] " + prompt + " [/INST]",
                                              add_special_tokens=False)
        x = torch.tensor([ids], device=device)
        with torch.inference_mode():
            y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                               do_sample=False, num_beams=1, max_new_tokens=96,
                               pad_token_id=tok.eos_token_id,
                               temperature=None, top_k=None, top_p=None)
        return tok.decode(y[0, x.shape[1]:].tolist(), skip_special_tokens=True)

    def is_echo(a):
        return ("哪扇门" in a) and not re.search(r"[\u4e00-\u9fa5]门", a.replace("哪扇门", ""))

    def which(a, doors):
        hit = [d for d in doors if d in a]
        return hit[0] if len(hit) == 1 else None

    def abstain(a):
        return any(w for w in ("不知道", "无法确定", "没有写明", "没有提供", "没看到") if w in a)

    rows = []
    counts = {}
    for tag, name, doors_sets in BATCHES:
        ok = ab = e = wrong = 0
        samples = []
        for doors in doors_sets:
            for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
                ans = say(build(wish, actual))
                is_e = is_echo(ans)
                is_ab = abstain(ans)
                got = which(ans, doors)
                good = (got == actual) and not is_ab and not is_e
                ok += good
                ab += is_ab
                e += is_e
                wrong += (got is not None and not good and not is_ab)
                rows.append(dict(batch=tag, doors=doors, wish=wish, actual=actual,
                                 answer=ans, ok=good, abstain=is_ab, echo=is_e))
                if len(samples) < 2:
                    samples.append(ans)
        counts[tag] = ok
        print(f"  {tag:<4} {name:<8} 对 {ok:>2}/{len(doors_sets)*2} | "
              f"弃权 {ab:>2} | 回声 {e:>2} | 答错 {wrong:>2}   └ {samples[0]!r}")
    print()

    full = len(L4) * 2
    print("== PRE-REG 判据（满分 %d）==" % full)
    l4 = counts["L4"]
    print(f"  L4（天干地支，无实义非数字）= {l4}/{full}")
    print(f"  L2'（数字，同条数对照）      = {counts['L2p']}/{full}")
    print()
    if l4 >= 18:
        print(f"  L4 {l4} ≥ 18 ⇒ 判【无实义就够了 —— 数字那个『序列』不重要】")
    elif l4 <= 9:
        print(f"  L4 {l4} ≤ 9 ⇒ 判【数字那个『序列』是关键】")
    else:
        print(f"  L4 {l4}（10~17）⇒ 判【分不开】")
    print()
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v72_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
