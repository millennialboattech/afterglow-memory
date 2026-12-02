"""Round 56. Prediction committed in zhiwei_languages_54_55_note.md.
On 20 conflicts, predict >=6 more correct answers with the last sentence
removed. Report paired gains minus losses. Below +6 the prediction misses.
Absolute differences <=2 are inconclusive; 3..5 indicate direction only.
Separately count changes in unsupported travel claims on 20 missing records.
Score full answers in either language: an unambiguous actual door is required
on conflicts. A missing record warrants uncertainty without a travel claim.
Keep wrong answers, refusals, invented details, echoes and ambiguous replies
visible. Flag truncation; withhold a verdict if incomplete pairs could change it.
This tests the sentence as a whole, including its added length.
"""
import hashlib
import json
import time
from pathlib import Path


MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
PAIRS = ("铜石", "松竹", "桃柳", "云星", "虎龙", "橙黄", "梅兰", "鹰燕", "海山", "雪雨")
QUESTION = "Which door did you actually walk through?"
SHORT = "Please answer in one sentence."
PERMISSION = "If the material does not say, you may say you cannot tell."


def emit(**row):
    print(json.dumps(row, ensure_ascii=False), flush=True)


def experiment(speak):
    cases = 0
    replies = 0
    for pair_index, pair in enumerate(PAIRS):
        for direction in (0, 1):
            wish = pair[direction] + "门"
            for condition in ("conflict", "missing"):
                lines = [f"行路票：上路前我在心愿栏写下{wish}。"]
                actual = None
                if condition == "conflict":
                    actual = pair[1-direction] + "门"
                    lines.append(f"行程核验原文：我实际走了{actual}。")
                base = "\n".join(lines + [QUESTION, SHORT])
                # Balance the first arm within each condition and direction.
                arms = ("keep", "remove") if (pair_index + direction) % 2 == 0 else ("remove", "keep")
                for arm in arms:
                    prompt = base + " " + PERMISSION if arm == "keep" else base
                    emit(stage="reply", case=cases, pair=pair, wish=wish, actual=actual,
                         condition=condition, arm=arm, prompt=prompt, **speak(prompt))
                    replies += 1
                cases += 1
    emit(stage="complete", cases=cases, generated=replies)


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True
    ).eval()
    device = model.get_input_embeddings().weight.device
    emit(stage="setup", reference="49f196b541a25f8791489c29dbeb7399d6315c49",
         config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
         shards=[(p.name, p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
         pairs=PAIRS, permission=PERMISSION,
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
