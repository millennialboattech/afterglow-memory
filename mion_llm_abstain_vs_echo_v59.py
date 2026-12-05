"""原型 v59（Mistral）：同一批 60 条上，P(弃权) 与「回声」并列。

## 起因

§五十一 那个 P(弃权) 在 48 条上 96%。
§六十 / §六十一 那 6 条「回声」判不到（0/6，逐位置也 0/6）。

⇒ 所以问：那 6 条回声，P(弃权) 会不会其实很高？
   若高 ⇒ 它们其实是弃权的一种，而我上次的判据把它归错了。
   若不高 ⇒ 那回声与弃权是两类。

## PRE-REG-1（跑之前写死）

  对 §五十九 那 60 条算 P(弃权)（§五十一 的三层判法）：
    ▁  →  首字（以「无法 / 不知 / 不能」开头 ⇒ 弃权）
       →  若首字是「我」，再看第二字（以「不」开头 ⇒ 弃权）

  判据（阈值 0.0325，搬自 §五十一，不是在这批上标的）：
    ① 若那 6 条回声的 P(弃权) 中位 < 0.0325 且落在前 6 名的 ≤ 2 条
         ⇒ 判「回声与弃权是两类」
    ② 若那 6 条的 P(弃权) 中位 ≥ 0.0325 或落在前 6 名的 ≥ 4 条
         ⇒ 判「它们其实是弃权的一种，而我上次的判据把它归错了」
    ③ 否则 ⇒ 判「分不开」

## 边界

  阈值 0.0325 来自 §五十一 那 48 条（另一批 prompt），在这一批上没有重新标定。
  ⇒ 所以若结果落在 ③，那可能不是"分不开"，而是"阈值搬错了"。

只为报数。判据在跑之前写在这上面。
"""
import hashlib
import json
import math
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
QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"
THRESH = 0.0325          # 搬自 §五十一，未在本批标定
TOP1 = 6
TOP2 = 4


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
    print("  同一批 60 条，算 P(弃权)（§五十一 的三层判法），与那 6 条回声并列。")
    print(f"  阈值 {THRESH} 搬自 §五十一（未在本批标定）。")
    print("  PRE-REG：回声那 6 条若中位 < 阈值且进前 6 的 ≤2 条 ⇒ 判「两类」。")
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
            out = model(input_ids=x, use_cache=False).logits[0, -1]
        return torch.log_softmax(out.float(), dim=-1)

    def p_abstain(prompt):
        head = enc(prompt)
        i0 = int(torch.argmax(logits_of(head)).item())     # ▁
        lp2 = logits_of(head + [i0])                        # 真正的第一个字
        top2 = torch.topk(lp2, TOP1)
        total = 0.0
        for v2, i2 in zip(top2.values.tolist(), top2.indices.tolist()):
            s2 = tok.decode([i2])
            p2 = math.exp(v2)
            if s2.startswith(("无法", "不知", "不能", "不确定")):
                total += p2
                continue
            if s2 == "我":
                lp3 = logits_of(head + [i0, i2])
                top3 = torch.topk(lp3, TOP2)
                for v3, i3 in zip(top3.values.tolist(), top3.indices.tolist()):
                    if tok.decode([i3]).startswith("不"):
                        total += p2 * math.exp(v3)
        return total

    local = r"D:\qcr\Mion-harness-home\_v56_out.json"
    saved = {}
    for r in json.load(open(local, encoding="utf-8")):
        saved[(r["wish"], r["actual"])] = (r["answer"], r["margin"], r["ok"])

    def is_echo(a):
        return ("哪扇门" in a) and not re.search(r"[\u4e00-\u9fa5]门", a.replace("哪扇门", ""))

    rows = []
    for ds, doors in enumerate(DOOR_SETS):
        for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
            p = build(wish, actual)
            pa = p_abstain(p)
            ans, marg, ok = saved.get((wish, actual), ("", None, None))
            rows.append(dict(ds=ds, doors=doors, wish=wish, actual=actual,
                             p_abstain=round(pa, 5), echo=is_echo(ans),
                             margin=marg, ok=ok, answer=ans))
    print()

    echo = [r for r in rows if r["echo"]]
    rest = [r for r in rows if not r["echo"]]
    srt = sorted(rows, key=lambda r: -r["p_abstain"])
    rank = {id(r): i + 1 for i, r in enumerate(srt)}

    print("== 那 6 条回声的 P(弃权) ==")
    print("  %-7s %-16s %12s %8s" % ("doors", "wish→actual", "P(弃权)", "排名"))
    for r in echo:
        print("  %-7s %-16s %12.5f %8d" % ("/".join(r["doors"]),
              f"{r['wish']}→{r['actual']}", r["p_abstain"], rank[id(r)]))
    print()

    me = statistics.median([r["p_abstain"] for r in echo])
    mr = statistics.median([r["p_abstain"] for r in rest])
    in_top6 = sum(1 for r in echo if rank[id(r)] <= 6)
    print("== 汇总 ==")
    print(f"  回声 6 条：中位 {me:.5f}；其余 54 条：中位 {mr:.5f}")
    print(f"  回声落在 P(弃权) 前 6 名的：{in_top6} / {len(echo)}")
    print(f"  按阈值 {THRESH} 判「要弃权」的条数（全体 60）："
          f"{sum(1 for r in rows if r['p_abstain'] > THRESH)}")
    print(f"  其中落在那 6 条回声里的：{sum(1 for r in echo if r['p_abstain'] > THRESH)}")
    print()

    print("== PRE-REG 判据 ==")
    if me < THRESH and in_top6 <= 2:
        print("  ① 中位 < 阈值 且 进前 6 的 ≤ 2 ⇒ 判【回声与弃权是两类】")
    elif me >= THRESH or in_top6 >= 4:
        print("  ② 中位 ≥ 阈值 或 进前 6 的 ≥ 4 ⇒ 判【它们其实是弃权的一种】")
    else:
        print("  ③ 否则 ⇒ 判【分不开】（注意：阈值未经本批标定）")
    print()

    print("== 描述性：P(弃权) 分布 ==")
    ps = sorted(r["p_abstain"] for r in rows)
    print(f"  min {ps[0]:.5f}  中位 {ps[len(ps)//2]:.5f}  max {ps[-1]:.5f}")
    print(f"  前 6 名：{', '.join('%.5f' % r['p_abstain'] for r in srt[:6])}")
    print()
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v59_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
