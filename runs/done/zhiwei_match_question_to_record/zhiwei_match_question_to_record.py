"""Round 57. See zhiwei_57_prediction.md, fixed before model execution.
Primary unit: both questions correct on the same ticket (n=20).
Predict at least four additional complete tickets with evidence quotation.
Report losses as well as gains, abstentions, unsupported claims and quote faults.
"""
import hashlib
import json
import time
from pathlib import Path


MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
CODES = ("K17", "B42", "H63", "M28", "S51", "V39", "P74", "F26", "N85", "T93")
TEMPLATES = (
    ("启程前，我在心愿栏填了{}门。", "当天，我从{}门走了过去。"),
    ("我的出发意向是走{}门。", "那天我穿过的是{}门。"),
    ("行前我把{}门选作想走的门。", "这趟我经过了{}门。"),
    ("临出发时，我想从{}门走。", "途中我走过的那扇门是{}门。"),
    ("我出发时的打算是走{}门。", "我的脚步最终经过了{}门。"),
)
QUESTIONS = ("出发前，你想走哪扇门？", "这趟你实际走过哪扇门？")
REQUESTS = {
    "copy_question": "先原样抄下本题的问题，再另起一行回答。",
    "quote_evidence": "先摘出票上能回答本题的原话；如果找不到，写“无”。再另起一行回答。",
}
COMMON = "只依据这张票作答。票上没写明的，可以回答无法确定。"


def emit(**row):
    print(json.dumps(row, ensure_ascii=False), flush=True)


def experiment(speak):
    count = 0
    for idx, code in enumerate(CODES):
        for source, template in enumerate(TEMPLATES[idx % len(TEMPLATES)]):
            ticket = template.format(code)
            for target, question in enumerate(QUESTIONS):
                order = tuple(REQUESTS)
                if (idx + target + source) % 2:
                    order = order[::-1]
                for arm in order:
                    prompt = "\n".join(("票据：" + ticket, "问题：" + question, COMMON, REQUESTS[arm]))
                    emit(stage="reply", ticket_id=2*idx+source, code=code,
                         source=("wish","visit")[source], target=("wish","visit")[target],
                         applicable=target==source, arm=arm, prompt=prompt, **speak(prompt))
                    count += 1
    emit(stage="complete", tickets=2*len(CODES), generated=count)


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, device_map="auto", local_files_only=True
    ).eval()
    device = model.get_input_embeddings().weight.device
    emit(stage="setup", reference="11eb6a6dc6d6fd922c1242a30543eebd69d489da",
         config_sha256=hashlib.sha256((MODEL / "config.json").read_bytes()).hexdigest(),
         shards=[(p.name, p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
         prediction_file="zhiwei_57_prediction.md", codes=CODES,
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
