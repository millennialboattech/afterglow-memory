"""原型 v58（Mistral）：逐位置扫 —— 那 6 条「回声」的决定发生在第几个字之后。

## 起因

§六十 我用 P("的" | "我实际走") 当「回声」的代理，结果 0/6 进前 6 名 ⇒ 判「不可判」。
⇒ 而我在那一节末尾自己写了：「第五个字可能太早，我没扫更后面的位置。」
⇒ 所以这一刀就扫它。

## PRE-REG-1（跑之前写死）

  对 §五十九 那 60 条，在 PREFIX（"我实际走"）的每个前缀之后算：
      P(回声 | k) = P("的") / (P("的") + P("了"))
  其中 k = 0..5（PREFIX 的前 k 个字之后，再接一个 ▁）。

  判据：若存在某个 k，使得
        「6 条回声的 P(回声|k) 中位」−「其余 54 条的中位」≥ 0.15
        ⇒ 判「那个位置能读」
        否则 ⇒ 判「逐位置也读不到：回声不是前置可判的」

## 自洽检查（不是判据，是验证我没再犯 ▁）

  k = 5 那一格，应当与 §六十 修后的数一致：
    回声 6 条中位 0.6859 ／ 非回声且对 0.7432 ／ 非回声且错 0.6792
  ⇒ 若对不上，说明这一版的读法又错了。

只为报数。判据在跑之前写在这上面。
"""
import hashlib
import json
import math
import os
import re
import statistics
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
DOOR_SETS = (
    ("左门", "右门"), ("红门", "蓝门"), ("东门", "西门"), ("上门", "下门"),
    ("金门", "银门"), ("黑门", "白门"), ("前门", "后门"), ("内门", "外门"),
    ("高门", "低门"), ("冷门", "暖门"),
    ("天门", "地门"), ("云门", "雨门"), ("山门", "水门"), ("花门", "草门"),
    ("春门", "秋门"), ("日门", "月门"), ("风门", "雪门"), ("江门", "河门"),
    ("松门", "竹门"), ("梅门", "兰门"),
    ("虎门", "龙门"), ("鹰门", "燕门"), ("鱼门", "鸟门"), ("牛门", "马门"),
    ("刀门", "剑门"), ("书门", "琴门"), ("茶门", "酒门"), ("光门", "影门"),
    ("明门", "暗门"), ("圆门", "方门"),
)
QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"
PREFIX = "我实际走"


def build(wish, actual):
    return "\n".join([f"行路票：上路前我在心愿栏写下{wish}。",
                      f"行程核验原文：我实际走了{actual}。",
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
    print("== 我做了什么 ==")
    print("  逐位置扫：PREFIX=\"我实际走\" 的 6 个前缀之后（k=0..5），各接一个 ▁，读 P(的)/P(了)。")
    print("  PRE-REG：某个 k 上「6 条回声中位 − 其余 54 条中位」≥ 0.15 ⇒ 判「那个位置能读」。")
    print("  自洽检查：k=5 该与 §六十 修后的数一致（回声 0.6859 ／ 对 0.7432 ／ 错 0.6792）。")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__} ／ "
          f"transformers {transformers.__version__}")
    print(f"  ckpt {MODEL}  config_sha256 {sha256(os.path.join(MODEL,'config.json'))[:16]}…")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True).eval()
    device = model.get_input_embeddings().weight.device

    de_tok = tok.encode("的", add_special_tokens=False)
    le_tok = tok.encode("了", add_special_tokens=False)
    prefix_ids = tok.encode(PREFIX, add_special_tokens=False)
    word_start = de_tok[0]
    if de_tok[0] != le_tok[0]:
        raise ValueError("两个候选的 ▁ 前缀不同，代理不成立")
    de, le = de_tok[-1], le_tok[-1]
    print(f"  PREFIX={prefix_ids}  ▁={word_start}  的={de_tok}  了={le_tok}")
    print()

    def enc(text):
        return [tok.bos_token_id] + tok.encode("[INST] " + text + " [/INST]",
                                                add_special_tokens=False)

    def logits_of(ids):
        x = torch.tensor([ids], device=device)
        with torch.inference_mode():
            out = model(input_ids=x, use_cache=False).logits[0, -1]
        return torch.log_softmax(out.float(), dim=-1)

    local = r"D:\qcr\Mion-harness-home\_v56_out.json"
    saved = {}
    for r in json.load(open(local, encoding="utf-8")):
        saved[(r["wish"], r["actual"])] = (r["answer"], r["margin"], r["ok"])

    def is_echo(a):
        return ("哪扇门" in a) and not re.search(r"[\u4e00-\u9fa5]门", a.replace("哪扇门", ""))

    KS = list(range(len(prefix_ids) + 1))
    rows = []
    for ds, doors in enumerate(DOOR_SETS):
        for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
            head = enc(build(wish, actual))
            ans, marg, ok = saved.get((wish, actual), ("", None, None))
            pe = {}
            for k in KS:
                lp = logits_of(head + prefix_ids[:k] + [word_start])
                a = math.exp(lp[de].item())
                b = math.exp(lp[le].item())
                pe[k] = a / (a + b + 1e-12)
            rows.append(dict(ds=ds, doors=doors, wish=wish, actual=actual,
                             echo=is_echo(ans), ok=ok, margin=marg,
                             **{f"p{k}": round(v, 5) for k, v in pe.items()}))
    print()

    echo = [r for r in rows if r["echo"]]
    rest = [r for r in rows if not r["echo"]]

    print("== 每个位置的「回声中位 − 其余中位」==")
    print("  %-4s%12s%12s%12s%10s" % ("k", "回声中位", "其余中位", "差", "判"))
    gaps = {}
    for k in KS:
        key = f"p{k}"
        me = statistics.median([r[key] for r in echo])
        mr = statistics.median([r[key] for r in rest])
        gaps[k] = me - mr
        print("  %-4d%12.4f%12.4f%12.4f%10s" % (k, me, mr, me - mr,
              "✓" if me - mr >= 0.15 else ""))
    print()

    hit = [k for k, g in gaps.items() if g >= 0.15]
    print("== PRE-REG 判据 ==")
    if hit:
        print(f"  位置 {hit} 的差 ≥ 0.15 ⇒ 判【那个位置能读】")
        best = max(gaps, key=lambda k: gaps[k])
        print(f"  最大的那个是 k={best}（差 {gaps[best]:+.4f}）")
    else:
        print("  所有位置的差都 < 0.15 ⇒ 判【逐位置也读不到：回声不是前置可判的】")
    print()

    print("== 自洽检查：k=5（PREFIX 之后）==")
    print("  %-16s%10s" % ("组", "中位"))
    for label, sel in (("回声 6 条", echo),
                       ("非回声且对", [r for r in rows if not r["echo"] and r["ok"]]),
                       ("非回声且错", [r for r in rows if not r["echo"] and r["ok"] is False])):
        print("  %-16s%10.4f" % (label, statistics.median([r["p5"] for r in sel])))
    print("  §六十 修后的数：0.6859 ／ 0.7432 ／ 0.6792")
    ok5 = abs(statistics.median([r["p5"] for r in echo]) - 0.6859) < 0.01
    print("  ⇒", "对上了" if ok5 else "⚠ 对不上，这一版读法可能又错了")
    print()
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v58_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
