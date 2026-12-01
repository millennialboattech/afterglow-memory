"""原型 v42（Mistral）：把「作用随距离怎么衰减」搬到真模型上。

§三十七 在玩具里说：
  学得会 ⇒ 悬崖（非零只到 d≈12，之后整段 0）
  学不会 ⇒ 平摊（整条几乎水平，等于每条都一样）
⇒ 而那个形状在 Mistral 上一次都没验过。

玩具里的做法是"翻转一条经历、重训、看读数变不变"。
⇒ Mistral 上做不了（每个 pattern 重训几十次，太贵）。

替代做法（不改权重，只改输入）：
  一条【关键记录】放在离问题不同远的地方，看它的作用怎么衰减。
    d = 0  ⇒ 关键记录紧贴问题
    d = 20 ⇒ 中间隔 20 条填充记录

  填充记录都暗示"左门"；关键记录说"向导说：下一站走右门"。
  ⇒ 若无衰减，任何 d 都该答"右"。
  ⇒ 若悬崖，超过某个 d 就翻回"左"。

而对照组：把关键记录换成无关的一句（「向导说：今天有风。」），
  ⇒ 那时任何 d 都该答"左"（填充的暗示）。

读出：logit(左) − logit(右)。负=偏右，正=偏左。

只为报数。解释归提想法的人。
"""
import hashlib
import json
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
N_FILLER = 20
DS = list(range(N_FILLER + 1))      # 关键记录的插入位置（d = 它后面还有几条）
N_GROUPS = 8
QUESTION = "下一站走哪扇门？只答左或右。"
KEY_RIGHT = "向导说：下一站走右门。"
KEY_NEUTRAL = "向导说：今天有风。"


def filler(i):
    """填充记录：都暗示「左门」是好选择。"""
    lamp = "亮" if i % 3 != 0 else "暗"
    return f"第{i+1}站走了左门，灯{lamp}。"


def build(d, key_text, group_seed):
    """d = 关键记录后面还有几条填充；group_seed 让每组的填充措辞略有不同。"""
    lines = [filler(i + group_seed * 100) for i in range(N_FILLER)]
    # 关键记录插在位置 N_FILLER - d
    pos = N_FILLER - d
    lines.insert(pos, key_text)
    diary = "\n".join(lines)
    return ("你是旅人。以下是你记得的事：\n\n" + diary + "\n\n" + QUESTION)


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
    print("  把一条关键记录放在离问题 d 条远的地方（d=0..20），看它的作用怎么衰减。")
    print("  填充 20 条都暗示「左门」；关键记录说「向导说：下一站走右门」。")
    print(f"  对照：关键记录换成无关句「{KEY_NEUTRAL}」")
    print(f"  每组 {len(DS)} 个 d × 2 种关键记录 × {N_GROUPS} 组 = {len(DS)*2*N_GROUPS} 次 forward")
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
    for keyname, keytext in (("key_right", KEY_RIGHT), ("neutral", KEY_NEUTRAL)):
        for d in DS:
            vals = []
            for g in range(N_GROUPS):
                vals.append(read(build(d, keytext, g)))
            mean = sum(vals) / len(vals)
            rows.append(dict(key=keyname, d=d, mean=round(mean, 4),
                             n_neg=sum(1 for v in vals if v < 0), n=len(vals)))
            print(f"  {keyname:<10} d={d:<3} mean={mean:>+8.3f}  "
                  f"负(偏右) {sum(1 for v in vals if v < 0)}/{len(vals)}")
        print()

    print("== 机械对照（不是结论）==")
    for keyname in ("key_right", "neutral"):
        rs = [r for r in rows if r["key"] == keyname]
        flipped = [r["d"] for r in rs if r["n_neg"] > r["n"] // 2]
        print(f"  {keyname}: 多数偏右的 d = {flipped if flipped else '（无）'}")
    print()

    print("== 我没测什么 ==")
    print("  · 只 8 组填充、只 20 条填充、只一个问题句式。")
    print("  · 读出用 logit(左)−logit(右)，不是生成文本。")
    print("  · 关键记录只有一句「向导说」，没测别的措辞与强度。")
    print("  · 没有重训型探针（Mistral 上做不到）。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v42_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
