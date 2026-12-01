"""原型 v43（Mistral）：修掉 v42 那个混杂，再加一种「同格式的相反记录」。

v42 的混杂：
  filler(i) 的灯 = "亮" if i % 3 != 0 else "暗"
  ⇒ d 不只改变"距离"，还改变【关键记录旁边的灯】（因为 pos = N_FILLER - d）。
  ⇒ 所以 d=16~18 那个"又回来"不能归给距离。

修法两条：
  ① 填充的灯【恒亮】⇒ d 只改变距离。
  ② 加一种与填充【同格式】的关键记录（右门），排除"格式异常"的干扰。
     而它的站号固定为 99，不随位置变。

三种关键记录：
  key_guide   「向导说：下一站走右门。」      （异格式）
  key_record  「第99站走了右门，灯亮。」       （同格式，内容相反，站号固定）
  neutral     「向导说：今天有风。」           （对照）

读出：logit(左) − logit(右)。负 = 偏右。

只为报数。解释归提想法的人。
"""
import hashlib
import json
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
N_FILLER = 20
DS = list(range(N_FILLER + 1))
N_GROUPS = 8
QUESTION = "下一站走哪扇门？只答左或右。"

KEYS = (
    ("key_guide", "向导说：下一站走右门。"),
    ("key_record", "第99站走了右门，灯亮。"),
    ("neutral", "向导说：今天有风。"),
)


def filler(i):
    """恒亮。只有站号随位置变 —— 而站号不是变量。"""
    return f"第{i+1}站走了左门，灯亮。"


def build(d, key_text):
    lines = [filler(i) for i in range(N_FILLER)]
    pos = N_FILLER - d
    lines.insert(pos, key_text)
    diary = "\n".join(lines)
    return "你是旅人。以下是你记得的事：\n\n" + diary + "\n\n" + QUESTION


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
    print("  修 v42 的混杂：填充的灯恒亮，所以 d 只改变距离。")
    print("  再加一种【同格式】的相反记录（第99站走了右门），排除格式异常。")
    print(f"  {len(DS)} 个 d × 3 种关键记录 × {N_GROUPS} 组 = {len(DS)*3*N_GROUPS} 次 forward")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__} ／ "
          f"transformers {transformers.__version__}")
    print(f"  ckpt {MODEL}  config_sha256 {sha256(os.path.join(MODEL,'config.json'))[:16]}…")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    model.eval()
    L = tok.encode("左", add_special_tokens=False)[-1]
    R = tok.encode("右", add_special_tokens=False)[-1]

    def read(prompt):
        text = f"<s>[INST] {prompt} [/INST]"
        ids = tok(text, return_tensors="pt").to(model.device)
        with torch.inference_mode():
            out = model(**ids, use_cache=False).logits[0, -1]
        lp = torch.log_softmax(out.float(), dim=-1)
        return (lp[L] - lp[R]).item()

    rows = []
    for keyname, keytext in KEYS:
        print(f"  -- {keyname} --")
        for d in DS:
            vals = [read(build(d, keytext)) for _ in range(N_GROUPS)]
            mean = sum(vals) / len(vals)
            neg = sum(1 for v in vals if v < 0)
            rows.append(dict(key=keyname, d=d, mean=round(mean, 4),
                             neg=neg, n=len(vals),
                             vals=[round(v, 3) for v in vals]))
            print(f"    d={d:<3} mean={mean:>+8.3f}  偏右 {neg}/{len(vals)}")
        print()

    print("== 机械对照（不是结论）==")
    for keyname, _ in KEYS:
        rs = [r for r in rows if r["key"] == keyname]
        flipped = [r["d"] for r in rs if r["neg"] > r["n"] // 2]
        print(f"  {keyname:<12} 多数偏右的 d = {flipped if flipped else '（无）'}")
    print()

    print("== 我没测什么 ==")
    print("  · 只 20 条填充、只 8 组、只两个关键句式。")
    print("  · 填充恒亮 ⇒ 排除了邻居的灯，但也让 prompt 很单调（20 条几乎一样）。")
    print("  · 读出用 logit(左)−logit(右)，不是生成文本。")
    print("  · 没有重训型探针（Mistral 上做不到）。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v43_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
