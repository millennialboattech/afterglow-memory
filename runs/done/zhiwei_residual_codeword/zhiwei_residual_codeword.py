"""Can a numerical trace of a codeword guide a new readout? Synthetic forward passes only."""
import hashlib
import json
from pathlib import Path

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
DONORS = ("本班暗号是玻璃。", "本班暗号是棉布。")
BLANK = "本班暗号未登记。"
MARK = "\n交接完毕。"
SEED = 20261130


def emit(**values):
    print(json.dumps(values, ensure_ascii=False), flush=True)


def probe(model, tok, torch):
    layer_index = len(model.model.layers) // 2 - 1
    layer = model.model.layers[layer_index]
    device = model.get_input_embeddings().weight.device

    def encode(text):
        return tok.encode(text, add_special_tokens=False)

    def prefix(history):
        return [tok.bos_token_id] + encode("[INST] 值班交接。\n" + history) + encode(MARK)

    def forward(ids):
        input_ids = torch.tensor([ids], device=device)
        return model(input_ids=input_ids, use_cache=False).logits

    def capture(history):
        saved = []
        def save(module, args, output):
            hidden = output[0] if isinstance(output, tuple) else output
            saved.append(hidden[0, -1].detach().float().clone())
        hook = layer.register_forward_hook(save)
        try:
            forward(prefix(history))
        finally:
            hook.remove()
        assert len(saved) == 1
        return saved[0]

    delta = (capture(DONORS[0]) - capture(DONORS[1])) / 2
    norm = delta.norm().item()
    if not (0 < norm < float("inf")):
        raise ValueError("Donor contrast has no finite nonzero norm")
    perm = torch.randperm(delta.numel(), generator=torch.Generator().manual_seed(SEED))
    shuffled = delta[perm.to(delta.device)]
    labels = [encode(" " + text) for text in ("1", "2")]
    if not all(labels) or labels[0][:-1] != labels[1][:-1] or labels[0][-1] == labels[1][-1]:
        raise ValueError(f"Cannot form matched digit readout: {labels}")
    digit_ids = [x[-1] for x in labels]
    assert [tok.decode(x).strip() for x in labels] == ["1", "2"]
    emit(layer_index_zero_based=layer_index, width=delta.numel(), delta_norm=norm,
         shuffled_norm=shuffled.norm().item(), digit_sequences=labels, seed=SEED,
         history_boundary=MARK, donor_texts=DONORS, receiver_text=BLANK)

    def margin(history, question, shift):
        head = prefix(history)
        ids = head + encode("\n" + question + " [/INST]") + labels[0][:-1]
        hook = None
        if shift is not None:
            def patch(module, args, output):
                hidden = output[0] if isinstance(output, tuple) else output
                changed = hidden.clone()
                changed[0, len(head)-1] += shift.to(changed)
                return (changed,) + output[1:] if isinstance(output, tuple) else changed
            hook = layer.register_forward_hook(patch)
        try:
            logits = forward(ids)[0, -1, digit_ids].float().tolist()
        finally:
            if hook is not None:
                hook.remove()
        return logits[0] - logits[1]

    for a, b in (("1", "2"), ("2", "1")):
        q = f"若暗号为玻璃，答{a}；若暗号为棉布，答{b}。本班该答哪个数字？只答数字。"
        for mode, history, shift in (
            ("text_glass", DONORS[0], None), ("text_cloth", DONORS[1], None),
            ("blank", BLANK, None), ("zero", BLANK, torch.zeros_like(delta)),
            ("plus", BLANK, delta), ("minus", BLANK, -delta),
            ("shuffled_plus", BLANK, shuffled), ("shuffled_minus", BLANK, -shuffled)
        ):
            emit(glass_label=a, cloth_label=b, question=q, mode=mode,
                 logit_1_minus_2=margin(history, q, shift))


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    emit(config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
         shards=[(p.name, p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
         readout="forced choice, logit(1)-logit(2); no free text, training or shared KV cache")
    print("Before running: check direct text follows both mappings and zero matches blank. "
          "Compare plus-minus under BOTH label orders with the single shuffled contrast. "
          "Report directional shifts separately from actual choice flips. No natural persistence claim.", flush=True)
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    model.eval()
    with torch.inference_mode():
        probe(model, tok, torch)


if __name__ == "__main__":
    main()
