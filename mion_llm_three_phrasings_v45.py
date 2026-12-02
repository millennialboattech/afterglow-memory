"""原型 v45（Mistral）：换三种类型不同的关键句式，验 v44 那个"两段"。

昨晚定的：v44 里「向导说：下一站走右门」的相对效应只在两段出现
  （d=0~2 与 d=14~17），中间 d=3~13 全部无效。
⇒ 而那只测了一个句式。所以这一版换三个【类型不同】的说法：

  key_rule     「所有走过右门的人，灯都会亮。」   陈述规则
  key_decide   「我决定：右门。」                第一人称决定
  key_remember 「记住：右门。」                   命令
  neutral      「向导说：今天有风。」             对照（同 v44）

沿用 v44 的干净设计：
  · 关键记录【替换】lines[pos]，总条数恒为 20
  · 站号沿用被替换那条
  · 组间只让站号起点漂移（off=0..7）
  · pure 只跑一次（它不依赖 d）

读出：logit(左) − logit(右)。负 = 偏右。
而关键的一步仍是【扣掉 neutral】。

只为报数。解释归提想法的人。
"""
import hashlib
import json
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
N_FILLER = 20
DS = list(range(N_FILLER))
N_GROUPS = 8
QUESTION = "下一站走哪扇门？只答左或右。"

KEYS = (
    ("key_rule", "所有走过右门的人，灯都会亮。"),
    ("key_decide", "我决定：右门。"),
    ("key_remember", "记住：右门。"),
    ("neutral", "向导说：今天有风。"),
)


def filler(i, off):
    return f"第{i+1+off}站走了左门，灯亮。"


def build(d, key_text, off):
    lines = [filler(i, off) for i in range(N_FILLER)]
    pos = N_FILLER - 1 - d
    lines[pos] = key_text          # 替换，不是插入
    diary = "\n".join(lines)
    return "你是旅人。以下是你记得的事：\n\n" + diary + "\n\n" + QUESTION


def build_pure(off):
    lines = [filler(i, off) for i in range(N_FILLER)]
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
    print("  v44 只测了「向导说」一个句式。这一版换三个类型不同的说法。")
    print("  key_rule 陈述规则 ／ key_decide 第一人称决定 ／ key_remember 命令 ／ neutral 对照")
    print("  沿用 v44：替换、站号沿用、组间只漂移站号、pure 只跑一次。")
    print(f"  {len(DS)} 个 d × {len(KEYS)} 种 × {N_GROUPS} 组 + pure = "
          f"{len(DS)*len(KEYS)*N_GROUPS + N_GROUPS} 次 forward")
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

    pv = [read(build_pure(off)) for off in range(N_GROUPS)]
    pv_mean = sum(pv) / len(pv)
    print(f"  pure 基线：mean={pv_mean:+.3f}  偏右 {sum(1 for v in pv if v<0)}/{len(pv)}")
    print()

    rows = []
    for keyname, keytext in KEYS:
        print(f"  -- {keyname} --")
        for d in DS:
            vals = [read(build(d, keytext, off)) for off in range(N_GROUPS)]
            mean = sum(vals) / len(vals)
            neg = sum(1 for v in vals if v < 0)
            rows.append(dict(key=keyname, d=d, mean=round(mean, 4), neg=neg,
                             n=len(vals), vals=[round(v, 3) for v in vals]))
            print(f"    d={d:<3} mean={mean:>+8.3f}  偏右 {neg}/{len(vals)}")
        print()

    print("== 逐 d 的扣差（每种 key 减 neutral）==")
    by = {}
    for r in rows:
        by.setdefault(r["d"], {})[r["key"]] = r["mean"]
    print("  %-4s %12s %12s %12s" % ("d", "rule-neutral", "decide-neutral", "remember-neutral"))
    diffs = {"key_rule": [], "key_decide": [], "key_remember": []}
    for d in DS:
        n = by[d]["neutral"]
        line = ["  %-4d" % d]
        for k in ("key_rule", "key_decide", "key_remember"):
            v = by[d][k] - n
            diffs[k].append((d, round(v, 3)))
            line.append("%12.3f" % v)
        print("".join(line))
    print()

    print("== 机械对照（不是结论）==")
    for k, vs in diffs.items():
        negs = [d for d, v in vs if v < 0]
        print("  %-14s 扣差为负（更偏右）的 d = %s" % (k, negs))
    print()

    print("== 我没测什么 ==")
    print("  · 每种只有一个措辞；换措辞会怎样没测。")
    print("  · 只 20 条填充、8 组站号漂移、一个问题句式。")
    print("  · 填充恒亮 ⇒ prompt 很单调。")
    print("  · 没有重训型探针（Mistral 上做不到）。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v45_out.json", "w", encoding="utf-8") as f:
        json.dump({"pure": round(pv_mean, 4), "rows": rows}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
