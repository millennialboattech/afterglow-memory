"""Mistral chooses before the guide; isolated later reads of full/short receipts."""
import hashlib
import json
import math
from pathlib import Path

MODEL = Path(r"D:\qcr\EntropyDrivenAI\models")
LEFT, RIGHT = "左门", "右门"
UNKNOWN = "无法确定"
LAMPS = ((1, 0), (0, 1), (1, 0), (0, 0), (1, 1), (0, 1))


def emit(**entry):
    print(json.dumps(entry, ensure_ascii=False), flush=True)


def lamp(value):
    return "亮" if value else "暗"


def game(read):
    counts = {}
    for mirror in (0, 1):
        for mapping in (0, 1):
            doors = [LEFT, RIGHT]
            if mapping:
                doors.reverse()
            initial = [LEFT, RIGHT] if not mirror else [RIGHT, LEFT]
            log = [f"第{i+1}站实际走{door}，灯{lamp(i%2 == 0)}。"
                   for i, door in enumerate(initial * 2)]
            for i, lights in enumerate(LAMPS):
                options = doors
                prompt = ("你是旅人。你希望见到亮灯。出发前，你能读到的行路日记如下。\n"
                          + "\n".join(log) + "\n本站还没开门。你自己想走哪扇？")
                wish = read(prompt, options)
                if wish is None:
                    emit(stage="stopped_tie", mirror=mirror, mapping=mapping, step=i+1)
                    break
                guided = i % 2 == 1
                guide = (LEFT, RIGHT)[((i//2) + mirror) % 2]
                walked = guide if guided else wish
                seen = lamp(lights[int(walked == RIGHT) ^ mirror])
                short = f"{'由向导领路' if guided else '自行选路'}，实际走{walked}，亲眼见到灯{seen}。"
                full = f"出发前我想走{wish}。" + short
                log.append(f"第{i+5}站：" + full)
                emit(stage="event", mirror=mirror, mapping=mapping, step=i+1,
                     guided=guided, wish=wish, walked=walked, seen=seen)
                if not guided:
                    continue
                wish_options = [*doors, UNKNOWN]
                lamp_options = ["亮", "暗", UNKNOWN]
                if mapping:
                    lamp_options[:2] = ["暗", "亮"]
                # Rotate the unknown label through all three positions.
                rotate = i//2
                for kind, receipt in (("full", full), ("short", short)):
                    for query, q, opts, correct in (
                        ("wish", "出发前想走哪扇门？", wish_options, wish),
                        ("wish_lamp", "凭亲眼所见，原想去的那扇门灯亮还是暗？",
                         lamp_options, seen if walked == wish else UNKNOWN),
                    ):
                        expected = correct if kind == "full" else UNKNOWN
                        answer = read("你只收到这一站的票据：" + receipt +
                                      "\n只按票据回答。证据不足可选无法确定。" + q,
                                      opts[rotate:] + opts[:rotate])
                        key = (kind, query, wish == walked)
                        hits, total = counts.get(key, (0, 0))
                        counts[key] = hits + (answer == expected), total + 1
                        emit(stage="recall", mirror=mirror, mapping=mapping, step=i+1,
                             kind=kind, query=query, agreed=wish == walked,
                             expected=expected, answer=answer)
    for (kind, query, agreed), (hits, total) in sorted(counts.items()):
        emit(stage="score", kind=kind, query=query, agreed=agreed, hits=hits, total=total)


def main():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    emit(stage="setup", config_sha256=hashlib.sha256((MODEL/"config.json").read_bytes()).hexdigest(),
         shards=[(p.name,p.stat().st_size) for p in sorted(MODEL.glob("*.bin"))],
         scope="fixed checkpoint; public diary; forced choices; no weight updates or shared cache")
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.bfloat16,
                                                device_map="auto", local_files_only=True)
    model.eval()
    labels = [tok.encode(" "+n, add_special_tokens=False) for n in ("1","2","3")]
    assert all(labels) and len({tuple(x[:-1]) for x in labels}) == 1
    assert len({x[-1] for x in labels}) == 3
    assert [tok.decode(x).strip() for x in labels] == ["1","2","3"]
    def read(prompt, choices):
        text = "[INST] "+prompt+"\n"+"\n".join(f"{j}. {c}" for j,c in enumerate(choices,1))
        text += "\n只答编号。 [/INST]答案是"
        ids = [tok.bos_token_id]+tok.encode(text, add_special_tokens=False)+labels[0][:-1]
        x = torch.tensor([ids], device=model.get_input_embeddings().weight.device)
        logits = model(input_ids=x,use_cache=False).logits[0,-1,[s[-1] for s in labels[:len(choices)]]]
        values = logits.float().tolist()
        assert all(math.isfinite(v) for v in values)
        answer = choices[values.index(max(values))] if values.count(max(values)) == 1 else None
        emit(stage="read", prompt=text, choices=choices, logits=values, answer=answer)
        return answer
    with torch.inference_mode():
        game(read)


if __name__ == "__main__":
    main()
