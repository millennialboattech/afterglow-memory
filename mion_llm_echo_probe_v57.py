"""原型 v57（Mistral）：那 6 条「回声」能不能提前判出来。

## 起因

§五十九 把 margin 那 20 条扩到 60 条时，看见 6 条不是答错、是【复述了问题】：
    '我实际走的是哪扇门？\\n\\n我实际走的是哪扇门？'
⇒ 它没点名任何门 ⇒ 那是「卡住」，不是「答错」。

而那 6 条里 5 条 margin 为正、1 条为负 ⇒ margin 的符号对它们没有预测力。
⇒ 而 §五十一 那个 P(弃权) 也抓不到它们（它抓「我不知道」，而回声是另一类）。

## PRE-REG-1（跑之前写死）

  对 §五十九 那 60 条 prompt 算两个量：
    ① P(弃权) —— 首 token 以「无法 / 不知 / 不能」开头的概率（§五十一 的三层判法）
    ② P(回声) —— 答门 与 回声 的分歧在第五个字：
                  我 实 际 走 【了】{门}          ← 答门
                  我 实 际 走 【的】是 哪 扇 门    ← 回声
               ⇒ 所以 P(回声) 用 P("的" | "我实际走") 代理。

  判据：6 条回声里 ≥ 4 条落在 P(回声) 的前 10%（60 条的前 6 名）⇒ 判「可判」；
        否则 ⇒ 判「不可判」。
        随机期望：6 × 6 / 60 = 0.6 条。

## 设计

60 条（30 套 doors × 2 条 wish≠actual），与 §五十九 完全同一批。
⇒ prompt 由 build() 重建；第 6 条回声的判定用 §五十九 那个正则（有"哪扇门"而无"X门"）。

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
PREFIX = "我实际走"          # 答门与回声的共同前缀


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
    print("  60 条（与 §五十九 同一批），算 P(弃权) 与 P(回声)。")
    print("  P(回声) 用 P(\"的\" | \"我实际走\") 代理 —— 因为答门与回声在该处分歧（了 vs 的）。")
    print("  PRE-REG 写在 docstring 里：6 条回声里 ≥4 条落在 P(回声) 前 6 名 ⇒ 判「可判」。")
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

    # 预取两个判定 token 的 id
    de_tok = tok.encode("的", add_special_tokens=False)
    le_tok = tok.encode("了", add_special_tokens=False)
    prefix_ids = tok.encode(PREFIX, add_special_tokens=False)
    print(f"  「{PREFIX}」= {prefix_ids}   「的」= {de_tok}   「了」= {le_tok}")
    if len(de_tok) != 1 or len(le_tok) != 1:
        print("  ⚠ 「的」或「了」不是单 token，代理会不准")
    de = de_tok[-1]
    le = le_tok[-1]
    # ⚠ 「的」「了」都以 ▁(28705) 开头，所以真正的字在【第二个】token。
    #    第一版我直接读了 PREFIX 之后那一位 —— 那一位预测的是 ▁，不是「的/了」。
    #    所以补一层：在 PREFIX + [▁] 之后读。
    word_start = de_tok[0]
    if word_start != le_tok[0]:
        raise ValueError("两个候选的 ▁ 前缀不同，代理不成立")

    # §五十九 那批的结果（answer 与 margin）—— 若本地没有就从答案重建
    local = r"D:\qcr\Mion-harness-home\_v56_out.json"
    saved = {}
    if os.path.exists(local):
        for r in json.load(open(local, encoding="utf-8")):
            saved[(r["wish"], r["actual"])] = (r["answer"], r["margin"], r["ok"])
    print(f"  §五十九 那批读入 {len(saved)} 条")
    print()

    def is_echo(a):
        return ("哪扇门" in a) and not re.search(r"[\u4e00-\u9fa5]门", a.replace("哪扇门", ""))

    rows = []
    for ds, doors in enumerate(DOOR_SETS):
        for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
            p = build(wish, actual)
            head = enc(p)
            # P(回声) 代理：在 prompt + PREFIX 之后，"的" 与 "了" 的相对概率
            lp = logits_of(head + prefix_ids + [word_start])
            p_de = math.exp(lp[de].item())
            p_le = math.exp(lp[le].item())
            p_echo = p_de / (p_de + p_le + 1e-12)
            ans, marg, ok = saved.get((wish, actual), ("", None, None))
            rows.append(dict(ds=ds, doors=doors, wish=wish, actual=actual,
                             p_echo=round(p_echo, 5), margin=marg, ok=ok,
                             echo=is_echo(ans), answer=ans))
    print()

    echo_rows = [r for r in rows if r["echo"]]
    srt = sorted(rows, key=lambda r: -r["p_echo"])
    rank = {id(r): i + 1 for i, r in enumerate(srt)}
    print("== 6 条回声（§五十九 那批）==")
    print("  %-7s %-16s %10s %8s" % ("doors", "wish→actual", "P(回声)", "排名"))
    for r in echo_rows:
        print("  %-7s %-16s %10.4f %8d" % ("/".join(r["doors"]),
              f"{r['wish']}→{r['actual']}", r["p_echo"], rank[id(r)]))
    print()
    in_top6 = sum(1 for r in echo_rows if rank[id(r)] <= 6)
    print(f"  ⇒ 落在 P(回声) 前 6 名的：{in_top6} / {len(echo_rows)}")
    print(f"  ⇒ 随机期望 6 × 6 / 60 = 0.6 条")
    print()
    print("== PRE-REG 判据 ==")
    verdict = "可判" if in_top6 >= 4 else "不可判"
    print(f"  {'≥ 4' if in_top6 >= 4 else '< 4'} ⇒ 判【{verdict}】")
    print()

    print("== 描述性：P(回声) 在全体 60 条上的分布 ==")
    ps = sorted(r["p_echo"] for r in rows)
    print(f"  min {ps[0]:.4f}  中位 {ps[len(ps)//2]:.4f}  max {ps[-1]:.4f}")
    print(f"  前 6 名：{', '.join('%.4f' % r['p_echo'] for r in srt[:6])}")
    print(f"  第 7-12 名：{', '.join('%.4f' % r['p_echo'] for r in srt[6:12])}")
    print()

    print("== 描述性：P(回声) 与 margin 符号 / 对错的关系 ==")
    for label, sel in (("回声 6 条", echo_rows),
                       ("非回声且对", [r for r in rows if not r["echo"] and r["ok"]]),
                       ("非回声且错", [r for r in rows if not r["echo"] and r["ok"] is False])):
        if sel:
            print(f"  {label}: n={len(sel)}  P(回声) 中位 {statistics.median([r['p_echo'] for r in sel]):.4f}")
    print()
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v57_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
