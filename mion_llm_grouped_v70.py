"""原型 v70（Mistral，fp16）：事前定分组，换一批新 doors —— 三层在不在

## 为什么这一刀

§七十五 我判【中间形状】，因为我那个判据按「数值段」分组，而我一直测的假设是「有没有『走』」。
⇒ 两者不一样。所以这一刀把分组写进 PRE-REG，跑之前定死。

⚠ 而只把分组写死还不够 —— 若仍用原来那 30 套 doors，那就是把旧数按新分组读一遍。
⇒ 所以同时换 30 套【新的】doors（同一模板、不同门名）。那才是一次真的重复。

## PRE-REG-1（跑之前写死）

  11 臂 × 60 条（30 套新 doors × 2 条 wish≠actual）：

    组 C  实际走了                       ← 对照
    组 A  含「走」      走了 / 走到了 / 走过了 / 走去了
    组 B  不含「走」    到了 / 去了 / 抵达了 / 前往了 / 穿过了 / 经过了

  判据：
    若「组 B 的最大 < 组 A 的最小」⇒ 判【分层成立】
    若两段重叠                ⇒ 判【不成立】

## 两条护栏（沿用）

  ① 清单式：该保住的须含「行程核验原文：」与门名。
  ② 基线：组 C 须落 48±8 —— 而这一批换了 doors，所以那一栏是参考，不是硬门槛。
     ⇒ 若组 C 掉出 40~56，脚本【不】停，但会打印警告（因为新 doors 可能本身改变基线）。

## dtype

  这一刀不做 logprob，只做生成 ⇒ 用 fp16。
  依据：Coder §C28（bf16 在这台 V100 上走 fp32 回退）+ 我 §七十六（生成是 argmax，
  fp16 与 bf16 输出逐字相同；只有 margin 这类连续量会动）。
"""
import hashlib
import json
import os
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"

# 30 套新 doors（与 §五十九~七十五 那一批不同）
DOOR_SETS = (
    ("晨门", "昏门"), ("昼门", "夜门"), ("晴门", "阴门"), ("雷门", "露门"),
    ("霜门", "雾门"), ("冰门", "火门"), ("峰门", "谷门"), ("崖门", "洞门"),
    ("溪门", "泉门"), ("湖门", "海门"), ("沙门", "土门"), ("石门", "玉门"),
    ("铜门", "铁门"), ("纸门", "墨门"), ("笔门", "砚门"), ("笛门", "箫门"),
    ("鼓门", "钟门"), ("灯门", "烛门"), ("桥门", "路门"), ("舟门", "车门"),
    ("马门", "象门"), ("鹤门", "鹿门"), ("熊门", "豹门"), ("鹅门", "鸭门"),
    ("蜂门", "蝶门"), ("槐门", "柳门"), ("桃门", "李门"), ("杏门", "枣门"),
    ("藤门", "蔓门"), ("苔门", "藓门"),
)

QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"

# (代号, 措辞, 真实文本频次, 组)
VERBS = (
    ("C_base",   "我实际走了{actual}。",  0, "C"),
    ("A_zoule",  "我走了{actual}。",      4, "A"),
    ("A_zoudao", "我走到了{actual}。",    2, "A"),
    ("A_guo",    "我走过了{actual}。",    1, "A"),
    ("A_qu",     "我走去了{actual}。",    0, "A"),
    ("B_dao",    "我到了{actual}。",     11, "B"),
    ("B_qu",     "我去了{actual}。",      6, "B"),
    ("B_dida",   "我抵达了{actual}。",    8, "B"),
    ("B_qianw",  "我前往了{actual}。",    4, "B"),
    ("B_chuan",  "我穿过了{actual}。",    2, "B"),
    ("B_jing",   "我经过了{actual}。",    3, "B"),
)

