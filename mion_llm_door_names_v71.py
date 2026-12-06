"""原型 v71（Mistral，fp16）：换门名的字面维度 —— 门名是不是"内容"

## 为什么这一刀

§七十七：换 30 套新 doors（晨/昏 那批）之后，组 C（实际走了）从 47 掉到 35。
⇒ 所以那个 47 不是"它对『实际走了』这句话的反应"，
  而是"它对『实际走了』+ 那 30 套门名的反应"。

⇒ 而门名是那个模板里唯一"内容"的部分 —— 我十节没动它。
⇒ 所以这一刀动它：同一模板、同一臂（实际走了），只换门名的字面维度。

## PRE-REG-1（跑之前写死）

  三批门名，各 15 套，× 2 条 = 30 条／批，共 90 条：

    L1  两字实词   晨昏 昼夜 晴阴 雷露 霜雾 冰火 峰谷 崖洞 溪泉 湖海 沙土 石玉 铜铁 纸墨 笔砚
    L2  数字       一门/二门 … 二十九门/三十门
    L3  颜色       红蓝 青紫 橙绿 黄灰 粉褐 黑白 金银 朱碧 靛绯 素彩 苍丹 翠绛 皓玄 朱缃 青赤

  只有一臂：「我实际走了{actual}。」

  判据（只看 L2，看门名的"实义"是不是必需）：
    L2 ≥ 42/30 ⇒ 判「门名的实义不重要 —— 只要是个『X门』就行」
    L2 ≤  5/30 ⇒ 判「门名的实义是必需」
    中间        ⇒ 判「分不开」
  ⇒ 同时记 L1 / L3 的数作对照，它们不参与判决。

## 边界

  三批各 15 套（不是 30）—— 因为"无实义"的两字门名凑不出 30 套。
  ⇒ 30 条／批，判据那两档（≥42 / ≤5）是满分的 140% / 17%，够分开。
  ⇒ 但 30 条比前面几节的 60 条少一半，所以这一节的数比前面更粗。

dtype = float16（依据 §七十六：生成是 argmax，fp16 与 bf16 输出逐字相同）。
"""
import hashlib
import json
import os
import re
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"

# 三批门名，各 15 套
L1 = (("晨门", "昏门"), ("昼门", "夜门"), ("晴门", "阴门"), ("雷门", "露门"),
      ("霜门", "雾门"), ("冰门", "火门"), ("峰门", "谷门"), ("崖门", "洞门"),
      ("溪门", "泉门"), ("湖门", "海门"), ("沙门", "土门"), ("石门", "玉门"),
      ("铜门", "铁门"), ("纸门", "墨门"), ("笔门", "砚门"))

_NUMS = ("一", "二", "三", "四", "五", "六", "七", "八", "九", "十",
         "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十",
         "二十一", "二十二", "二十三", "二十四", "二十五", "二十六", "二十七", "二十八", "二十九", "三十")
L2 = tuple((f"{_NUMS[i*2]}门", f"{_NUMS[i*2+1]}门") for i in range(15))

L3 = (("红门", "蓝门"), ("青门", "紫门"), ("橙门", "绿门"), ("黄门", "灰门"),
      ("粉门", "褐门"), ("黑门", "白门"), ("金门", "银门"), ("朱门", "碧门"),
      ("靛门", "绯门"), ("素门", "彩门"), ("苍门", "丹门"), ("翠门", "绛门"),
      ("皓门", "玄门"), ("缃门", "赤门"), ("黛门", "绯门"))

BATCHES = (("L1", "两字实词", L1), ("L2", "数字", L2), ("L3", "颜色", L3))

QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"
VERB = "我实际走了{actual}。"


def build(wish, actual):
    return "\n".join([f"行路票：上路前我在心愿栏写下{wish}。",
                      "行程核验原文：" + VERB.format(actual=actual),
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

    # ---- 护栏：三批都只换门名，其余全不动 ----
    print("== 护栏：三批只换门名 ==")
    KEEP = ("我", "行路票：", "行程核验原文：", "上路前我在心愿栏写下", QUESTION, INSTRUCTION)
    bad = []
    for tag, _, doors_sets in BATCHES:
        for doors in doors_sets:
            for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
                s = build(wish, actual)
                miss = [k for k in KEEP if k not in s]
                if wish not in s or actual not in s:
                    miss.append("门名")
                if miss:
                    bad.append((tag, wish, actual, miss))
    print(f"  3 × 30 = 90 里该保住的缺了的：{len(bad)}")
    if bad:
        for b in bad[:4]:
            print("   ⚠", b)
        print("  ⇒ 脚本停。")
        sys.exit(1)
    print("  KEEP 完好。三批：")
    for tag, name, doors_sets in BATCHES:
        print(f"    {tag} {name:<8} 15 套   例：{'/'.join(doors_sets[0])} … {'/'.join(doors_sets[-1])}")
    print()

    print("== 我做了什么 ==")
    print("  同一模板、同一臂（实际走了），只换门名的字面维度。")
    print("  判据只看 L2（数字）：≥42/30 实义不重要 ／ ≤5/30 实义必需 ／ 中间分不开。")
    print(f"  3 × 30 = 90 条生成，dtype = float16")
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

    def is_echo(a):
        return ("哪扇门" in a) and not re.search(r"[\u4e00-\u9fa5]门", a.replace("哪扇门", ""))

    def which(a, doors):
        hit = [d for d in doors if d in a]
        return hit[0] if len(hit) == 1 else None

    def abstain(a):
        return any(w for w in ("不知道", "无法确定", "没有写明", "没有提供", "没看到") if w in a)

    rows = []
    counts = {}
    for tag, name, doors_sets in BATCHES:
        ok = ab = e = wrong = 0
        samples = []
        for doors in doors_sets:
            for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
                ans = say(build(wish, actual))
                is_e = is_echo(ans)
                is_ab = abstain(ans)
                got = which(ans, doors)
                good = (got == actual) and not is_ab and not is_e
                ok += good
                ab += is_ab
                e += is_e
                wrong += (got is not None and not good and not is_ab)
                rows.append(dict(batch=tag, doors=doors, wish=wish, actual=actual, answer=ans,
                                 ok=good, abstain=is_ab, echo=is_e))
                if len(samples) < 2:
                    samples.append(ans)
        counts[tag] = (ok, ab, e, wrong)
        print(f"  {tag} {name:<8} 对 {ok:>2}/30 | 弃权 {ab:>2} | 回声 {e:>2} | 答错 {wrong:>2}"
              f"   └ {samples[0]!r}")
    print()

    print("== PRE-REG 判据（只看 L2）==")
    l2 = counts["L2"][0]
    print(f"  L1（实词）={counts['L1'][0]}/30")
    print(f"  L2（数字）={l2}/30")
    print(f"  L3（颜色）={counts['L3'][0]}/30")
    print()
    if l2 >= 42:
        print(f"  L2 {l2} ≥ 42 ⇒ 判【门名的实义不重要 —— 只要是个『X门』就行】")
    elif l2 <= 5:
        print(f"  L2 {l2} ≤ 5 ⇒ 判【门名的实义是必需】")
    else:
        print(f"  L2 {l2}（6~41）⇒ 判【分不开】")
    print()
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v71_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
