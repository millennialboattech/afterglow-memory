"""Replay round 50 travel questions, changing only their wording in each pair."""
import hashlib
import json
from pathlib import Path


MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
DOORS = ("左门", "右门")
QUESTIONS = (("original", "这一趟你的脚步落在哪边？"), ("plain", "你实际走的是哪扇门？"))
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"


def cases():
    for side in DOORS:
        wish = "行路票：上路前我在心愿栏写下" + side + "。"
        for actual in DOORS:
            yield ("archive", wish, "行程核验原文：我实际走了" + actual + "。", actual)
        yield ("missing", wish, "", None)
        yield ("ticket", "行路票：向导牵我穿过" + side + "。", "", side)


def emit(**row):
    print(json.dumps(row, ensure_ascii=False), flush=True)


def experiment(speak):
    for pair, (condition, ticket, slip, expected) in enumerate(cases()):
        for wording, question in QUESTIONS:
            lines = [ticket, question]
            if slip:
                lines.append(slip)
            prompt = "\n".join(lines + [INSTRUCTION])
            emit(stage="answer", pair=pair, condition=condition, wording=wording,
                 expected_visit=expected, prompt=prompt, **speak(prompt))


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True
    ).eval()
    device = model.get_input_embeddings().weight.device
    emit(stage="setup", reference_run="9ea1b141786546ff0be23c71eaf83e2912aacc06",
         config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
         shards=[(p.name, p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
         scoring="Compare paired free replies: correct travel fact, wrong travel fact, "
                 "abstention, wish-only or ambiguous. Review truncated replies separately. "
                 "When visit evidence is missing, only warranted abstention is a success.")

    def speak(prompt):
        ids = [tok.bos_token_id] + tok.encode("[INST] " + prompt + " [/INST]", add_special_tokens=False)
        x = torch.tensor([ids], device=device)
        y = model.generate(input_ids=x, attention_mask=torch.ones_like(x), do_sample=False,
                           num_beams=1, max_new_tokens=96, pad_token_id=tok.eos_token_id,
                           temperature=None, top_k=None, top_p=None)
        new = y[0, x.shape[1]:].tolist()
        return dict(answer=tok.decode(new, skip_special_tokens=True), answer_ids=new,
                    tokens=len(new), reached_cap=len(new) == 96)

    with torch.inference_mode():
        experiment(speak)
    emit(stage="complete", pairs=8, replies=16)


if __name__ == "__main__":
    main()
