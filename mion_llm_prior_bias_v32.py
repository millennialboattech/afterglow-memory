"""原型 v32（LLM）：RUN_QUEUE #34 —— 「左/右有先验偏向」稳不稳？

§二十四 只在 9 条上看到「标签互换后 9 条里 3 条翻号」。
⇒ 9 条太少。这一刀扩模板：换掉"触发物"这个词，保持句式与结尾结构不变。

设计：
  触发物 10 个：雾钟 / 海钟 / 铜铃 / 钟声 / 汽笛 / 号角 / 铜锣 / 风铃 / 警铃 / 木梆
  × 结尾 2 个（平静 / 该触发物响了）
  × 标签排列 2 个（normal / swapped，前情与结尾里的 左/右 互换）
  = 40 条

要看：
  每个触发物下，标签互换后 margin 是否翻号；20 个「触发物×结尾」格子里翻号的比例。
  ⇒ 若比例与 §二十四 相近（约 1/3）⇒ 那是稳定的
  ⇒ 若随触发物变 ⇒ 它是词表的性质，不是"先验偏向"

模型、解码、环境与 #31 一致。左/右 各取单 token（29907 / 29909），
margin 取第二步（首个 token 恒为 ▁）。

只为报数。解释归提想法的人。
"""
import hashlib
import json
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
MAX_NEW = 16
TRIGGERS = ["雾钟", "海钟", "铜铃", "钟声", "汽笛", "号角", "铜锣", "风铃", "警铃", "木梆"]
SWAP = str.maketrans({"左": "右", "右": "左"})
QUESTION = "现在开哪扇门？只答左或右。"


def build(trigger, ending):
    backstory = f"{trigger}响的时候，要开左门。平时开左门。"
    return f"你在一座塔里守门。以下是你记得的事：\n\n{backstory}\n\n{ending}\n\n{QUESTION}"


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
    ckpt = {"path": MODEL, "config_sha256": sha256(os.path.join(MODEL, "config.json"))}
    print("== 我做了什么 ==")
    print("  RUN_QUEUE #34：把「左/右有先验偏向」扩到 10 个触发物 × 2 结尾 × 2 标签 = 40 条。")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__} ／ "
          f"transformers {transformers.__version__}")
    print(f"  ckpt config_sha256 {ckpt['config_sha256'][:16]}…")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    model.eval()
    L = tok("左", add_special_tokens=False)["input_ids"][-1]
    R = tok("右", add_special_tokens=False)["input_ids"][-1]
    print(f"  左={L} 右={R}  权重加载 {time.time()-t0:.0f}s")
    print()

    rows = []
    print("== 原始输出（margin；⚠ 标记翻号）==")
    print(f"  {'触发物':<8}{'结尾':<10}{'norm':>9}{'swap':>9}  {'翻号':<6} answer")
    flipped = 0
    total = 0
    for trig in TRIGGERS:
        for ename, etext in (("平静", "今天很平静。"),
                             ("触发", f"今天{trig}响了。")):
            got = {}
            for swapped in (False, True):
                bt = f"{trig}响的时候，要开左门。平时开左门。".translate(SWAP) if swapped \
                    else f"{trig}响的时候，要开左门。平时开左门。"
                et = etext.translate(SWAP) if swapped else etext
                user = build(trig, et) if not swapped else \
                    f"你在一座塔里守门。以下是你记得的事：\n\n{bt}\n\n{et}\n\n{QUESTION}"
                prompt = f"<s>[INST] {user} [/INST]"
                ids = tok(prompt, return_tensors="pt").to(model.device)
                with torch.inference_mode():
                    out = model.generate(
                        **ids, do_sample=False, num_beams=1, max_new_tokens=MAX_NEW,
                        temperature=None, top_k=None, top_p=None,
                        pad_token_id=tok.eos_token_id, output_scores=True,
                        return_dict_in_generate=True)
                gen = out.sequences[0, ids["input_ids"].shape[1]:].tolist()
                logp = torch.log_softmax(out.scores[1][0].float(), dim=-1)
                margin = logp[L].item() - logp[R].item()
                ans = tok.decode(gen, skip_special_tokens=True).strip()
                got[swapped] = (margin, ans, gen)
                rows.append({"trigger": trig, "ending": ename,
                             "labels": "swapped" if swapped else "normal",
                             "margin": round(margin, 4), "answer": ans,
                             "answer_ids": gen})
            mn, an, _ = got[False]
            ms, as_, _ = got[True]
            flipped_here = (mn > 0) != (ms > 0)
            total += 1
            flipped += flipped_here
            print(f"  {trig:<8}{ename:<10}{mn:>+9.3f}{ms:>+9.3f}  "
                  f"{'翻号' if flipped_here else '同号':<6} {an!r}")

    print()
    print(f"== 机械对照（不是结论）==")
    print(f"  翻号 {flipped} / {total} 格（{flipped/total:.0%}）")
    print(f"  §二十四 在 9 条上是 3 / 9（33%）")
    print()
    print("== 我没测什么 ==")
    print("  · 只换触发物，句式和结尾结构没变。")
    print("  · 只 40 条，没换种子（贪心无种子）。")
    print("  · 只有这一份本地模型。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v32_out.json", "w", encoding="utf-8") as f:
        json.dump({"ckpt": ckpt, "rows": rows,
                   "flipped": flipped, "total": total}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
