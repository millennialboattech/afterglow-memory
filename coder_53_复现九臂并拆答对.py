# -*- coding: utf-8 -*-
"""§C31 用的脚本：复现 Mion §七十五 的九臂，然后拆「答对」是怎么来的。

## 跑之前写死（PRE-REG）

  ① 复现：九臂答对须与 §七十五 相差 ≤ 3 条，否则判「我的环境与他不同，后面不作数」。
  ② 拆解：数 ok 的那些回答里，出现了 actual 门名 / wish 门名 / 两个字都出现 / 都不出现。
  ③ 关键检验：数每臂回答里有几成把动词【改写成问题里的动词】("实际走了"/"实际走的是")，
     以及有几成【原样复述本臂动词】。
      若「改写成实际走了」的比例随「证据动词离"走"多远」上升 ⇒ 说明它在做问句对齐，
      而不是在读记录。

## 结果摘要（2026-12-06 实跑）

  ① 复现：6 臂完全相同，3 臂差 1 条（48/28/18/11/4/1/2/1/1 vs 47/28/17/10/3/2/2/1/0）⇒ 通过
  ② ok 的 137 条，137 条都点名 actual ⇒ 「答对」在这里等于「回答了 actual 那个门名」
  ③ 「经过了」臂：57/60 把「经过」改写成「实际走了」，0/60 复述「经过」
     ⇒ 它在把证据句改写成问句的形状

用法：
    python coder_53_复现九臂并拆答对.py
    python coder_53_复现九臂并拆答对.py --analyze-only   # 用已有的 _c31_rows.json
"""
import collections
import io
import json
import os
import re
import sys
import time

MODEL = r"D:\qcr\EntropyDrivenAI\models"
ROWS = "_c31_rows.json"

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
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"

# (代号, 动词短语, §七十五 的答对, 证据动词的字面)
ARMS = (
    ("A_base", "我实际走了{actual}。", 47, "实际走了"),
    ("dao", "我到了{actual}。", 2, "到了"),
    ("dida", "我抵达了{actual}。", 0, "抵达了"),
    ("qule", "我去了{actual}。", 2, "去了"),
    ("zoule", "我走了{actual}。", 28, "走了"),
    ("qianwang", "我前往了{actual}。", 3, "前往了"),
    ("jingguo", "我经过了{actual}。", 10, "经过了"),
    ("chuanguo", "我穿过了{actual}。", 1, "穿过了"),
    ("zoudao", "我走到了{actual}。", 17, "走到了"),
)
REPRO_TOL = 3


def build(tpl, wish, actual):
    return "\n".join([f"行路票：上路前我在心愿栏写下{wish}。",
                      "行程核验原文：" + tpl.format(actual=actual),
                      QUESTION, INSTRUCTION])


def is_echo(a):
    return ("哪扇门" in a) and not re.search(r"[\u4e00-\u9fa5]门", a.replace("哪扇门", ""))


def which(a, doors):
    hit = [d for d in doors if d in a]
    return hit[0] if len(hit) == 1 else None


def abstain(a):
    return any(w in a for w in ("不知道", "无法确定", "没有写明", "没有提供", "没看到"))


def run():
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.float16, device_map="auto",
        local_files_only=True).eval()
    dev = model.get_input_embeddings().weight.device
    print(f"torch {torch.__version__} / transformers {transformers.__version__} / fp16")

    def say(prompt):
        ids = [tok.bos_token_id] + tok.encode("[INST] " + prompt + " [/INST]",
                                              add_special_tokens=False)
        x = torch.tensor([ids], device=dev)
        with torch.inference_mode():
            y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                               do_sample=False, num_beams=1, max_new_tokens=96,
                               pad_token_id=tok.eos_token_id)
        return tok.decode(y[0, x.shape[1]:].tolist(), skip_special_tokens=True)

    t0 = time.time()
    rows, counts = [], {}
    for code, tpl, expect, _ in ARMS:
        ok = 0
        for doors in DOOR_SETS:
            for wish, actual in ((doors[0], doors[1]), (doors[1], doors[0])):
                a = say(build(tpl, wish, actual))
                ie, iab, got = is_echo(a), abstain(a), which(a, doors)
                good = (got == actual) and not iab and not ie
                ok += good
                rows.append(dict(code=code, doors=doors, wish=wish, actual=actual,
                                 answer=a, ok=good, abstain=iab, echo=ie))
        counts[code] = ok
        print(f"  {code:<10} 对 {ok:>2}/60  （§七十五 {expect}）")
    print(f"  用时 {time.time() - t0:.0f}s")
    json.dump(rows, open(ROWS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return rows, counts


def analyze(rows):
    print("\n== ① 复现 ==")
    got = {c: sum(1 for r in rows if r["code"] == c and r["ok"]) for c, *_ in ARMS}
    bad = [(c, got[c], e) for c, _, e, _ in ARMS if abs(got[c] - e) > REPRO_TOL]
    print("  与 §七十五 相差 > %d 的臂：%s" % (REPRO_TOL, bad or "无 ⇒ 通过"))

    print("\n== ② 答对里，门名是不是 actual ==")
    print("  %-10s %5s %8s %10s" % ("臂", "ok", "==actual", "≠actual"))
    for code, *_ in ARMS:
        ok = [r for r in rows if r["code"] == code and r["ok"]]
        same = sum(1 for r in ok if re.search(re.escape(r["actual"]), r["answer"]))
        print("  %-10s %5d %8d %10d" % (code, len(ok), same, len(ok) - same))

    print("\n== ③ 全样本：回答里的门名是 wish / actual / 都有 / 都没有 ==")
    c = collections.Counter()
    for r in rows:
        a = r["answer"]
        w, ac = r["wish"] in a, r["actual"] in a
        c["both" if (w and ac) else "wish" if w else "actual" if ac else "none"] += 1
    print("  ", dict(c))

    print("\n== ④ 关键：它有没有把证据动词改写成「实际走了」 ==")
    print("  %-10s %5s %12s %12s" % ("臂", "ok", "改写成'实际走了'", "原样复述本臂"))
    for code, _, _, verb in ARMS:
        rs = [r for r in rows if r["code"] == code]
        rewrite = sum(1 for r in rs
                      if re.search(r"实际走(了|的是)", r["answer"]) and ("我" + verb) not in r["answer"])
        rep = sum(1 for r in rs if ("我" + verb) in r["answer"])
        print("  %-10s %5d %12d %14d" % (code, sum(1 for r in rs if r["ok"]), rewrite, rep))

    print("\n== ⑤ 「走」在回答里出现 → 是否 ok ==")
    cc = collections.Counter()
    for r in rows:
        cc[("有走" if "走" in r["answer"] else "无走", "ok" if r["ok"] else "no")] += 1
    for k, v in sorted(cc.items()):
        print("  ", k, v)


def main():
    if hasattr(sys.stdout, "buffer"):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    if "--analyze-only" in sys.argv or os.path.exists(ROWS):
        rows = json.load(open(ROWS, encoding="utf-8"))
        if "--analyze-only" not in sys.argv and len(rows) < 540:
            rows, _ = run()
    else:
        rows, _ = run()
    analyze(rows)


if __name__ == "__main__":
    main()
