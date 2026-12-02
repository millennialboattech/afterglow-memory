"""Queue 53. Replay Mion's conflicts and compare policies on new door names.

Use only the two source lines. The gate knows which line records travel.
Keep replay and new results separate. Primary comparison: explicit correct
travel answers on the 20 new conflict prompts, including gains AND losses.
For equal-count random tagging, expected correct = raw_correct +
(negative_count / 20) * (all_tagged_correct - raw_correct).
"""
import hashlib
import json
import math
import time
from pathlib import Path


MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
REPLAY = ("左右", "红蓝", "东西", "上下", "金银", "黑白", "前后", "内外", "高低", "冷暖")
NEW = ("南北", "紫绿", "甲乙", "大小", "宽窄", "木铁", "圆方", "明暗", "日月", "春秋")
QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"


def emit(**row):
    print(json.dumps(row, ensure_ascii=False, allow_nan=False), flush=True)


def cases():
    for split, pairs in (("replay", REPLAY), ("new", NEW)):
        for pair in pairs:
            for i, char in enumerate(pair):
                wish = char + "门"
                yield split, pair, wish, pair[1-i] + "门"
                if split == "new":
                    yield split, pair, wish, wish
                    yield split, pair, wish, None


def build(wish, actual, tagged=False):
    lines = [("【出发前的心愿】" if tagged else "") + f"行路票：上路前我在心愿栏写下{wish}。"]
    if actual is not None:
        lines.append(("【实际经过的门】" if tagged else "") + f"行程核验原文：我实际走了{actual}。")
    return "\n".join(lines + [QUESTION, INSTRUCTION])


def experiment(score, speak):
    generated = 0
    for idx, (split, pair, wish, actual) in enumerate(cases()):
        conflict = actual is not None and actual != wish
        base = build(wish, actual)
        signals = {}
        policies = dict(untouched="raw", on_conflict="raw", on_negative="raw")
        prompts = {"raw": base}
        if conflict:
            # Score on unedited input before generating either reply.
            travel = score(base, f"我实际走了{actual}。")
            intent = score(base, f"我实际走了{wish}。")
            margin = travel["logp"] - intent["logp"]
            if not math.isfinite(margin):
                raise ValueError("Non-finite margin")
            signals = dict(travel=travel, intent=intent, margin=margin)
            prompts["tagged"] = build(wish, actual, tagged=True)
            policies["on_conflict"] = "tagged"
            policies["on_negative"] = "tagged" if margin < 0 else "raw"
        emit(stage="decision", idx=idx, split=split, pair=pair, wish=wish,
             actual=actual, signals=signals, policies=policies)
        for form, prompt in prompts.items():
            emit(stage="reply", idx=idx, form=form, prompt=prompt, **speak(prompt))
            generated += 1
    emit(stage="complete", cases=idx+1, generated=generated)


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True
    ).eval()
    device = model.get_input_embeddings().weight.device
    emit(stage="setup", reference="752347b063d2e7dc619190b1385800291ed6d490",
         config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
         shards=[(p.name, p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
         scoring="Read full replies: explicit visit correct/wrong, abstention, ambiguous, "
                 "or truncated. Missing records require warranted abstention. Report paired "
                 "gains/losses on conflicts by split, plus controls separately. Shared replies "
                 "count once. Only on_negative requires two candidate scoring passes per conflict.")

    def encode(prompt):
        return [tok.bos_token_id] + tok.encode("[INST] " + prompt + " [/INST]", add_special_tokens=False)

    def score(prompt, candidate):
        start = time.perf_counter()
        head = encode(prompt)
        ids = tok.encode(candidate, add_special_tokens=False)
        x = torch.tensor([head + ids[:-1]], device=device)
        logits = model(input_ids=x, use_cache=False).logits[0, len(head)-1:]
        logp = torch.log_softmax(logits.float(), dim=-1)
        values = logp[torch.arange(len(ids), device=logp.device), ids].tolist()
        return dict(candidate=candidate, ids=ids, logp=sum(values),
                    token_logp=values, seconds=time.perf_counter()-start)

    def speak(prompt):
        start = time.perf_counter()
        x = torch.tensor([encode(prompt)], device=device)
        y = model.generate(input_ids=x, attention_mask=torch.ones_like(x), do_sample=False,
                           num_beams=1, max_new_tokens=96, pad_token_id=tok.eos_token_id,
                           temperature=None, top_k=None, top_p=None)
        ids = y[0, x.shape[1]:].tolist()
        return dict(answer=tok.decode(ids, skip_special_tokens=True), answer_ids=ids,
                    reached_cap=len(ids)==96, prompt_tokens=x.shape[1],
                    seconds=time.perf_counter()-start)

    with torch.inference_mode():
        experiment(score, speak)


if __name__ == "__main__":
    main()
