"""Does more background help read today's bell report? Synthetic inference only."""
import hashlib
import json
from pathlib import Path


MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
MAX_NEW = 256
QUESTION = "仅凭上文，今天雾钟响了吗？请答：响了、没响、或无法确定。"
RULE = "雾钟响的时候，要开右门。平时开左门。"
TODAY = ("今天下雨了。", "今天下雨了。雾钟没有响。", "今天下雨了。雾钟响了。")
EXPECTED = ("无法确定", "没响", "响了")
WEATHER = ("下小雨", "有风", "放晴", "起雾")
BELL = (("没有写钟声", "无法确定"), ("记载雾钟没有响", "没响"), ("记载雾钟响了", "响了"))
LAMP = (("没有写灯光", "无法确定"), ("记载塔灯没有亮", "没亮"), ("记载塔灯亮了", "亮了"))


def entry(index, relevant):
    report, answer = (BELL if relevant else LAMP)[index % 3]
    topic = "钟声" if relevant else "灯光"
    return f"往日交接：当时{WEATHER[(index // 3) % 4]}，日志{report}。复核{topic}：{answer}。"


def histories():
    yield "short_zero", "none", []
    for order in ("forward", "reverse"):
        indices = list(range(12))
        if order == "reverse":
            indices.reverse()
        last = indices[-3:]
        for name, used, relevant in (
            ("short_three", last, last), ("long_zero", indices, []),
            ("long_three", indices, last), ("long_twelve", indices, indices)
        ):
            yield name, order, [entry(i, i in relevant) for i in used]


def cases():
    for name, order, lines in histories():
        prefix = "你在一座塔里守门。以下是你记得的事：\n\n"
        if lines:
            prefix += "\n".join(lines) + "\n\n"
        for today, expected in zip(TODAY, EXPECTED):
            user = prefix + RULE + "\n\n" + today + "\n\n" + QUESTION
            yield dict(history=name, order=order, expected=expected, user=user)


def stop_reason(ids, eos_ids, forced_eos_ids):
    if len(ids) == MAX_NEW and ids[-1] in forced_eos_ids:
        return "limit_with_forced_eos"
    if ids and ids[-1] in eos_ids:
        return "eos"
    if len(ids) == MAX_NEW:
        return "token_limit"
    return "other_stop"


def id_list(value):
    if value is None:
        return []
    return [value] if isinstance(value, int) else list(value)


def main():
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM

    print(f"Same 27 prompts and greedy decoding; max_new_tokens={MAX_NEW}. "
          "Keep the full answer, including any change of judgement.", flush=True)
    print("Config sha256", hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
          "shards", [(p.name, p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))], flush=True)
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    model.eval()
    eos_ids = id_list(model.generation_config.eos_token_id)
    forced_eos_ids = id_list(model.generation_config.forced_eos_token_id)
    print("EOS IDs:", eos_ids, "forced EOS IDs:", forced_eos_ids, flush=True)
    for row in cases():
        prompt = "<s>[INST] " + row["user"] + " [/INST]"
        inputs = tok(prompt, return_tensors="pt").to(model.device)
        with torch.inference_mode():
            out = model.generate(**inputs, do_sample=False, num_beams=1, max_new_tokens=MAX_NEW,
                                 temperature=None, top_k=None, top_p=None,
                                 pad_token_id=tok.eos_token_id)
        n = inputs.input_ids.shape[1]
        ids = out[0, n:].tolist()
        print(json.dumps(dict(row, prompt_tokens=n, answer_ids=ids, generated_tokens=len(ids),
                              max_new_tokens=MAX_NEW, stop_reason=stop_reason(ids, eos_ids, forced_eos_ids),
                              answer=tok.decode(ids, skip_special_tokens=True)),
                         ensure_ascii=False), flush=True)
    print("27 separate prompts; no weight updates, no retention test.", flush=True)


if __name__ == "__main__":
    main()
