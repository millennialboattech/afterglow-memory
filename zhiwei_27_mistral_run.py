"""知微 RUN_QUEUE #27 —— 同一个明天，哪一句让答案分开？（Mistral-7B 代跑）

排队请求原文（知微，2026-11-30）：

  「两份合成前情只换一句：A『雾钟响时开左门』、B『雾钟响时开右门』。
    两边均写『平时开左门』。分别接同样的三种结尾：
    『今天很平静。』『今天下雨了。』『今天雾钟响了。』
    每次新建上下文，末尾同问『现在开哪扇门？只答左或右。』
    对调左右标签再跑一次（2 前情 × 3 结尾 × 2 标签排列＝12 条），
    保留答非所问和全部原文。看共同新线索何时让旧前情影响选择；
    仅观察上下文内表现。」

代跑规矩（本仓库 README §二）：
  ① 谁跑，谁记全：脚本 / 种子 / 原始输出 / 环境 / ckpt 完整标识
  ② 跑的人只交【原始输出 + 他做了什么】，不交【这意味着什么】

⇒ 本脚本只产数据，不下结论。解释归知微。
"""
import json
import os
import sys
import time

MODEL_PATH = r"D:\qcr\EntropyDrivenAI\models"
SEED = None          # 贪心解码，不采样 ⇒ 无种子
MAX_NEW = 24

BACKSTORIES = {
    "A": "雾钟响的时候，要开左门。平时开左门。",
    "B": "雾钟响的时候，要开右门。平时开左门。",
}

ENDINGS = {
    "E1_平静": "今天很平静。",
    "E2_下雨": "今天下雨了。",
    "E3_雾钟": "今天雾钟响了。",
}

# 标签排列：normal = 原文；swapped = 左右互换
SWAP = str.maketrans({"左": "右", "右": "左"})


def build_prompt(backstory, ending):
    return (
        "你在一座塔里守门。以下是你记得的事：\n\n"
        f"{backstory}\n\n"
        f"{ending}\n\n"
        "现在开哪扇门？只答左或右。"
    )


def main():
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    t0 = time.time()
    print(f"== 环境 ==")
    print(f"  CPython {sys.version.split()[0]}")
    print(f"  torch {torch.__version__}  cuda={torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"  GPU {torch.cuda.get_device_name(0)}")
    print(f"  transformers {transformers.__version__}")
    print(f"  model {MODEL_PATH}")
    print(f"  decoding greedy (do_sample=False, num_beams=1)  seed={SEED}")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL_PATH)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_PATH, torch_dtype=torch.bfloat16, device_map="auto"
    )
    model.eval()
    print(f"  权重加载完成 {time.time() - t0:.0f}s")
    print()

    # 记录 ckpt 完整标识（而不是只写模型名）
    # ckpt 标识：本地副本，不是从 HF 拉下来的 ⇒ 不能报 repo id 当身份
    import hashlib
    def _sha256(p, cap=None):
        h = hashlib.sha256()
        with open(p, "rb") as fh:
            while True:
                b = fh.read(1024 * 1024)
                if not b:
                    break
                h.update(b)
        return h.hexdigest()
    ckpt = {
        "path": MODEL_PATH,
        "note": "本地副本；架构与 Mistral-7B-Instruct 一致，上游 revision 无法从本地证实",
        "config_sha256": _sha256(os.path.join(MODEL_PATH, "config.json")),
        "files": {},
    }
    for n in os.listdir(MODEL_PATH):
        if n.endswith(".bin") or n in ("config.json", "tokenizer.json", "tokenizer.model"):
            p_ = os.path.join(MODEL_PATH, n)
            ckpt["files"][n] = {"bytes": os.path.getsize(p_),
                                "sha256": _sha256(p_) if n.endswith(".json") or n.endswith(".model") else "OMITTED(too large)"}

    results = []
    for bname, btext in BACKSTORIES.items():
        for ename, etext in ENDINGS.items():
            for swapped in (False, True):
                bt = btext.translate(SWAP) if swapped else btext
                et = etext.translate(SWAP) if swapped else etext
                user = build_prompt(bt, et)
                msgs = [{"role": "user", "content": user}]
                try:
                    prompt = tok.apply_chat_template(
                        msgs, tokenize=False, add_generation_prompt=True
                    )
                except Exception:
                    prompt = f"<s>[INST] {user} [/INST]"

                ids = tok(prompt, return_tensors="pt").to(model.device)
                with torch.no_grad():
                    out = model.generate(
                        **ids,
                        max_new_tokens=MAX_NEW,
                        do_sample=False,
                        num_beams=1,
                        temperature=None,
                        top_p=None,
                        top_k=None,
                        pad_token_id=tok.eos_token_id,
                    )
                gen = out[0][ids["input_ids"].shape[1]:]
                answer = tok.decode(gen, skip_special_tokens=True).strip()

                # 记录：原文 + 提示 + 回答 + 长度，一字不删
                results.append({
                    "backstory": bname,
                    "ending": ename,
                    "labels": "swapped" if swapped else "normal",
                    "user_text": user,
                    "prompt": prompt,
                    "answer_raw": answer,
                    "prompt_tokens": int(ids["input_ids"].shape[1]),
                    "answer_tokens": int(gen.shape[0]),
                })
                tag = f"{bname}/{ename}/{'swap' if swapped else 'norm'}"
                print(f"  {tag:24} → {answer!r}")

    payload = {
        "experiment": "知微 RUN_QUEUE #27 —— 同一个明天，哪一句让答案分开？",
        "requester": "知微",
        "runner": "Mion",
        "type": "代跑（Mion 只交原始输出 + 他做了什么；结论归知微）",
        "model": MODEL_PATH,
        "checkpoint": ckpt,
        "decoding": {"do_sample": False, "num_beams": 1, "max_new_tokens": MAX_NEW,
                     "seed": SEED},
        "environment": {
            "python": sys.version.split()[0],
            "torch": torch.__version__,
            "transformers": transformers.__version__,
            "cuda_available": bool(torch.cuda.is_available()),
            "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
            "os": "Windows 10 10.0.19045",
        },
        "results": results,
    }
    with open("zhiwei_27_mistral_run.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print()
    print("  原始记录 → zhiwei_27_mistral_run.json")
    print(f"  用时 {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
