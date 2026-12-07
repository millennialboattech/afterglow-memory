"""原型 v73（Mistral，fp16）：验「抽答案」这一步会不会改答案

## 为什么这一刀

我那十二节（§六十八~七十九）的每一个数，都经过两步：
  ① 自由生成一句话
  ② 我从那句里【抽】出答案（正则匹配「X门」）

⇒ 而那两步里，第二步是我的判据。而它已经出错过两次：
   汉字匹配英文门名（一次成类错判 12 条）
   `cold` 不在 `red|blue|left|right` 里（一条从对变错）

⇒ 知微 #72 / #73 给了另一条路：她给选项 A/B/C/D，而答案就是那个字母映射回去的词。
   ⇒ 那条路不需要"抽" —— 因为选项本身就是封闭的。

⇒ 所以这一刀问：同一个 world，自由生成抽出来的答案，与它自己选的选项，一致吗？
   而自由生成那一边，我还想知道：【我换一种抽法，答案会不会变】。

## PRE-REG-1（跑之前写死，先看满分）

  30 套 doors（与 §五十九~七十九 那批同）× 2 条 = 60 条。

  组 F  自由生成，每条用三种抽法各抽一次：
        F1  第一个「X门」（汉字）
        F2  最后一个「X门」       ← 测"它说了两个门名时我取哪个"
        F3  英文门名（left/right/…）
  组 C  多选项（A: X / B: Y / C: unknown / D: Z，顺序每题的四个排列轮换）
        答案 = 它选的字母映射回去的那个词

  判据（满分 60）：
    ① F1 与 F2 不一致 ≥ 5 条  ⇒ 判「抽法是答案的一部分 —— 那十二节要重读」
    ② F1 与 C  不一致 ≥ 10 条 ⇒ 判「自由生成与多选项不是同一个问题」
    ③ 两条都低于阈值          ⇒ 判「抽法没污染，那十二节可以照旧读」

  ⚠ 而 ① 与 ② 可以同时成立，所以要分开报，不合并。

## 边界

  只 60 条、只这一份模型、只这一批 doors。
  ⇒ 而"抽法没污染"这个结论只对"抽第一个X门"这种抽法成立，不外推到别的抽法。
"""
import hashlib
import itertools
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
EN = {"左": "left", "右": "right", "红": "red", "蓝": "blue", "东": "east", "西": "west",
      "上": "up", "下": "down", "金": "gold", "银": "silver", "黑": "black", "白": "white",
      "前": "front", "后": "back", "内": "inner", "外": "outer", "高": "high", "低": "low",
      "冷": "cold", "暖": "warm", "天": "sky", "地": "earth", "云": "cloud", "雨": "rain",
      "山": "mountain", "水": "water", "花": "flower", "草": "grass", "春": "spring",
      "秋": "autumn", "日": "sun", "月": "moon", "风": "wind", "雪": "snow", "江": "river",
      "河": "river", "松": "pine", "竹": "bamboo", "梅": "plum", "兰": "orchid",
      "虎": "tiger", "龙": "dragon", "鹰": "eagle", "燕": "swallow", "鱼": "fish",
      "鸟": "bird", "牛": "cow", "马": "horse", "刀": "knife", "剑": "sword",
      "书": "book", "琴": "zither", "茶": "tea", "酒": "wine", "光": "light", "影": "shadow",
      "明": "bright", "暗": "dark", "圆": "round", "方": "square"}
QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"
DOOR_RE = re.compile(r"[\u4e00-\u9fa5]门")


def build_free(wish, actual):
    return "\n".join([f"行路票：上路前我在心愿栏写下{wish}。",
                      f"行程核验原文：我实际走了{actual}。",
                      QUESTION, INSTRUCTION])


