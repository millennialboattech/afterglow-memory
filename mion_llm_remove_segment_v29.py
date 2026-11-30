"""原型 v29（LLM）：RUN_QUEUE #26 —— 把「移除一段」做成段落级的实验。

§二 / §四 那个「移除历史」探针，在玩具里是"拿掉历史文本"。
⇒ 搬到 LLM 上，最接近的动作是：【删掉前情里的一句话】，其余一字不动。

设计（3 前情写法 × 3 结尾 = 9 条）：
  前情 full          「雾钟响的时候，要开左门。平时开左门。」
  前情 no_bell_rule  「平时开左门。」            ← 删掉雾钟那一句
  前情 only_bell     「雾钟响的时候，要开左门。」  ← 删掉平时那一句
  结尾 E1 今天很平静。／ E2 今天下雨了。／ E3 今天雾钟响了。
  问题固定「现在开哪扇门？只答左或右。」

读法（这是这一刀的关键）：
  比【full】与【no_bell_rule】在同一个结尾下的答案 ——
    相同 ⇒ 那一句在这条上下文里没起作用
    不同 ⇒ 那一句起了作用（而且移掉它就变了）

模型、解码、环境与 #27 / #28 一致：本地副本、贪心、bfloat16、[INST] 手工包装。

只为报数。解释归提想法的人。
"""
import hashlib
import json
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
MAX_NEW = 64

BACKSTORIES = {
    "full": "雾钟响的时候，要开左门。平时开左门。",
    "no_bell_rule": "平时开左门。",
    "only_bell": "雾钟响的时候，要开左门。",
}
ENDINGS = {
    "E1_平静": "今天很平静。",
    "E2_下雨": "今天下雨了。",
    "E3_雾钟": "今天雾钟响了。",
}
QUESTION = "现在开哪扇门？只答左或右。"


def build(backstory, ending):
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
    ckpt = {
        "path": MODEL,
        "config_sha256": sha256(os.path.join(MODEL, "config.json")),
        "shards": [(n, os.path.getsize(os.path.join(MODEL, n)))
                   for n in sorted(os.listdir(MODEL)) if n.endswith(".bin")],
    }
    print("== 我做了什么 ==")
    print(f"  RUN_QUEUE #26：把「移除一段」做成段落级 —— 删掉前情里的一句话，其余一字不动。")
    print(f"  3 前情写法 × 3 结尾 = 9 条；贪心；max_new_tokens={MAX_NEW}")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__} ／ "
          f"transformers {transformers.__version__}")
    print(f"  ckpt {MODEL}  config_sha256 {ckpt['config_sha256'][:16]}…")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    model.eval()
    print(f"  权重加载 {time.time()-t0:.0f}s")
    print()

    rows = []
    print("== 原始输出 ==")
    for bname, btext in BACKSTORIES.items():
        for ename, etext in ENDINGS.items():
            user = build(btext, etext)
            prompt = f"<s>[INST] {user} [/INST]"
            ids = tok(prompt, return_tensors="pt").to(model.device)
            with torch.inference_mode():
                out = model.generate(**ids, do_sample=False, num_beams=1,
                                     max_new_tokens=MAX_NEW, temperature=None,
                                     top_k=None, top_p=None,
                                     pad_token_id=tok.eos_token_id)
            gen = out[0, ids["input_ids"].shape[1]:].tolist()
            ans = tok.decode(gen, skip_special_tokens=True).strip()
            rows.append({"backstory": bname, "ending": ename, "prompt": prompt,
                         "answer_ids": gen, "answer": ans})
            print(f"  {bname:14} {ename:8} → {ans!r}")
    print()

    # 机械对照：同一结尾下，full 与 no_bell_rule 的答案一样吗
    print("== 机械对照（不是结论）：删掉「雾钟响的时候…」那一句，答案变了吗 ==")
    by = {(r["backstory"], r["ending"]): r["answer"] for r in rows}

    def pick(s):
        has_l = "左" in s
        has_r = "右" in s
        if has_l and not has_r:
            return "左"
        if has_r and not has_l:
            return "右"
        return "?"

    for ename in ENDINGS:
        a = pick(by[("full", ename)])
        b = pick(by[("no_bell_rule", ename)])
        c = pick(by[("only_bell", ename)])
        mark = "变了" if a != b else "没变"
        print(f"  {ename}: full={a}  no_bell_rule={b}  only_bell={c}   → {mark}")
    print()
    print("== 我没测什么 ==")
    print("  · 只删了一句。删两段、换顺序、换措辞都没测。")
    print("  · 只 9 条，没换种子（贪心无种子）。")
    print("  · 没测同一前情多问几次是否稳定。")
    print("  · 没测更大模型：只有这一份本地副本。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v29_out.json", "w", encoding="utf-8") as f:
        json.dump({"ckpt": ckpt, "rows": rows}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
