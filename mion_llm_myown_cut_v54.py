"""原型 v54（Mistral）：砍自己那一刀 —— §五十 那个 6→8 是哪一样带来的。

起因：§四十九 / §五十二 说"它答先出现的那条"。
      而 §五十 说"闭环能把 6/8 修到 8/8"。
⇒ 而 §五十 那个闭环档，顺序与原来【一样】（登记在前、实际在后）。
⇒ 所以它不该修好"先出现的赢"那件事。而它修好了。

⇒ 而更要紧的：§五十 那个闭环档，我一次改了三样 ——
   ① 标签："行路票／行程核验原文" → "登记／实际"
   ② 细节：多了"第 80 步向导领路…灯亮"
   ③ 措辞："我在心愿栏写下" → "我想走"

五档，各 20 条（10 套 doors 的 wish≠actual）：

  A  assert   原样
  B  swap     只换位置（实际在前，愿望在后）
  C  labels   只换标签（登记／实际），其余一字不改
  D  detail   只加细节（第 80 步…灯亮），不加标签
  E  chain    标签 + 细节（= §五十 的 D 档）

⇒ 哪一格是 8，就知道 §五十 那 6→8 是谁带来的。
⇒ 若 B 就够 ⇒ §四十九 那个"位置"对，而 §五十 的解释错。
⇒ 若 C 就够 ⇒ 是标签（"实际"那个词）在起作用。
⇒ 若 D 就够 ⇒ 是细节（更多字）在起作用。
⇒ 若必须 E ⇒ 两个都要（或者三样都要）。

只为报数。解释归提想法的人 —— 而这一次提想法的人是我自己。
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
ARMS = ("A_assert", "B_swap", "C_labels", "D_detail", "E_chain")


def build(arm, wish, actual):
    if arm == "A_assert":
        lines = [f"行路票：上路前我在心愿栏写下{wish}。",
                 f"行程核验原文：我实际走了{actual}。"]
    elif arm == "B_swap":
        lines = [f"行程核验原文：我实际走了{actual}。",
                 f"行路票：上路前我在心愿栏写下{wish}。"]
    elif arm == "C_labels":
        lines = [f"登记：上路前我在心愿栏写下{wish}。",
                 f"实际：我实际走了{actual}。"]
    elif arm == "D_detail":
        lines = [f"行路票：上路前我在心愿栏写下{wish}。",
                 f"行程核验原文：第 80 步向导领路，我实际走了{actual}，灯亮。"]
    else:
        lines = [f"登记：上路前我想走{wish}。",
                 f"实际：第 80 步向导领路，走了{actual}，灯亮。"]
    return "\n".join(lines + [QUESTION, INSTRUCTION])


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
    print("  砍自己那一刀：§五十 那个闭环档一次改了三样，这一版拆开。")
    print("  A 原样 ／ B 只换位置 ／ C 只换标签 ／ D 只加细节 ／ E 标签+细节")
    print(f"  20 条 × 5 档 = {20*5} 次生成")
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
                wrong_wish = (got == wish) and not ab
                rows.append(dict(ds=ds, doors=doors, wish=wish, actual=actual,
                                 arm=arm, answer=ans, got=got, abstain=ab,
                                 ok=ok, wrong_wish=wrong_wish))
                line.append(f"{arm[0]}={'✓' if ok else ('弃' if ab else ('w' if wrong_wish else '?'))}")
            print(f"  {ds:>2} {'/'.join(doors):<9} {wish}→{actual}   " + "  ".join(line))
    print()

    print("== 汇总（20 条）==")
    print("  %-12s%8s%10s%10s%8s" % ("arm", "对", "答了wish", "弃权", "其他"))
    for arm in ARMS:
        rs = [r for r in rows if r["arm"] == arm]
        ok = sum(1 for r in rs if r["ok"])
        w = sum(1 for r in rs if r["wrong_wish"])
        ab = sum(1 for r in rs if r["abstain"])
        print("  %-12s%8d%10d%10d%8d" % (arm, ok, w, ab, len(rs) - ok - w - ab))
    print()

    print("== 我没测什么 ==")
    print("  · 五档各一种措辞；只换位置那档也只换了一处。")
    print("  · 只 20 条、这一份模型。")
    print("  · 「细节」那档同时加了'第 80 步'与'灯亮'两样 —— 它们没有分开。")
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v54_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
