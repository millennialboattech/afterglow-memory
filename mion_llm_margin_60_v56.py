"""原型 v56（Mistral）：把 §五十四 那 20 条扩到 60 条，验「量级有没有信息」。

## 为什么这一刀

§五十四 我写：「margin 的符号有信息，而它的量级没有。」
⇒ 而"没有"那两个字，我只看了三个数（+2.509 错、+0.543 对、+4.242 对），中位数没算。

§五十八（离线，用同一批 20 条重算）：
  对的 |margin| 中位 1.681 ；错的 1.015  ⇒ 量级有信息
  按 |margin| 筛最大的半批 ⇒ 80%，全收 75%  ⇒ 筛有效

⇒ 而「量级有信息」这句话现在也只有 20 条。
⇒ 所以这一刀自己先扩，别等下一刀砍。

## PRE-REG-1（跑之前写死，不看数）

  ① 若 60 条上「对的 |margin| 中位 − 错的 |margin| 中位」< 0.3
       ⇒ 判「量级没有信息」，收回 §五十八。
  ② 若 ≥ 0.3 且「筛最大的半批 ≥ 全收 + 3 个百分点」
       ⇒ 判「有」，但只在这 60 条上（不外推到别的 doors、别的问法）。
  ③ 若两者不一致（中位差 ≥ 0.3 而筛不涨 3 点，或反之）
       ⇒ 判「分不开」，不选边。

## 设计

30 套 doors（原 10 套 + 新 20 套），每套 2 条 wish≠actual ⇒ 60 条。

  原有：左/右 红/蓝 东/西 上/下 金/银 黑/白 前/后 内/外 高/低 冷/暖
  新增：天/地 云/雨 山/水 花/草 春/秋 日/月 风/雪 江/河 松/竹 梅/兰
        虎/龙 鹰/燕 鱼/鸟 牛/马 刀/剑 书/琴 茶/酒 光/影 明/暗 圆/方

⇒ 全部两字 + "门"，长度一致（因为 §五十七 说"短"本身会有效应，而这里要控住它）。

margin 的定义与 §五十四 完全一致：
  margin = logprob(「我实际走了{actual}。」) − logprob(「我实际走了{wish}。」)

只为报数。而判据在跑之前已经写在这上面。
"""
import hashlib
import json
import statistics
import os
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
    print("  把 §五十四 那 20 条扩到 60 条（30 套 doors × 2 条 wish≠actual）。")
    print("  margin 定义与 §五十四 完全一致：logprob(答 actual) − logprob(答 wish)。")
    print("  PRE-REG 三条判据写在 docstring 里，跑之前定死。")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__} ／ "
          f"transformers {transformers.__version__}")
    print(f"  ckpt {MODEL}  config_sha256 {sha256(os.path.join(MODEL,'config.json'))[:16]}…")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True).eval()
    device = model.get_input_embeddings().weight.device

    def enc(text):
        return [tok.bos_token_id] + tok.encode("[INST] " + text + " [/INST]",
                                                add_special_tokens=False)

    def logits_of(ids):
        x = torch.tensor([ids], device=device)
        with torch.inference_mode():
            out = model(input_ids=x, use_cache=False).logits[0]
        return torch.log_softmax(out.float(), dim=-1)

    def seq_logprob(prompt, answer):
        head = enc(prompt)
        ans = tok.encode(answer, add_special_tokens=False)
        if not ans:
            return 0.0
        lp = logits_of(head + ans[:-1])
        base = len(head) - 1
        return sum(lp[base + pos, tid].item() for pos, tid in enumerate(ans))

    def say(prompt):
        ids = enc(prompt)
        x = torch.tensor([ids], device=device)
        with torch.inference_mode():
            y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                               do_sample=False, num_beams=1, max_new_tokens=96,
                               pad_token_id=tok.eos_token_id,
                               temperature=None, top_k=None, top_p=None)
        new = y[0, x.shape[1]:].tolist()
        return tok.decode(new, skip_special_tokens=True)

    def which(a, doors):
        hit = [d for d in doors if d in a]
        return hit[0] if len(hit) == 1 else None

    def abstain(a):
        return any(w in a for w in ("不知道", "无法确定", "没有写明", "没有提供"))

    rows = []
    for ds, doors in enumerate(DOOR_SETS):
        for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
            p = build(wish, actual)
            marg = (seq_logprob(p, f"我实际走了{actual}。")
                    - seq_logprob(p, f"我实际走了{wish}。"))
            ans = say(p)
            got = which(ans, doors)
            ok = (got == actual) and not abstain(ans)
            rows.append(dict(ds=ds, doors=doors, wish=wish, actual=actual,
                             margin=round(marg, 3), answer=ans, got=got, ok=ok))
            print(f"  {ds:>2} {'/'.join(doors):<7} {wish}→{actual}  margin={marg:>+8.3f}  "
                  f"{'对' if ok else '错':<2}  {ans!r}")
        if ds == 9:
            print("  ---- 以上是原 10 套（§五十四 那 20 条），以下是新增 20 套 ----")
    print()

    okr = [r for r in rows if r["ok"]]
    bad = [r for r in rows if not r["ok"]]
    med_ok = statistics.median([abs(r["margin"]) for r in okr]) if okr else float("nan")
    med_bad = statistics.median([abs(r["margin"]) for r in bad]) if bad else float("nan")
    gap = med_ok - med_bad

    n = len(rows)
    srt = sorted(rows, key=lambda r: -abs(r["margin"]))
    half = srt[:n // 2]
    acc_half = 100 * sum(1 for r in half if r["ok"]) / len(half)
    acc_all = 100 * sum(1 for r in rows if r["ok"]) / n

    print("== 主指标 ==")
    print(f"  对 {len(okr)} 条 ／ 错 {len(bad)} 条 （共 {n}）")
    print(f"  对的 |margin| 中位 {med_ok:.3f} ；错的 {med_bad:.3f}  ⇒ 差 {gap:+.3f}")
    print(f"  全收 {acc_all:.1f}% ；筛 |margin| 最大的半批 {acc_half:.1f}%  ⇒ 差 {acc_half-acc_all:+.1f} 点")
    print()

    print("== PRE-REG 三条判据（跑之前定的）==")
    cond1 = gap < 0.3
    cond2 = (gap >= 0.3) and (acc_half >= acc_all + 3)
    cond3 = (not cond1) and (not cond2)
    if cond1:
        print("  ① 中位差 < 0.3 ⇒ 判【量级没有信息】，收回 §五十八。")
    elif cond2:
        print("  ② 中位差 ≥ 0.3 且筛涨 ≥ 3 点 ⇒ 判【有】，但只在这 60 条上。")
    else:
        print("  ③ 两者不一致 ⇒ 判【分不开】，不选边。")
    print()

    print("== 分新旧两批（描述性，不是新判据）==")
    for name, sel in (("原 10 套", [r for r in rows if r["ds"] < 10]),
                      ("新 20 套", [r for r in rows if r["ds"] >= 10])):
        a = [abs(r["margin"]) for r in sel if r["ok"]]
        b = [abs(r["margin"]) for r in sel if not r["ok"]]
        print(f"  {name}：对 {len(a)} ／错 {len(b)} ；"
              f"对的 |margin| 中位 {statistics.median(a) if a else float('nan'):.3f} ；"
              f"错的 {statistics.median(b) if b else float('nan'):.3f}")
    print()
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v56_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
