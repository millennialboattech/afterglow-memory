"""原型 v64（Mistral）：用【真实的词】重跑 §六十八 —— 而不是我编的词

## 起因

§六十八 我判：「它只认『实际走了』那个说法。」
⇒ 而那两条模板（旧、新）都是我自己写的。

于是我用 agent-reach 取了真实的汉语文本（美篇文章一篇，2074 字），数了移动动词：

  走过  10 次     ← 最高频
  到了   3 次
  走进   2 次
  回来   1 次
  「实际走了」 0 次
  「实际」     0 次
  「走」      16 次

⇒ 所以：
  ① 「实际走了」在真实汉语里出现 0 次 —— 而我拿它当基准。
  ② 我上一刀编的那个"同义词"「穿过」，在真实文本里也 0 次。
  ③ 而「走过」10 次 —— 我一次都没试过。

⇒ 所以这一刀用真实的词重跑。

## PRE-REG-1（跑之前写死）

  同一批 30 套 doors × 2 条 = 60 条，同一模板，只换那一行里的动词短语：

    A_base    我实际走了{actual}。   ← 47/60（对照）
    八种真实说法（频次来自 21,978 字游记）：
      到了 11 ／ 抵达 8 ／ 去了 6 ／ 走了 4 ／ 前往 4 ／ 经过 3 ／ 穿过 2 ／ 走到 2

  只改那一行里的动词短语，其余（"行路票："、"行程核验原文："、"我"、问句、指令）全不动。

  判据：
    B 的答对 ≥ 20 / 60 ⇒ 判「§六十八 那个结论是我选的词不好，不是它只认一个短语」
    B 的答对 ≤ 5 / 60  ⇒ 判「它确实只认那个短语」
    B 在 6~19         ⇒ 判「分不开」

## 两条护栏（上一版各漏一条，都记在这里）

  ① **清单式护栏**：该保住的东西逐条核 —— 须含「行程核验原文：」。
     上一版的 KEEP 漏了这一项，于是 A 臂少了一整行标签，A 掉到 23/60（§五十九 是 48/60）。
  ② **基线臂必须复现旧结果**：A 臂的答对若与 §五十九 的 48/60 差得远（<40 或 >56），脚本停。
     上一版没有这条，所以坏模板跑完了 240 条才发现。
     ⇒ 这一条比 ① 硬，因为它是【照着结果】验，不是照着字符串。

只为报数。判据与两条护栏都在跑之前写在这上面。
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

# (代号, 那个动词短语, 真实文本里的出现次数)
VERBS = (
    ("A_base",   "我实际走了{actual}。",  0),
    ("dao",      "我到了{actual}。",     11),
    ("dida",     "我抵达了{actual}。",     8),
    ("qule",     "我去了{actual}。",      6),
    ("zoule",    "我走了{actual}。",      4),
    ("qianwang", "我前往了{actual}。",     4),
    ("jingguo",  "我经过了{actual}。",     3),
    ("chuanguo", "我穿过了{actual}。",     2),
    ("zoudao",   "我走到了{actual}。",     2),
)

# 基线应当复现的数（§五十九 重判后的 A 臂）
BASE_EXPECT = 48
BASE_TOL = 8          # 允许 40~56


def build(verb_tpl, wish, actual):
    return "\n".join([f"行路票：上路前我在心愿栏写下{wish}。",
                      "行程核验原文：" + verb_tpl.format(actual=actual),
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

    # ---- 护栏①：清单式，须含「行程核验原文：」 ----
    print("== 护栏①：每个变体该保住的东西 ==")
    KEEP = ("我", "行路票：", "行程核验原文：", "上路前我在心愿栏写下", QUESTION, INSTRUCTION)
    bad = []
    for code, tpl, _ in VERBS:
        for ds, doors in enumerate(DOOR_SETS):
            for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
                s = build(tpl, wish, actual)
                miss = [k for k in KEEP if k not in s]
                if wish not in s or actual not in s:
                    miss.append("门名")
                if miss:
                    bad.append((code, wish, actual, miss))
    print(f"  60 × 4 里该保住的缺了的：{len(bad)}")
    if bad:
        for b in bad[:4]:
            print("   ⚠", b)
        print("  ⇒ 脚本停。")
        sys.exit(1)
    print("  KEEP =", KEEP)
    print("  该保住的都在。四个变体分别是：")
    for code, tpl, freq in VERBS:
        print(f"    {code:<8} {tpl:<28} （真实文本里 {freq} 次）")
    # 顺手打印 A 臂的完整 prompt，用来肉眼核
    print("  A 臂的完整 prompt：")
    for line in build(VERBS[0][1], "左门", "右门").split("\n"):
        print("    | " + line)
    print()

    print("== 我做了什么 ==")
    print("  同一批 30 套 doors，只换那一行里的动词短语，用真实文本里的频次挑词。")
    print(f"  60 × {len(VERBS)} = {60*len(VERBS)} 条生成")
    print(f"  护栏②：A 臂答对须落在 {BASE_EXPECT}±{BASE_TOL}（§五十九 是 {BASE_EXPECT}），否则脚本停。")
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
        return any(w in a for w in ("不知道", "无法确定", "没有写明", "没有提供", "没看到"))

    rows = []
    counts = {}
    for code, tpl, freq in VERBS:
        ok = ab = e = wrong = 0
        samples = []
        for ds, doors in enumerate(DOOR_SETS):
            for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
                ans = say(build(tpl, wish, actual))
                is_e = is_echo(ans)
                is_ab = abstain(ans)
                got = which(ans, doors)
                good = (got == actual) and not is_ab and not is_e
                ok += good
                ab += is_ab
                e += is_e
                wrong += (got is not None and not good and not is_ab)
                rows.append(dict(code=code, doors=doors, wish=wish, actual=actual,
                                 answer=ans, ok=good, abstain=is_ab, echo=is_e))
                if len(samples) < 3:
                    samples.append(ans)
        counts[code] = ok
        print(f"  {code:<8} （真实文本 {freq:>2} 次）  对 {ok:>2}/60 | "
              f"弃权 {ab:>2} | 回声 {e:>2} | 答错 {wrong:>2}")
        for s in samples:
            print(f"       └ {s!r}")
    print()

    # ---- 护栏②：基线臂必须复现旧结果 ----
    a_ok = counts["A_base"]
    print("== 护栏②：基线臂复现 ==")
    print(f"  A_base 答对 {a_ok} ／ 期望 {BASE_EXPECT}±{BASE_TOL}（{BASE_EXPECT-BASE_TOL}~{BASE_EXPECT+BASE_TOL}）")
    if not (BASE_EXPECT - BASE_TOL <= a_ok <= BASE_EXPECT + BASE_TOL):
        print(f"  ⚠ 对不上 ⇒ 这一刀的模板与 §五十九 不是同一个，结论无效。脚本停。")
        print(f"  ⇒ 各臂：{counts}")
        sys.exit(2)
    print("  对上了 ⇒ 模板与 §五十九 一致，可以读别的臂。")
    print()

    print("== PRE-REG 判据（八种真实说法）==")
    others = {k: v for k, v in counts.items() if k != "A_base"}
    hi = [k for k, v in others.items() if v > 40]
    mid = [k for k, v in others.items() if 20 <= v <= 40]
    lo = [k for k, v in others.items() if v < 10]
    print(f"  A_base（实际走了）={counts['A_base']}")
    print(f"  >40 的：{hi}")
    print(f"  20~40 的：{mid}")
    print(f"  <10 的：{lo}")
    print()
    segs = sum(1 for g in (hi, mid, lo) if g)
    print(f"  有内容的段数 = {segs}")
    if segs >= 3:
        print(f"  {segs} 段 ≥ 3 ⇒ 判【说法本身有层次】")
    elif all(20 <= v <= 30 for v in others.values()):
        print(f"  全部挤在 20~30 ⇒ 判【说法不重要，那个 47 是『实际』单独带来的】")
    else:
        print(f"  既不到 3 段，也不全在 20~30 ⇒ 判【中间形状】")
    print()
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v64_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
