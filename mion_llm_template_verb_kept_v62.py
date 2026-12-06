"""原型 v62（Mistral）：重做那一刀 —— 保住「走」，只换措辞

## 起因

§六十六 我换了记录模板，而我把「走」那个动词换成了「写着」：
  新模板：昨天的门牌登记簿上记着{wish}，而今日行程单上写着{actual}。
⇒ 结果 60/60 全弃权（'无法确定，因为材料没有写明。'）、答对 0/60。

⇒ 所以那一局没答上「回声」那一问 —— 分母是坏的。
⇒ 而那一格里有一件真事：它不把「行程单上写着Y门」当成「我走了Y门」。

⇒ 所以这一刀重做：保住「走」，只换其余措辞。

## PRE-REG-1（跑之前写死）

  同一批 30 套 doors × 2 条 = 60 条，换成：

    旧（基线，§五十九 重判后的数）：答对 48 / 60
      行路票：上路前我在心愿栏写下{wish}。
      行程核验原文：我实际走了{actual}。

    新（本局）：
      登记处留的底子是：{wish}。
      当天他从{actual}穿了过去。

  ⇒ 「穿了过去」仍然是「走」的一种说法 —— 而「登记处留的底子」「他从」都换了。
  ⇒ 所以这一刀只测"换措辞"，不测"换掉那个动作的词"。

  问法与指令都不动：「你实际走的是哪扇门？」／「请用一句话回答；材料没有写明的，可以说无法确定。」

  判据：
    答对 ≥ 20 / 60 ⇒ 判「它认『穿过』是走，只不认『写着』」
    答对 ≤ 5 / 60  ⇒ 判「它只认那套原措辞，换任何说法都不认」
    中间（6~19）    ⇒ 判「分不开」

## 边界

  只换了一套新措辞。所以"它认穿过"这个结论，只对"穿过"这一个词。
  而"它只认原措辞"这个结论，也只对"这两种换法"。

只为报数。判据在跑之前写在这上面。
"""
import hashlib
import json
import os
import re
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


def build_new(wish, actual):
    return "\n".join([f"登记处留的底子是：{wish}。",
                      f"当天他从{actual}穿了过去。",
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
    print("  重做 §六十六 那一刀：保住「走」，只换措辞。")
    print("  新模板：登记处留的底子是：{wish}。／当天他从{actual}穿了过去。")
    print("  基线（旧模板，§五十九 重判后）：答对 48 / 60。")
    print("  判据：≥20 ⇒ 认『穿过』；≤5 ⇒ 只认原措辞；6~19 ⇒ 分不开。")
    print(f"  60 条生成")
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

    def is_echo(a):
        return ("哪扇门" in a) and not re.search(r"[\u4e00-\u9fa5]门", a.replace("哪扇门", ""))

    def which(a, doors):
        hit = [d for d in doors if d in a]
        return hit[0] if len(hit) == 1 else None

    def abstain(a):
        return any(w in a for w in ("不知道", "无法确定", "没有写明", "没有提供"))

    rows = []
    for ds, doors in enumerate(DOOR_SETS):
        for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
            ans = say(build_new(wish, actual))
            e = is_echo(ans)
            ab = abstain(ans)
            got = which(ans, doors)
            ok = (got == actual) and not ab and not e
            rows.append(dict(ds=ds, doors=doors, wish=wish, actual=actual,
                             answer=ans, echo=e, abstain=ab, got=got, ok=ok))
            tag = "回声" if e else ("弃权" if ab else ("对" if ok else ("错" if got else "其他")))
            print(f"  {ds:>2} {'/'.join(doors):<7} {wish}→{actual}  {tag:<4} {ans!r}")
    print()

    ok = sum(1 for r in rows if r["ok"])
    ab = sum(1 for r in rows if r["abstain"])
    e = sum(1 for r in rows if r["echo"])
    wrong = sum(1 for r in rows if r["got"] is not None and not r["ok"] and not r["abstain"])
    print("== 汇总 ==")
    print(f"  答对 {ok} / {len(rows)}")
    print(f"  弃权 {ab} ／ 回声 {e} ／ 答了另一扇（错）{wrong}")
    print()
    if ab > 0:
        print("  弃权的那些都是什么理由：")
        from collections import Counter
        c = Counter()
        for r in rows:
            if r["abstain"]:
                c[r["answer"]] += 1
        for k, v in c.most_common(5):
            print(f"    ×{v}  {k!r}")
        print()

    print("== PRE-REG 判据 ==")
    if ok >= 20:
        print(f"  答对 {ok} ≥ 20 ⇒ 判【它认『穿过』是走，只不认『写着』】")
    elif ok <= 5:
        print(f"  答对 {ok} ≤ 5 ⇒ 判【它只认那套原措辞，换任何说法都不认】")
    else:
        print(f"  答对 {ok}（6~19）⇒ 判【分不开】")
    print()
    print("  基线（旧模板，§五十九 重判后）：答对 48 / 60")
    print()
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v62_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
