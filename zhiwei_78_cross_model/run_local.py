"""Run the 96 neutral questions on an already available local chat model."""
import argparse
import hashlib
import json
import platform
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_dir", type=Path)
    parser.add_argument("--model-id", required=True, help="Recorded checkpoint ID and revision")
    args = parser.parse_args()
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    def emit(stage, **data):
        print(json.dumps(dict(stage=stage, **data), ensure_ascii=True), flush=True)

    deck = Path(__file__).with_name("questions.jsonl").read_bytes()
    cases = [json.loads(line) for line in deck.splitlines()]
    if len(cases) != 96 or len({c["case_id"] for c in cases}) != 96:
        raise ValueError("Expected 96 distinct case IDs")
    tokenizer = AutoTokenizer.from_pretrained(args.model_dir, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        args.model_dir, torch_dtype="auto", device_map="auto", local_files_only=True
    ).eval()
    eos = model.generation_config.eos_token_id
    if eos is None:
        eos = tokenizer.eos_token_id
    if eos is None:
        raise ValueError("No EOS configured")
    eos_ids = [eos] if isinstance(eos, int) else list(eos)
    emit("setup", model_id=args.model_id, model_type=model.config.model_type,
         config_sha256=hashlib.sha256((args.model_dir / "config.json").read_bytes()).hexdigest(),
         deck_sha256=hashlib.sha256(deck).hexdigest(),
         chat_template_sha256=hashlib.sha256(tokenizer.get_chat_template().encode()).hexdigest(),
         transformers=transformers.__version__, torch=torch.__version__, python=platform.python_version(),
         gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
         dtype=str(model.dtype), eos=eos_ids, limit=40)
    device = model.get_input_embeddings().weight.device
    with torch.inference_mode():
        for case in cases:
            token_ids = tokenizer.apply_chat_template(
                case["messages"], tokenize=True, add_generation_prompt=True, return_tensors=None
            )
            if isinstance(token_ids, dict) or hasattr(token_ids, "keys"):
                token_ids = token_ids["input_ids"]
            inputs = torch.tensor([token_ids], device=device)
            cache = None
            generated = []
            for _ in range(40):
                out = model(input_ids=inputs, past_key_values=cache, use_cache=True)
                token = int(out.logits[0, -1].float().argmax().item())
                generated.append(token)
                if token in eos_ids:
                    break
                cache = out.past_key_values
                inputs = torch.tensor([[token]], device=device)
            emit("row", case_id=case["case_id"], prompt_ids=token_ids, generated_ids=generated,
                 decoded=tokenizer.decode(generated, skip_special_tokens=True, clean_up_tokenization_spaces=False),
                 stop="eos" if generated[-1] in eos_ids else "cap")
    emit("complete", count=len(cases))


if __name__ == "__main__":
    main()
