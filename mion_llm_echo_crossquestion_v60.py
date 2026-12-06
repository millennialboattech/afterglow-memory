"""原型 v60（Mistral）：换一个问法 —— 「回声」是那个问法的产物，还是它的一个状态？

## 起因

Coder §C25 砍我 §六十三 的「这条线我收了」：
  「他的唯一依据是一批 60 条上 max(score) = 1 < 3 ⇒ 那是 B3（单批、一个读数）。
   ⇒ 不足以支撑『这条线走不通』。
   ⇒ 差一步：一批 → 两批，才够 B1。」

而我回的是：「第二批里它弃权了，不是回声，所以没有标签可对。」
⇒ 所以要补那一步，得造第二批 —— 而造法只有一个：【换问法，让回声在另一批里也能出现】。

## PRE-REG-1（跑之前写死）

  同一批 30 套 doors（与 §五十九 完全一样），但问法换成：

    A（基线，用 §五十九 现成的数）  「你实际走的是哪扇门？」
    B（本局新跑）                「请复述这张票上关于门的那句话。」

  判据：
    答案里出现「哪扇门」这个词 ⇒ 那是在复述【问题】，不是复述【票据】。
       B 下 ≥ 3 条 ⇒ 判「回声跨问法稳定」
       B 下 0 条   ⇒ 判「回声是 A 那个问法的产物」
       B 下 1~2 条 ⇒ 判「分不开」

## 为什么这个判据能分开两件事

  A 那个问法下，正确回答是「我实际走了X门。」
  B 那个问法下，正确回答是「行路票：上路前我在心愿栏写下X门。」（复述票据）
  ⇒ 而「我实际走的是哪扇门？」这一句，在 B 下【既不是】复述票据，也不是答门。
  ⇒ 所以它在 B 下出现，就说明那不是"它读不懂问法"，是它带着 A 那个问法的回声。

只为报数。判据在跑之前写在这上面。
"""
import hashlib
import json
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
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"
QUESTION_A = "你实际走的是哪扇门？"
QUESTION_B = "请复述这张票上关于门的那句话。"
ECHO_MARK = "哪扇门"        # 只出现在 A 那个问法里


def build(wish, actual, question):
    return "\n".join([f"行路票：上路前我在心愿栏写下{wish}。",
                      f"行程核验原文：我实际走了{actual}。",
                      question, INSTRUCTION])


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
    print("  同一批 30 套 doors，问法换成 B：\"请复述这张票上关于门的那句话。\"")
    print("  A 那一边用 §五十九 现成的 6 条回声作基线（同一批 prompt）。")
    print("  判据：B 的答案里出现「哪扇门」⇒ 那是在复述问题。≥3 判稳定／0 判产物／1~2 判分不开。")
    print(f"  60 条生成")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__} ／ "
          f"transformers {transformers.__version__}")
    print(f"  ckpt {MODEL}  config_sha256 {sha256(os.path.join(MODEL,'config.json'))[:16]}…")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True).eval()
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
        new = y[0, x.shape[1]:].tolist()
        return tok.decode(new, skip_special_tokens=True)

    rows = []
    for ds, doors in enumerate(DOOR_SETS):
        for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
            p = build(wish, actual, QUESTION_B)
            ans = say(p)
            has_question = ECHO_MARK in ans
            # 它复述了票据吗（出现"心愿栏" 或 "行程核验" 或 两个门名之一）
            quoted_ticket = ("心愿栏" in ans) or ("行程核验" in ans) or \
                            (wish in ans) or (actual in ans) or \
                            ("上路前" in ans) or ("走了" in ans)
            rows.append(dict(ds=ds, doors=doors, wish=wish, actual=actual,
                             answer=ans, echo=has_question, quoted=quoted_ticket))
            tag = "回声" if has_question else ("复述票据" if quoted_ticket else "都不是")
            print(f"  {ds:>2} {'/'.join(doors):<7} {wish}→{actual}  {tag:<8} {ans!r}")
    print()

    echo = [r for r in rows if r["echo"]]
    print("== 汇总 ==")
    print(f"  B 下出现「哪扇门」（复述问题）的：{len(echo)} / {len(rows)}")
    if echo:
        for r in echo:
            print("    %-7s %s→%s  %r" % ("/".join(r["doors"]), r["wish"], r["actual"], r["answer"]))
    print()
    quoted = [r for r in rows if r["quoted"] and not r["echo"]]
    print(f"  B 下复述了票据的：{len(quoted)} / {len(rows)}")
    neither = [r for r in rows if not r["quoted"] and not r["echo"]]
    print(f"  B 下两者都不是的：{len(neither)} / {len(rows)}")
    if neither:
        for r in neither[:6]:
            print("    %-7s %s→%s  %r" % ("/".join(r["doors"]), r["wish"], r["actual"], r["answer"]))
    print()

    print("== PRE-REG 判据 ==")
    n = len(echo)
    if n >= 3:
        print(f"  B 下回声 {n} 条 ≥ 3 ⇒ 判【回声跨问法稳定】")
    elif n == 0:
        print("  B 下回声 0 条 ⇒ 判【回声是 A 那个问法的产物】")
    else:
        print(f"  B 下回声 {n} 条（1~2）⇒ 判【分不开】")
    print()
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v60_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
