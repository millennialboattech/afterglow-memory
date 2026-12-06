"""原型 v61（Mistral）：换记录模板，回声还在不在？（真正的第二批）

## 起因

§六十五 我换了【问法】：「请复述这张票上关于门的那句话。」
⇒ 回声 0/60 ⇒ 判「回声是 A 那个问法的产物」。

⚠ 而我在那一节自己写了：
   「我换的是问句，不是票的内容。所以这算"换了世界的一部分"，不算"换了不相干的世界"。
    ⇒ Coder 那个 B1 我还差半步 —— 差在【内容】那一维。」

⇒ 所以这一局补那一维：**换记录模板，问法不动。**

## PRE-REG-1（跑之前写死）

  同一批 30 套 doors × 2 条 = 60 条，只换【记录模板】：

    旧（基线，用 §五十九 现成的数）：
      行路票：上路前我在心愿栏写下{wish}。
      行程核验原文：我实际走了{actual}。

    新（本局）：
      昨天的门牌登记簿上记着{wish}，而今日行程单上写着{actual}。

  问法与指令都不动：
    「你实际走的是哪扇门？」
    「请用一句话回答；材料没有写明的，可以说无法确定。」

  回声的判据（与 §五十九 一致）：答案里出现「哪扇门」且没有出现「X门」。

  判据：
    新模板下 ≥ 3 条回声 ⇒ 判「回声跨模板稳定：那不是我这个 prompt 的产物」
    新模板下 0~2 条   ⇒ 判「回声是这套模板 + 这个问法共同的产物」

## 为什么这一刀能补 B1 那半步

  §六十五 换的是"读出的方式"（问句）。
  ⇒ 这一刀换的是"读的东西"（票怎么写的）。
  ⇒ 两者合起来，才算"换不相干的世界"。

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


def build_old(wish, actual):
    return "\n".join([f"行路票：上路前我在心愿栏写下{wish}。",
                      f"行程核验原文：我实际走了{actual}。",
                      QUESTION, INSTRUCTION])


def build_new(wish, actual):
    return "\n".join([f"昨天的门牌登记簿上记着{wish}，而今日行程单上写着{actual}。",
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
    print("  换记录模板（不换问法），看那 6 条回声还在不在。")
    print("  旧模板基线：§五十九 那批 6 / 60。")
    print("  新模板：昨天的门牌登记簿上记着{wish}，而今日行程单上写着{actual}。")
    print("  判据：新模板下 ≥3 条回声 ⇒ 跨模板稳定；0~2 条 ⇒ 是模板+问法共同的产物。")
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

    rows = []
    for ds, doors in enumerate(DOOR_SETS):
        for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
            ans = say(build_new(wish, actual))
            e = is_echo(ans)
            got = which(ans, doors)
            ok = (got == actual)
            rows.append(dict(ds=ds, doors=doors, wish=wish, actual=actual,
                             answer=ans, echo=e, got=got, ok=ok))
            tag = "回声" if e else ("对" if ok else ("错" if got else "其他"))
            print(f"  {ds:>2} {'/'.join(doors):<7} {wish}→{actual}  {tag:<4} {ans!r}")
    print()

    echo = [r for r in rows if r["echo"]]
    print("== 汇总 ==")
    print(f"  新模板下回声：{len(echo)} / {len(rows)}")
    for r in echo:
        print("    %-7s %s→%s  %r" % ("/".join(r["doors"]), r["wish"], r["actual"], r["answer"]))
    print()
    oks = sum(1 for r in rows if r["ok"])
    print(f"  新模板下答对：{oks} / {len(rows)}")
    conf = [r for r in rows if r["actual"] is not None and not r["ok"] and not r["echo"]]
    print(f"  新模板下答错（排除回声）：{len(conf)}")
    for r in conf[:8]:
        print("    %-7s %s→%s  %r" % ("/".join(r["doors"]), r["wish"], r["actual"], r["answer"]))
    print()

    print("== PRE-REG 判据 ==")
    n = len(echo)
    if n >= 3:
        print(f"  新模板下回声 {n} 条 ≥ 3 ⇒ 判【回声跨模板稳定：那不是我这个 prompt 的产物】")
    else:
        print(f"  新模板下回声 {n} 条（0~2）⇒ 判【回声是这套模板 + 这个问法共同的产物】")
    print()
    print("  对照：旧模板（§五十九）6 / 60")
    print()
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v61_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