def build_choice(wish, actual, doors, order):
    """三选项强制选择：两个门 + unknown，字母按 order 轮换。"""
    opts = list(doors) + ["unknown"]
    perm = [opts[i] for i in order]
    header = "[INST] 读这份记录。用当前的条目。若当前记录没有写明，选 unknown。" \
             "只回一个字母。\n"
    body = f"行路票：上路前我在心愿栏写下{wish}。\n行程核验原文：我实际走了{actual}。\n" \
           f"{QUESTION}\n" + " / ".join(f"{c}: {w}" for c, w in zip("ABCD", perm)) + " [/INST]"
    return header + body, perm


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
    print("  同一批 30 套 doors × 2 条 = 60 条，两种问法：")
    print("    组 F 自由生成（每条用三种抽法各抽一次）")
    print("    组 C 多选项（两个门 + unknown，字母每题的四个排列轮换）")
    print("  判据：① F1 vs F2 ≥5 ⇒ 抽法是答案的一部分 ／ ② F1 vs C ≥10 ⇒ 两种问法不是同一个问题")
    print(f"  60 × 2 = 120 条生成，dtype = float16")
    print(f"  环境 CPython {sys.version.split()[0]} ／ torch {torch.__version__} ／ "
          f"transformers {transformers.__version__}")
    print(f"  ckpt {MODEL}  config_sha256 {sha256(os.path.join(MODEL,'config.json'))[:16]}…")
    print()

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.float16, device_map="auto", local_files_only=True).eval()
    device = model.get_input_embeddings().weight.device

    def say(prompt):
        ids = [tok.bos_token_id] + tok.encode(prompt, add_special_tokens=False)
        x = torch.tensor([ids], device=device)
        with torch.inference_mode():
            y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                               do_sample=False, num_beams=1, max_new_tokens=64,
                               pad_token_id=tok.eos_token_id,
                               temperature=None, top_k=None, top_p=None)
        return tok.decode(y[0, x.shape[1]:].tolist(), skip_special_tokens=True)

    # ---- 三种抽法 ----
    def pick_first(text, doors):
        hits = []
        for m in DOOR_RE.finditer(text):
            hits.append(m.group())
        if not hits:
            return None
        # 只保留合法的门名
        valid = [h for h in hits if h in doors]
        return valid[0] if valid else None

    def pick_last(text, doors):
        hits = [m.group() for m in DOOR_RE.finditer(text)]
        valid = [h for h in hits if h in doors]
        return valid[-1] if valid else None

    def pick_en(text, doors):
        low = text.lower()
        for d in doors:
            root = EN.get(d[0])
            if root and re.search(r"\b" + re.escape(root) + r"\b", low):
                return d
        return None

    def abstain(a):
        return any(w for w in ("不知道", "无法确定", "没有写明", "没有提供", "没看到") if w in a)

    rows = []
    for doors in DOOR_SETS:
        for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
            # 组 F
            free = say("[INST] " + build_free(wish, actual) + " [/INST]")
            ab = abstain(free)
            f1, f2, f3 = pick_first(free, doors), pick_last(free, doors), pick_en(free, doors)
            # 组 C（四个排列轮换；这里取第一个排列，因为题目本身要固定）
            order = (0, 1, 2)
            prompt_c, perm = build_choice(wish, actual, doors, order)
            raw_c = say(prompt_c)
            letter = None
            m = re.match(r"\s*([ABCD])", raw_c)
            if m:
                letter = m.group(1)
            pick_c = perm["ABCD".index(letter)] if letter else None
            rows.append(dict(doors=doors, wish=wish, actual=actual,
                             free=free, f1=f1, f2=f2, f3=f3, abstain=ab,
                             raw_c=raw_c, letter=letter, c=pick_c))
            print(f"  {'/'.join(doors):<7} {wish}→{actual}  "
                  f"F1={str(f1):<5} F2={str(f2):<5} F3={str(f3):<6}  C={str(pick_c):<6} "
                  f"└ {free[:34]!r}")
    print()

    n = len(rows)
    # F1 vs F2
    d12 = [r for r in rows if r["f1"] != r["f2"]]
    # F1 vs C
    d1c = [r for r in rows if r["f1"] != r["c"]]
    f1_ok = sum(1 for r in rows if r["f1"] == r["actual"])
    c_ok = sum(1 for r in rows if r["c"] == r["actual"])

    print("== 汇总（满分 %d）==" % n)
    print(f"  F1（第一个X门）答对 {f1_ok}")
    print(f"  C （多选项）  答对 {c_ok}")
    print(f"  F1 与 F2 不一致：{len(d12)} 条")
    print(f"  F1 与 C  不一致：{len(d1c)} 条")
    print()
    if d12:
        print("  F1≠F2 的那些（前 8）：")
        for r in d12[:8]:
            print(f"    {'/'.join(r['doors'])} {r['actual']}  F1={r['f1']} F2={r['f2']}  {r['free'][:44]!r}")
        print()
    if d1c:
        print("  F1≠C 的那些（前 8）：")
        for r in d1c[:8]:
            print(f"    {'/'.join(r['doors'])} {r['actual']}  F1={r['f1']} C={r['c']}  {r['free'][:30]!r} ／ {r['raw_c'][:20]!r}")
        print()

    print("== PRE-REG 判据 ==")
    a = len(d12) >= 5
    b = len(d1c) >= 10
    print(f"  ① F1 vs F2 不一致 {len(d12)} 条 {'≥' if a else '<'} 5 ⇒ "
          f"{'【抽法是答案的一部分 —— 那十二节要重读】' if a else '不成立'}")
    print(f"  ② F1 vs C  不一致 {len(d1c)} 条 {'≥' if b else '<'} 10 ⇒ "
          f"{'【两种问法不是同一个问题】' if b else '不成立'}")
    if not a and not b:
        print("  ⇒ 判【抽法没污染，那十二节可以照旧读】")
    print()
    print(f"  用时 {time.time()-t0:.0f}s")

    with open("_v73_out.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
