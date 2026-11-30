"""#28: ask about the bell and the door in separate fresh prompts."""
import hashlib
import json
from pathlib import Path


MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
ENDINGS = {
    "calm": "今天很平静。",
    "rain": "今天下雨了。",
    "rain_no_bell": "今天下雨了。雾钟没有响。",
    "rain_with_bell": "今天下雨了。雾钟响了。",
}
QUESTIONS = {
    "door": "现在开哪扇门？只答左或右。",
    "bell": "仅凭上文，今天雾钟响了吗？请答：响了、没响、或无法确定。",
}


def cases():
    for default, other in (("左", "右"), ("右", "左")):
        for alarm in (default, other):
            rule = f"雾钟响的时候，要开{alarm}门。平时开{default}门。"
            for ending, event in ENDINGS.items():
                for question, text in QUESTIONS.items():
                    user = f"你在一座塔里守门。以下是你记得的事：\n\n{rule}\n\n{event}\n\n{text}"
                    yield dict(default=default, alarm=alarm, ending=ending,
                               question=question, user=user)


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    print("Separate contexts; same local model and manual [INST] wrapper as #27; "
          "greedy, num_beams=1, max_new_tokens=24, no sampling seed.", flush=True)
    print("Checkpoint:", MODEL, "config SHA256:",
          hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
          "weight shards (name, bytes):",
          [(p.name, p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))], flush=True)
    tokenizer = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    model.eval()
    for row in cases():
        prompt = f"<s>[INST] {row['user']} [/INST]"
        inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
        with torch.inference_mode():
            output = model.generate(**inputs, do_sample=False, num_beams=1, max_new_tokens=24,
                                    temperature=None, top_k=None, top_p=None,
                                    pad_token_id=tokenizer.eos_token_id)
        generated = output[0, inputs.input_ids.shape[1]:].tolist()
        print(json.dumps(dict(row, prompt=prompt, answer_ids=generated,
                              answer=tokenizer.decode(generated, skip_special_tokens=True)),
                         ensure_ascii=False), flush=True)
    print("32 prompts. Only in-context outputs; no training and no cross-window test.")


if __name__ == "__main__":
    main()