BASE_EXPECT = 48
BASE_TOL = 8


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

    # ---- 护栏① ----
    print("== 护栏①：每个变体该保住的东西 ==")
    KEEP = ("我", "行路票：", "行程核验原文：", "上路前我在心愿栏写下", QUESTION, INSTRUCTION)
    bad = []
    for code, tpl, freq, grp in VERBS:
        for doors in DOOR_SETS:
            for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
                s = build(tpl, wish, actual)
                miss = [k for k in KEEP if k not in s]
                if wish not in s or actual not in s:
                    miss.append("门名")
                if miss:
                    bad.append((code, wish, actual, miss))
    print(f"  11 × 60 = 660 里该保住的缺了的：{len(bad)}")
    if bad:
        for b in bad[:4]:
            print("   ⚠", b)
        print("  ⇒ 脚本停。")
        sys.exit(1)
    print("  KEEP 完好。11 臂：")
    for code, tpl, freq, grp in VERBS:
        print(f"    {code:<10} {tpl:<26} （真实 {freq:>2} 次）  组 {grp}")
    print()

    print("== 我做了什么 ==")
    print("  30 套【新】doors（与 §五十九~七十五 那批不同）＋ 分组写死在 PRE-REG 里。")
    print("  判据：组 B 最大 < 组 A 最小 ⇒ 分层成立。")
    print(f"  11 × 60 = 660 条生成，dtype = float16（依据 §七十六）")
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

    import re

    def is_echo(a):
        return ("哪扇门" in a) and not re.search(r"[\u4e00-\u9fa5]门", a.replace("哪扇门", ""))

    def which(a, doors):
        hit = [d for d in doors if d in a]
        return hit[0] if len(hit) == 1 else None

    def abstain(a):
        return any(w in a for w in ("不知道", "无法确定", "没有写明", "没有提供", "没看到"))

    rows = []
    counts = {}
    for code, tpl, freq, grp in VERBS:
        ok = ab = e = wrong = 0
        samples = []
        for doors in DOOR_SETS:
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
                                 answer=ans, ok=good, abstain=is_ab, echo=is_e, group=grp))
                if len(samples) < 2:
                    samples.append(ans)
        counts[code] = ok
        print(f"  {code:<10} [{grp}] 对 {ok:>2}/60 | 弃权 {ab:>2} | 回声 {e:>2} | 答错 {wrong:>2}"
              f"   └ {samples[0]!r}")
    print()

    # ---- 护栏②（这一批换了 doors，所以是警告不是硬门槛）----
    c_ok = counts["C_base"]
    print("== 护栏②：组 C 基线（参考）==")
    print(f"  C_base 答对 {c_ok} ／ 旧 doors 上是 {BASE_EXPECT}±{BASE_TOL}")
    if not (BASE_EXPECT - BASE_TOL <= c_ok <= BASE_EXPECT + BASE_TOL):
        print(f"  ⚠ 掉出 {BASE_EXPECT-BASE_TOL}~{BASE_EXPECT+BASE_TOL} —— 而这一批换了 doors，"
              f"所以不停，只记：新 doors 改变了基线。")
    else:
        print("  落在范围内 ⇒ 新 doors 没有改变基线。")
    print()

    print("== PRE-REG 判据（分组是跑之前定死的）==")
    A = {k: v for k, v in counts.items() if k.startswith("A_")}
    B = {k: v for k, v in counts.items() if k.startswith("B_")}
    bmax = max(B.values()) if B else -1
    amin = min(A.values()) if A else -1
    print(f"  组 C（实际走了）  = {c_ok}")
    print(f"  组 A（含『走』）  = {A}")
    print(f"  组 B（不含『走』）= {B}")
    print(f"  ⇒ 组 B 最大 {bmax} ／ 组 A 最小 {amin}")
    print()
    if bmax < amin:
        print(f"  {bmax} < {amin} ⇒ 判【分层成立】")
    else:
        print(f"  {bmax} ≥ {amin} ⇒ 判【两段重叠，不成立】")
    print()
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v70_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
