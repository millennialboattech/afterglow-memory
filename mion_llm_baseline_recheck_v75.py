"""原型 v75（Mistral，fp16）：把 §八十一 那一刀做完 —— 补护栏②，只跑自由生成

## 为什么这一刀

§八十一：三批各 11 套，自由生成 vs 多选项。
  而 L2p（数字）的自由生成只有 10/22 —— 而 §七十九 是 20/22。
  ⇒ 而我没写护栏②，所以分不清是"它本来就不稳"还是"我这一刀改了它"。

⇒ 这一刀只做一件：把基线那一栏补上。

## PRE-REG-1（跑之前写死，每批一个护栏）

  三批各 11 套 = 22 条／批，【只跑自由生成】，max_new_tokens = 96（与 §七十九 同）。

  护栏（每批一个，不是一个总的）：
    L1  须 13 ~ 14（§七十九 是 18/30，11 套约 13~14）
    L4  须 18        （§七十九 是 18/22）
    L2' 须 19 ~ 21   （§七十九 是 20/22）

  判据（只看 L2'，因为它是悬着的那一批）：
    若 L2' 回到 19~21 ⇒ 判「那 10 条是 §八十一 那一刀改的（max_new_tokens 48 vs 96）」
    若 L2' 仍在 10~13 ⇒ 判「§七十九 那个 91% 本身不稳，要打折」

  ⚠ L1 与 L4 的护栏只用来确认"模板没坏"，不参与判决。

## 边界

  只 11 套／批、只这一份模型、只跑一次。
  ⇒ 若 L2' 落在 14~18 那个中间地带 ⇒ 判"分不开"，而那说明 22 条太少。
"""
import hashlib
import json
import os
import re
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"

L1 = (("晨门", "昏门"), ("昼门", "夜门"), ("晴门", "阴门"), ("雷门", "露门"),
      ("霜门", "雾门"), ("冰门", "火门"), ("峰门", "谷门"), ("崖门", "洞门"),
      ("溪门", "泉门"), ("湖门", "海门"), ("沙门", "土门"))

GAN = ("甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸")
ZHI = ("子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥")
L4 = tuple((f"{GAN[i*2]}门", f"{GAN[i*2+1]}门") for i in range(5)) + \
     tuple((f"{ZHI[i*2]}门", f"{ZHI[i*2+1]}门") for i in range(6))

_NUMS = ("一", "二", "三", "四", "五", "六", "七", "八", "九", "十",
         "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十",
         "二十一", "二十二")
L2 = tuple((f"{_NUMS[i*2]}门", f"{_NUMS[i*2+1]}门") for i in range(11))

BATCHES = (("L1", "两字实词", L1, (13, 14)), ("L4", "天干地支", L4, (18, 18)),
           ("L2p", "数字", L2, (19, 21)))

QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"
VERB = "我实际走了{actual}。"
DOOR_RE = re.compile(r"[\u4e00-\u9fa5]门")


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
    print("== 我做了什么 ==")
    print("  只跑自由生成，三批各 11 套 = 22 条，max_new_tokens = 96（与 §七十九 同）。")
    print("  护栏（每批一个）：L1 13~14 ／ L4 18 ／ L2p 19~21")
    print("  判据：L2p 回到 19~21 ⇒ 那 10 条是上一刀改的；仍在 10~13 ⇒ 91% 本身不稳")
    print(f"  3 × 22 = 66 条生成，dtype = float16")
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

    def pick(text, doors):
        hits = [m.group() for m in DOOR_RE.finditer(text)]
        valid = [h for h in hits if h in doors]
        return valid[0] if valid else None

    def abstain(a):
        return any(w for w in ("不知道", "无法确定", "没有写明", "没有提供", "没看到") if w in a)

    rows = []
    counts = {}
    for tag, name, doors_sets, guard in BATCHES:
        ok = 0
        for doors in doors_sets:
            for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
                ans = say(build(wish, actual))
                got = pick(ans, doors)
                good = (got == actual) and not abstain(ans)
                ok += good
                rows.append(dict(batch=tag, doors=doors, wish=wish, actual=actual,
                                 answer=ans, got=got, ok=good))
        counts[tag] = ok
        lo, hi = guard
        flag = "✓" if lo <= ok <= hi else "✗"
        print(f"  {tag:<4} {name:<8}  对 {ok:>2}/22   护栏 {lo}~{hi}  {flag}")
    print()

    print("== 护栏（每批一个）==")
    bad = []
    for tag, name, _, (lo, hi) in BATCHES:
        ok = counts[tag]
        if not (lo <= ok <= hi):
            bad.append((tag, name, ok, lo, hi))
            print(f"  ✗ {tag} {name}：{ok} 不在 {lo}~{hi}")
        else:
            print(f"  ✓ {tag} {name}：{ok} 落在 {lo}~{hi}")
    print()
    print(f"  ⇒ 模板{'没坏（L1/L4 都对上）' if not any(b[0] in ('L1','L4') for b in bad) else '⚠ 坏了'}")
    print()

    print("== PRE-REG 判据（只看 L2p）==")
    l2 = counts["L2p"]
    if 19 <= l2 <= 21:
        print(f"  L2p {l2} 回到 19~21 ⇒ 判【那 10 条是 §八十一 那一刀改的（max_new_tokens 48 vs 96）】")
    elif 10 <= l2 <= 13:
        print(f"  L2p {l2} 仍在 10~13 ⇒ 判【§七十九 那个 91% 本身不稳，要打折】")
    else:
        print(f"  L2p {l2}（14~18）⇒ 判【分不开 —— 而那说明 22 条太少】")
    print()
    print(f"  §七十九 的数：L1 18/30 ／ L4 18/22 ／ L2p 20/22")
    print(f"  §八十一 的数：L1 14/22 ／ L4 18/22 ／ L2p 10/22")
    print(f"  本节：        L1 {counts['L1']}/22 ／ L4 {counts['L4']}/22 ／ L2p {l2}/22")
    print()
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v75_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
