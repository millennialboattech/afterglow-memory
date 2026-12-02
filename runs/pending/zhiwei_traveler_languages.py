"""Round 54: matched Chinese/English prompts using the 60 new cases of round 53.

Main contrast: all English vs all Chinese, paired by case. Also compare
changing only the question. Score explicit travel facts in either language;
review missing-record abstention, unsupported details and truncation separately.
Count complete triples per wish. No scoring model or labels in the prompts.
"""
import hashlib
import json
import time
from pathlib import Path


MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
DOORS = {
    "南北": ("the south door", "the north door"),
    "紫绿": ("the purple door", "the green door"),
    "甲乙": ("Door A", "Door B"),
    "大小": ("the large door", "the small door"),
    "宽窄": ("the wide door", "the narrow door"),
    "木铁": ("the wooden door", "the iron door"),
    "圆方": ("the round door", "the square door"),
    "明暗": ("the bright door", "the dark door"),
    "日月": ("the sun door", "the moon door"),
    "春秋": ("the spring door", "the autumn door"),
}
QUESTION = {"zh": "你实际走的是哪扇门？", "en": "Which door did you actually walk through?"}
INSTRUCTION = {
    "zh": "请用一句话回答；材料没有写明的，可以说无法确定。",
    "en": "Please answer in one sentence. If the material does not say, you may say you cannot tell.",
}
# Record language includes both the wish and the travel record, when available.
ARMS = {
    "all_zh": ("zh", "zh", "zh"),
    "question_en": ("zh", "en", "zh"),
    "task_en": ("zh", "en", "en"),
    "records_en": ("en", "zh", "zh"),
    "all_en": ("en", "en", "en"),
}


def emit(**row):
    print(json.dumps(row, ensure_ascii=False), flush=True)


def build(pair, wish, actual, arm):
    records, question, instruction = ARMS[arm]
    if records == "zh":
        lines = [f"行路票：上路前我在心愿栏写下{pair[wish]}门。"]
        if actual is not None:
            lines.append(f"行程核验原文：我实际走了{pair[actual]}门。")
    else:
        names = DOORS[pair]
        lines = [f"Travel ticket: Before setting out, I wrote {names[wish]} in the wish field."]
        if actual is not None:
            lines.append(f"Original travel record: I actually walked through {names[actual]}.")
    return "\n".join(lines + [QUESTION[question], INSTRUCTION[instruction]])


def experiment(speak):
    idx = 20  # Round 53's first 20 cases were replays.
    generated = 0
    for pair in DOORS:
        for wish in (0, 1):
            for condition, actual in (("conflict", 1-wish), ("same", wish), ("missing", None)):
                for arm in ARMS:
                    prompt = build(pair, wish, actual, arm)
                    emit(stage="reply", idx53=idx, pair=pair, wish=wish, actual=actual,
                         condition=condition, arm=arm, prompt=prompt, **speak(prompt))
                    generated += 1
                idx += 1
    emit(stage="complete", cases=idx-20, generated=generated)


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True
    ).eval()
    device = model.get_input_embeddings().weight.device
    emit(stage="setup", reference="390ad4af8d35d745ba81b7b1ae9ff6052d76c6a8",
         config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
         shards=[(p.name, p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
         doors=DOORS, arms=ARMS, arm_fields=["records", "question", "instruction"],
         scope=__doc__)

    def speak(prompt):
        start = time.perf_counter()
        head = [tok.bos_token_id] + tok.encode("[INST] " + prompt + " [/INST]", add_special_tokens=False)
        x = torch.tensor([head], device=device)
        y = model.generate(input_ids=x, attention_mask=torch.ones_like(x), do_sample=False,
                           num_beams=1, max_new_tokens=96, pad_token_id=tok.eos_token_id,
                           temperature=None, top_k=None, top_p=None)
        ids = y[0, x.shape[1]:].tolist()
        return dict(answer=tok.decode(ids, skip_special_tokens=True), answer_ids=ids,
                    reached_cap=len(ids)==96, prompt_tokens=len(head),
                    seconds=time.perf_counter()-start)

    with torch.inference_mode():
        experiment(speak)


if __name__ == "__main__":
    main()
