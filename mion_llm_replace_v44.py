"""原型 v44（Mistral）：替换而不是插入，站号沿用原位置，并加一条真基线。

v43 的两个问题：
  ① 关键记录是【插入】的 ⇒ 那 20 条填充被分成两段 ⇒ d 同时改变了
     "关键记录离问题多远"与"填充被分成多长两段"。而 neutral 对照暴露了它。
  ② 没有"无关键记录"的真基线。

v44 修法：
  ① 关键记录【替换】lines[pos]，总条数恒为 20，位置结构不变。
  ② key_record 的站号【沿用被替换那条】⇒ 与填充只差一个词（左→右）。
  ③ 加 pure 基线：20 条填充，什么都不替换。
  ④ 组间变化：只让【站号起点】漂移（off = 0..7），不碰灯、不碰措辞。
     ⇒ 那是唯一不引入内容混杂的组间变化。

⚠ v44 第一版的两个错（已修，记在这里）：
   · pos = N_FILLER - d 在 d=0 时是 20，而 lines 只有 0..19 ⇒ IndexError。
     （v43 用 insert，insert 允许 pos=len，所以没炸。）
   · 去掉了 group_seed ⇒ 8 组是同一个输入跑 8 次 ⇒ pure 那 21×8 次全同。
     那 8 次是确定性检查，不是 8 个样本。

四种：
  pure        20 条填充，无关键记录                        ← 真基线
  key_guide   「向导说：下一站走右门。」（异格式）
  key_record  第{pos+1+off}站走了右门，灯亮。（同格式，站号沿用，只差一个词）
  neutral     「向导说：今天有风。」（对照）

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
DS = list(range(N_FILLER))           # 0..19（20 个位置；d=0 是最后一条）
N_GROUPS = 8
QUESTION = "下一站走哪扇门？只答左或右。"


def filler(i, off):
    return f"第{i+1+off}站走了左门，灯亮。"


def key_for(name, pos, off):
    if name == "pure":
        return None
    if name == "key_guide":
        return "向导说：下一站走右门。"
    if name == "key_record":
        return f"第{pos+1+off}站走了右门，灯亮。"     # 站号沿用被替换那条
    if name == "neutral":
        return "向导说：今天有风。"
    raise ValueError(name)


def build(d, name, off):
    lines = [filler(i, off) for i in range(N_FILLER)]
    pos = N_FILLER - 1 - d
    k = key_for(name, pos, off)
    if k is not None:
        lines[pos] = k          # ← 替换，不是插入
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
    NAMES = ("pure", "key_guide", "key_record", "neutral")
    print("== 我做了什么 ==")
    print("  关键记录【替换】而不是插入：总条数恒为 20，位置结构不变。")
    print("  key_record 的站号沿用被替换那条 ⇒ 与填充只差一个词（左→右）。")
    print("  加 pure 基线：20 条填充，什么都不替换。")
    print("  组间变化：只让站号起点漂移（off=0..7），不碰灯、不碰措辞。")
    print(f"  {len(DS)} 个 d × 4 种 × {N_GROUPS} 组 = {len(DS)*4*N_GROUPS} 次 forward")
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
    for name in NAMES:
        print(f"  -- {name} --")
        for d in DS:
            vals = [read(build(d, name, off)) for off in range(N_GROUPS)]
            mean = sum(vals) / len(vals)
            neg = sum(1 for v in vals if v < 0)
            rows.append(dict(key=name, d=d, mean=round(mean, 4), neg=neg,
                             n=len(vals), vals=[round(v, 3) for v in vals]))
            print(f"    d={d:<3} mean={mean:>+8.3f}  偏右 {neg}/{len(vals)}")
        print()

    print("== 机械对照（不是结论）==")
    for name in NAMES:
        rs = [r for r in rows if r["key"] == name]
        means = [r["mean"] for r in rs]
        print("  %-12s mean 范围 %+.3f ~ %+.3f   均 %+.3f" % (
            name, min(means), max(means), sum(means) / len(means)))
        print("  %-12s 偏右 8/8 的 d = %s   偏左 0/8 的 d 个数 = %d" % (
            "", [r["d"] for r in rs if r["neg"] == r["n"]],
            sum(1 for r in rs if r["neg"] == 0)))
    print()

    print("== 我没测什么 ==")
    print("  · 只 20 条填充、只 8 组、只两个关键句式。")
    print("  · 填充恒亮 ⇒ prompt 很单调（20 条几乎一样），那本身可能影响先验。")
    print("  · 组间变化只漂移站号 ⇒ 那不是换一个世界，只是换编号。")
    print("  · 没有重训型探针（Mistral 上做不到）。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v44_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
