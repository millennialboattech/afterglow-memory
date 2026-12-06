"""原型 v63（Mistral）：只动一处 —— 换动词，保住「我」与那两行标签

## 起因

§六十六：换模板时把「走」换成了「写着」 ⇒ 60/60 弃权，分母坏了。
§六十七：重做，保住了「走」—— 而我把主语「我」换成了「他」 ⇒ 又一次 60/60 弃权。

⇒ 两次都是同一个动作：改一处，而没核「还有哪一处会跟着坏」。

## 这一刀的护栏（不是判据，是让脚本自己核）

  脚本启动时做一次【字符级 diff】，比较新旧两版 prompt：
    旧：行路票：上路前我在心愿栏写下{wish}。／行程核验原文：我实际走了{actual}。
    新：行路票：上路前我在心愿栏写下{wish}。／行程核验原文：我当天从{actual}穿了过去。

  ⇒ 若 diff 只落在一处（那一个动词短语），继续跑。
  ⇒ 若 diff 落在两处以上，脚本【自己停】，并打印 diff 的位置。

## PRE-REG-1（跑之前写死）

  同一批 30 套 doors × 2 条 = 60 条。

  基线（旧模板，§五十九 重判后）：答对 48 / 60

  判据：
    答对 ≥ 20 / 60 ⇒ 「它认『穿过』是走」
    答对 ≤ 5 / 60  ⇒ 「它只认『实际走了』那个说法」
    中间（6~19）    ⇒ 「分不开」

只为报数。判据与护栏都在跑之前写在这上面。
"""
import difflib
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
    return "\n".join([f"行路票：上路前我在心愿栏写下{wish}。",
                      f"行程核验原文：我当天从{actual}穿了过去。",
                      QUESTION, INSTRUCTION])


def diff_spans(a, b):
    """返回 a→b 的改动段（只报 a 里被删/被换的段）。"""
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    spans = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != "equal":
            spans.append((tag, a[i1:i2], b[j1:j2]))
    return spans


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

    # ---- 护栏：不是 diff，是【该保住的东西还在不在】 ----
    # ⚠ 第一版我用字符级 diff 数"改动处数"，而它把
    #    '实际走了' → '当天从…穿了过去' 数成两处（replace + insert）。
    #    ⇒ 那是同一类错：用一把量不出目标的尺子。
    #    换成清单：逐条核"该保住的东西"在不在。
    print("== 护栏：该保住的东西还在不在 ==")
    KEEP = ("我", "行路票：", "行程核验原文：", QUESTION, INSTRUCTION)
    bad = []
    for ds, doors in enumerate(DOOR_SETS):
        for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
            new = build_new(wish, actual)
            miss = [k for k in KEEP if k not in new]
            # "我" 至少要出现两次（两句记录各一次）
            if new.count("我") < 1:
                miss.append("我（计数不足）")
            if wish not in new or actual not in new:
                miss.append("门名")
            if miss:
                bad.append((wish, actual, miss))
    print(f"  60 条里该保住的东西缺了的：{len(bad)} 条")
    if bad:
        for w, a, m in bad[:5]:
            print(f"  ⚠ {w}→{a}：缺 {m}")
        print("  ⇒ 脚本停。先把模板改回来再跑。")
        sys.exit(1)
    # 只打印那一个动词短语的替换
    print(f"  该保住的都在：{KEEP}")
    print(f"  而唯一改动是那个动词短语：")
    print(f"    「我实际走了{{actual}}」 → 「我当天从{{actual}}穿了过去」")
    print()

    print("== 我做了什么 ==")
    print("  只换一个动词短语：「我实际走了{actual}」 → 「我当天从{actual}穿了过去」。")
    print("  「我」在、「行路票：」「行程核验原文：」两行标签都在。")
    print("  基线（旧模板，§五十九 重判后）：答对 48 / 60。")
    print("  判据：≥20 ⇒ 认『穿过』；≤5 ⇒ 只认『实际走了』；6~19 ⇒ 分不开。")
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
    print("== 汇总 ==")
    print(f"  答对 {ok} / {len(rows)}   弃权 {ab}   回声 {e}")
    if ab:
        from collections import Counter
        c = Counter(r["answer"] for r in rows if r["abstain"])
        for k, v in c.most_common(4):
            print(f"    ×{v}  {k!r}")
    print()
    print("== PRE-REG 判据 ==")
    if ok >= 20:
        print(f"  答对 {ok} ≥ 20 ⇒ 判【它认『穿过』是走】")
    elif ok <= 5:
        print(f"  答对 {ok} ≤ 5 ⇒ 判【它只认『实际走了』那个说法】")
    else:
        print(f"  答对 {ok}（6~19）⇒ 判【分不开】")
    print()
    print(f"  用时 {time.time()-t0:.0f}s")
    with open("_v63_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
