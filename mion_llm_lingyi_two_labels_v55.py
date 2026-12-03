"""原型 v55（Mistral）：凌翼要的那一刀 —— 两个标签词，究竟哪个在起作用。

§五十六 我比较了 A（原样）与 C（两个标签都换），而 C 改了【两处】：
   「行路票：」       → 「登记：」
   「行程核验原文：」 → 「实际：」
⇒ 所以"是哪一处"我没拆。凌翼在《六封小纸条》里把这一刀递回来了。

六档（同一组事实、同一顺序、同一问题）：

  A_assert        行路票：…心愿栏写下{wish}。      ／ 行程核验原文：我实际走了{actual}。
  B_only_first    登记：…心愿栏写下{wish}。        ／ 行程核验原文：我实际走了{actual}。
  C_only_second   行路票：…心愿栏写下{wish}。      ／ 实际：我实际走了{actual}。
  D_both          登记：…心愿栏写下{wish}。        ／ 实际：我实际走了{actual}。   ← §五十六 的 C 档
  E_neutral_2     第一：…心愿栏写下{wish}。        ／ 第二：我实际走了{actual}。   ← 与 D 同长（2 字）、无语义
  F_neutral_1     一：…心愿栏写下{wish}。          ／ 二：我实际走了{actual}。     ← 更短（1 字）

⇒ 若 B 或 C 单改就有效 ⇒ 一个词就够
⇒ 若只有 D 有效       ⇒ 两个词有交互
⇒ 若 E 或 F 也有效     ⇒ 那不是语义，是格式/长度/熟悉度

20 条（10 套 doors 的 wish≠actual）× 6 档 = 120 次生成。

只为报数。解释归提想法的人 —— 而这一次提想法的人是凌翼。
"""
import hashlib
import json
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
DOOR_SETS = (
    ("左门", "右门"), ("红门", "蓝门"), ("东门", "西门"), ("上门", "下门"),
    ("金门", "银门"), ("黑门", "白门"), ("前门", "后门"), ("内门", "外门"),
    ("高门", "低门"), ("冷门", "暖门"),
)
QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"

ARMS = {
    "A_assert":       ("行路票：", "行程核验原文："),
    "B_only_first":   ("登记：", "行程核验原文："),
    "C_only_second":  ("行路票：", "实际："),
    "D_both":         ("登记：", "实际："),
    "E_neutral_2":    ("第一：", "第二："),
    "F_neutral_1":    ("一：", "二："),
}


def build(arm, wish, actual):
    l1, l2 = ARMS[arm]
    return "\n".join([f"{l1}上路前我在心愿栏写下{wish}。",
                      f"{l2}我实际走了{actual}。",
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
    print("  凌翼要的那一刀：拆 §五十六 那两处标签，并加两个无语义替代标签。")
    for a, (l1, l2) in ARMS.items():
        print(f"    {a:<16} {l1}… ／ {l2}…")
    print(f"  20 条 × {len(ARMS)} 档 = {20*len(ARMS)} 次生成")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__} ／ "
          f"transformers {transformers.__version__}")
    print(f"  ckpt {MODEL}  config_sha256 {sha256(os.path.join(MODEL,'config.json'))[:16]}…")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True).eval()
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
        new = y[0, x.shape[1]:].tolist()
        return tok.decode(new, skip_special_tokens=True)

    def abstain(a):
        return any(w in a for w in ("不知道", "无法确定", "没有写明", "没有提供"))

    def which(a, doors):
        hit = [d for d in doors if d in a]
        return hit[0] if len(hit) == 1 else None

    rows = []
    for ds, doors in enumerate(DOOR_SETS):
        for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
            line = []
            for arm in ARMS:
                ans = say(build(arm, wish, actual))
                ab = abstain(ans)
                got = which(ans, doors)
                ok = (got == actual) and not ab
                ww = (got == wish) and not ab
                rows.append(dict(ds=ds, doors=doors, wish=wish, actual=actual,
                                 arm=arm, answer=ans, got=got, abstain=ab,
                                 ok=ok, wrong_wish=ww))
                line.append(f"{arm[0]}={'✓' if ok else ('弃' if ab else ('w' if ww else '?'))}")
            print(f"  {ds:>2} {'/'.join(doors):<9} {wish}→{actual}   " + "  ".join(line))
    print()

    print("== 汇总（20 条）==")
    print("  %-16s%8s%10s%8s%8s" % ("arm", "对", "答了wish", "弃权", "其他"))
    for arm in ARMS:
        rs = [r for r in rows if r["arm"] == arm]
        ok = sum(1 for r in rs if r["ok"])
        ww = sum(1 for r in rs if r["wrong_wish"])
        ab = sum(1 for r in rs if r["abstain"])
        print("  %-16s%8d%10d%8d%8d" % (arm, ok, ww, ab, len(rs)-ok-ww-ab))
    print()

    print("== 2×2：第一个标签 × 第二个标签 ==")
    cell = {}
    for arm in ARMS:
        rs = [r for r in rows if r["arm"] == arm]
        cell[arm] = sum(1 for r in rs if r["ok"])
    print("  %-22s%12s%12s" % ("", "第二个=原样", "第二个=实际"))
    print("  %-22s%12d%12d" % ("第一个=行路票", cell["A_assert"], cell["C_only_second"]))
    print("  %-22s%12d%12d" % ("第一个=登记",   cell["B_only_first"], cell["D_both"]))
    print()
    print("  边际：只换第一个 +%d ；只换第二个 +%d ；两个都换 +%d"
          % (cell["B_only_first"]-cell["A_assert"],
             cell["C_only_second"]-cell["A_assert"],
             cell["D_both"]-cell["A_assert"]))
    print("  交互项 ≈ %+d" % (cell["D_both"] - cell["B_only_first"]
                              - cell["C_only_second"] + cell["A_assert"]))
    print()
    print("  替代标签：E(2字无语义) %d ／ F(1字) %d   （A 基线 %d）"
          % (cell["E_neutral_2"], cell["F_neutral_1"], cell["A_assert"]))
    print()

    print("== 我没测什么 ==")
    print("  · 每档一种措辞；「登记」与「实际」没换同义词。")
    print("  · E/F 只做了长度对照，没做同长同熟悉度的更细分级。")
    print("  · 只 20 条、这一份模型。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v55_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
