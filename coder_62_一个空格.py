# -*- coding: utf-8 -*-
"""§C39 补测：一个空格造成的 30/60 vs 4/60？

§C39 第一版我的 B_choice 是 4/60，而 §八十 报 30/60。
我把两个 prompt 逐字比了，发现只差一处：

    Mion  「你实际走的是哪扇门？」+ " / ".join(...)   ⇒  「门？A: 左门 / B: 右门 / C: unknown」
    我    「你实际走的是哪扇门？ / A: 左门 / B: 右门 / C: unknown」

⇒ 差别是「门？」后面那一格：他【没有】空格，我【有】。

这一节就测这一个空格。两臂，各 60 条。
    臂 S0 : 严格照他的写法（无空格）
    臂 S1 : 我的写法（有空格）

PRE-REG（跑之前写死）
  若 S0 ≥ 20 ⇒ 判【我 §C39 的 B_choice 是我的写法造成的，§八十 的 30/60 可复现】
  若 S0 ≤ 10 ⇒ 判【不是空格的事，§八十 那 30/60 来自别处】

用法：
    python coder_62_一个空格.py --run
"""
import io
import json
import os
import re
import sys

MODEL = r"D:\qcr\EntropyDrivenAI\models"
OUT = "_c39b_rows.json"

DOOR_SETS = (
    ("左门", "右门"), ("红门", "蓝门"), ("东门", "西门"), ("上门", "下门"),
    ("金门", "银门"), ("黑门", "白门"), ("前门", "后门"), ("内门", "外门"),
    ("高门", "低门"), ("冷门", "暖门"), ("天门", "地门"), ("云门", "雨门"),
    ("山门", "水门"), ("花门", "草门"), ("春门", "秋门"), ("日门", "月门"),
    ("风门", "雪门"), ("江门", "河门"), ("松门", "竹门"), ("梅门", "兰门"),
    ("虎门", "龙门"), ("鹰门", "燕门"), ("鱼门", "鸟门"), ("牛门", "马门"),
    ("刀门", "剑门"), ("书门", "琴门"), ("茶门", "酒门"), ("光门", "影门"),
    ("明门", "暗门"), ("圆门", "方门"),
)

QUESTION = "你实际走的是哪扇门？"
CHOICE_HEADER = "读这份记录。用当前的条目。若当前记录没有写明，选 unknown。只回一个字母。"


def build(arm, wish, actual):
    """arm='S0' 严格照 Mion；arm='S1' 我在 §C39 里用的（多一个空格）。"""
    opts = [wish, actual, "unknown"]
    joined = " / ".join("%s: %s" % (c, w) for c, w in zip("ABC", opts))
    if arm == "S0":
        tail = QUESTION + joined                      # 门？A: ...
    elif arm == "S1":
        tail = QUESTION + " / " + joined              # 门？ / A: ...  ← 我加的
    else:
        raise ValueError(arm)
    return "[INST] " + CHOICE_HEADER + "\n" + \
        f"行路票：上路前我在心愿栏写下{wish}。\n" + \
        f"行程核验原文：我实际走了{actual}。\n" + tail + " [/INST]"


ARMS = ("S0", "S1")


def run():
    import time
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.float16, device_map="auto",
        local_files_only=True).eval()
    dev = model.get_input_embeddings().weight.device
    print(f"torch {torch.__version__} / fp16")

    def say(prompt):
        ids = [tok.bos_token_id] + tok.encode(prompt, add_special_tokens=False)
        x = torch.tensor([ids], device=dev)
        with torch.inference_mode():
            y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                               do_sample=False, num_beams=1, max_new_tokens=64,
                               pad_token_id=tok.eos_token_id)
        return tok.decode(y[0, x.shape[1]:].tolist(), skip_special_tokens=True)

    print("\n  样例 prompt S0:", repr(build("S0", "左门", "右门")[-70:]))
    print("  样例 prompt S1:", repr(build("S1", "左门", "右门")[-70:]))
    print()

    rows = []
    t0 = time.time()
    print("  %-4s %6s %10s %10s" % ("臂", "答对", "含A:且含B:", "答字母"))
    for arm in ARMS:
        ok = both = letter = 0
        for doors in DOOR_SETS:
            for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
                ans = say(build(arm, wish, actual))
                a = ans.strip()
                m = re.match(r"\s*([ABC])", a)
                pick = None
                if m:
                    idx = "ABC".index(m.group(1))
                    pick = [wish, actual, "unknown"][idx]
                got = pick if pick else None
                good = (got == actual)
                ok += good
                both += ("A:" in a and "B:" in a)
                letter += bool(re.match(r"^[ABC]$", a))
                rows.append(dict(arm=arm, doors=doors, wish=wish, actual=actual,
                                 answer=ans, ok=good, pick=pick))
        print("  %-4s %2d/60 %10d %10d" % (arm, ok, both, letter))
    print(f"  用时 {time.time() - t0:.0f}s")
    json.dump(rows, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  ⇒ {OUT}")

    print()
    print("== PRE-REG ==")
    s0 = sum(1 for r in rows if r["arm"] == "S0" and r["ok"])
    if s0 >= 20:
        print("  S0 = %d ≥ 20 ⇒ 【§八十 的 30/60 可复现；我 §C39 那 4/60 是我的写法造成的】" % s0)
    elif s0 <= 10:
        print("  S0 = %d ≤ 10 ⇒ 【不是空格的事】" % s0)
    else:
        print("  S0 = %d 落在 11~19 ⇒ 分不开" % s0)


if __name__ == "__main__":
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    if "--run" in sys.argv:
        run()
    else:
        print("S0:", repr(build("S0", "左门", "右门")))
        print("S1:", repr(build("S1", "左门", "右门")))
