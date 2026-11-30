"""Trace the previous residual intervention from the actual write to the digital readout."""
import hashlib
import json
from contextlib import ExitStack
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

    def difference(now, before):
        diff = now.float() - before.float()
        return dict(changed=int(torch.count_nonzero(diff)), size=diff.numel(),
                    l2=diff.norm().item(), max_abs=diff.abs().max().item())

    def trace(history, question, shift):
        head = prefix(history)
        ids = head + encode("\n" + question + " [/INST]") + labels[0][:-1]
        writes, reads = [], []
        def patch(module, args, output):
            hidden = output[0] if isinstance(output, tuple) else output
            before = hidden[0, len(head)-1]
            if shift is None:
                writes.append(difference(before, before))
                return None
            changed = hidden.clone()
            changed[0, len(head)-1] += shift.to(changed)
            writes.append(difference(changed[0, len(head)-1], before))
            return (changed,) + output[1:] if isinstance(output, tuple) else changed

        def read_final(module, args):
            reads.append(args[0][0, -1].detach().clone())

        with ExitStack() as hooks:
            hooks.callback(layer.register_forward_hook(patch).remove)
            hooks.callback(model.get_output_embeddings().register_forward_pre_hook(read_final).remove)
            scores = forward(ids)[0, -1].detach().clone()
        if len(reads) != 1 or len(writes) != 1:
            raise RuntimeError("Expected one write observation and one pre-head observation")
        return writes[0], reads[0], scores

    for a, b in (("1", "2"), ("2", "1")):
        q = f"若暗号为玻璃，答{a}；若暗号为棉布，答{b}。本班该答哪个数字？只答数字。"
        baseline = None
        for mode, history, shift in (
            ("blank", BLANK, None), ("blank_repeat", BLANK, None),
            ("text_glass", DONORS[0], None), ("text_cloth", DONORS[1], None),
            ("zero", BLANK, torch.zeros_like(delta)),
            ("plus", BLANK, delta), ("minus", BLANK, -delta),
            ("shuffled_plus", BLANK, shuffled), ("shuffled_minus", BLANK, -shuffled)
        ):
            write, final, scores = trace(history, q, shift)
            if mode == "blank":
                baseline = final, scores
            one, two = scores[digit_ids].float().tolist()
            emit(glass_label=a, cloth_label=b, question=q, mode=mode, write=write,
                 pre_head_vs_blank=difference(final, baseline[0]),
                 vocab_vs_blank=difference(scores, baseline[1]),
                 pre_head_dtype=str(final.dtype), logits_dtype=str(scores.dtype),
                 digit_1=one, digit_2=two, logit_1_minus_2=one-two)


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    emit(config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
         shards=[(p.name, p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
         readout="forced choice, logit(1)-logit(2); no free text, training or shared KV cache")
    print("Replay at original strength. First compare blank_repeat and zero with blank. "
          "Compare 16 old margins and trace actual write, normalized final readout position, "
          "vocabulary logits, then digit margin. Hidden or vocabulary movement alone does "
          "not demonstrate transfer of codeword identity.", flush=True)
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True)
    model.eval()
    with torch.inference_mode():
        probe(model, tok, torch)


if __name__ == "__main__":
    main()
