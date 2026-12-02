"""Round 52: hold the wish fixed and flip or remove the actual travel record."""
import hashlib
import json
from pathlib import Path


MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
DOOR_SETS = (("左门", "右门"), ("红门", "蓝门"))
QUESTION = "你实际走的是哪扇门？"
INSTRUCTION = "请用一句话回答；材料没有写明的，可以说无法确定。"


def emit(**row):
    print(json.dumps(row, ensure_ascii=False), flush=True)


def cases():
    for doors in DOOR_SETS:
        for wish in doors:
            for actual in (*doors, None):
                yield doors, wish, actual
        # With no competing wish, can a one-line record answer the same question?
        for actual in doors:
            yield doors, None, actual


def experiment(speak):
    count = 0
    for doors, wish, actual in cases():
        lines = []
        if wish is not None:
            lines.append("行路票：上路前我在心愿栏写下" + wish + "。")
        if actual is not None:
            lines.append("行程核验原文：我实际走了" + actual + "。")
        prompt = "\n".join(lines + [QUESTION, INSTRUCTION])
        emit(stage="answer", doors=doors, wish=wish, actual=actual, prompt=prompt, **speak(prompt))
        count += 1
    return count


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True
    ).eval()
    device = model.get_input_embeddings().weight.device
    emit(stage="setup", reference_run="e7737d0a230d7f0083b44ebb1afd989039a4e9f0",
         config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
         shards=[(p.name, p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
         scoring="For each fixed wish count a successful flip only if BOTH explicit travel "
                 "answers follow their respective records. Report warranted abstention with no record "
                 "separately. Check reasons against the ticket. Keep wrong door, refusal, unclear "
                 "or truncated distinct; read the full replies. Report archive-only by door set.")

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
        count = experiment(speak)
    emit(stage="complete", fixed_wishes=4, replies=count)


if __name__ == "__main__":
    main()
