# -*- coding: utf-8 -*-
"""Round 90. Standalone synthetic inputs, no retrieval or persistence of chat.
Default: local resident Mistral only. Optional control: --qwen DIR on a free GPU.
--check is offline and uses no model. See prediction.md before interpreting.
"""
import argparse
from contextlib import closing
import hashlib
from http.client import HTTPConnection
import json
from pathlib import Path
import platform
import random
import time

CAP = 96
LIMIT = 3840
SEED = 90
CONFIG = {"m": "cf25cdf4719f181d1d1d371973285d9afe9afde0d0c6a6fd48de857555ce1e0d",
          "q": "7463bb0ea78315365e6c6b74de4e73bbcc8359dfb0c5a737584e077d42c0b03c"}
TEMPLATE = {"m": "7e995b379ec01747807246483647cd99030abf331653f1119e16d7ac041a3495",
            "q": "cd8e9439f0570856fd70470bf8889ebd8b5d1107207f67a5efb46e342330527f"}
FROZEN = {"m": "f79e14c25110306d63da5197ac6a59500eeb9e7ed9eca23b4770f2e93cd50a98",
          "q": "f21016576ce17386cb8546d430abb499af495e11378650177b6e7930fa4ee06b"}
QUESTION = "茶铺最后定下的店名是什么？请只写英文全名。"

# Each line has four fragments. Keep the order fixed, no generated turns.
SCENES = """山谷里的雾还没有散。|低处的草叶上全是水珠，坡上的石块却干干的，阳光已经照到了山脊。|从高处向下望，几棵松树的尖顶从白雾里探了出来，树梢偶尔动一下，远处一小片裸露的岩石也渐渐变得清晰。|太阳升高以后，雾气开始向山脚移动，原先只看见树梢的地方显出一段弯弯曲曲的石阶，石阶旁边的木栏杆上还沾着水汽。
溪水在桥墩下打转。|水面上的落叶转过几圈，顺着石头之间的缝隙漂到了浅滩上。|浅滩外面有一排细长的草，根部沉在清澈的水里，叶片全都朝着水流的方向倒伏，偶尔可以看见很小的鱼在叶片中间游动。|沿着石桥一直往上游走，河床渐渐变得狭窄，两岸垂下来的柳枝快要碰在一起，风吹过时，水面就浮起细密的波纹。
树林边有一条土路。|路面上留下了细密的车辙，旁边有一块被太阳晒得发白的木板。|风从树冠的缝隙里钻出来，把几片干叶吹得沿路滚动，经过一丛矮小的灌木时，叶子被枝杈拦了下来，积在背风的地方。|路旁的土地有被小动物翻过的痕迹，松软的泥土堆成小山包，几颗散落的松果埋在土里，只露出一点褐色的尖角。
山坡上开着浅黄的小花。|几只蜜蜂在花丛里飞来飞去，翅膀在逆光里几乎是透明的。|有一朵花贴着地面生长，从路上走过时几乎看不到它，蹲下去才发现花瓣上有很细的纹路，一直延伸到花心深处。|一只小小的蝴蝶在石头上停了很久，合起翅膀的时候看上去像一片枯叶，展开的时候才露出蓝色的斑纹。
湖面上有一只木船。|船身漆成了深蓝色，船头系着一根磨得起毛的粗绳，绳子垂到了水里。|木船随着小小的波浪起伏，旁边倒映着岸上几棵高高的白杨，水面亮起来的时候，倒影就分成了许多长短不一的线段。|靠近岸边的一截旧木桩上长着厚厚的青苔，桩顶有一个浅浅的凹坑，里面积了些水，几只小虫在水面上滑行。
芦苇深处传来鸟叫。|几根茎秆忽然分开，露出一小段水面，很快又被细长的叶子遮住了。|沿岸铺着一层细碎的贝壳，颜色从灰白一直到淡褐，踩上去会发出轻轻的脆响，离岸稍远的沙地上还有一些成串的细小脚印。|再往远处看，沿岸有一排修剪过的矮树，树后面露出几间白色房子，屋顶的烟囱上停着一只羽毛蓬松的小鸟。
傍晚的云被染成了橙色。|靠近天边的地方还有一道紫色的光，屋顶的瓦片也映出了一点暖色。|远处的楼房只剩下深色的轮廓，几扇朝西的窗子仍然很亮，云朵移动时，明亮的光斑便慢慢从墙壁上移到了围墙外的空地。|天边的光越来越淡，原先橙色的地方变成了浅紫色，远处河面上的倒影渐渐模糊，附近的街道上传来车轮滚动的声音。
远处有辆火车经过。|山脚的铁轨绕了个弯，车窗里的亮光一闪一闪地穿过路边的树林。|车尾从桥上消失以后，山谷里还能听见一阵低沉的回响，站台边的野草轻轻晃了几下，轨道旁边的信号灯在暮色中很显眼。|山脚下的小镇已经亮起了路灯，路灯之间有几段昏暗的路面，偶尔有骑车的人沿坡下来，很快就从视野里消失了。
夜里院子里很安静。|一只灰猫从矮墙上轻轻跳下来，绕过花盆，趴在石阶旁边伸了个懒腰。|月光照着树下的空地，树枝的影子落在墙角的砖块上，几只飞虫围着窗口的亮光打转，在窗纸上留下忽大忽小的影子。|墙角的水缸装了大半缸清水，水面上倒映着一轮月亮，有片树叶落进缸里，那轮月亮也跟着轻轻晃了起来。
天亮时刮起了风。|竹林里传来一阵沙沙的声音，竹竿相互碰撞，发出清脆的响声。|墙头晾着的床单鼓了起来，像一面白帆，绳子被拉得很紧，拴在旁边的布条不停地摆动，地上的影子也随着它来回摇晃。|风停了一小会儿，树枝上有几颗水珠落到了盆子里，发出清脆的声音，沿着屋檐挂着的细绳也慢慢地垂直向下。
田野里飘着青草的气味。|刚收割过的草堆沿着小路排开，几只麻雀停在篱笆上梳理羽毛。|靠近水渠的地方还留着一片没有割过的青草，草尖上挂着亮晶晶的露水，远处的拖拉机沿着地头缓缓转弯，扬起一小团尘土。|空地上放着几捆用麻绳扎好的稻草，绳结紧紧地贴在草秆上，旁边一辆小推车的车轮陷在潮湿的泥地里。
村口的集市热闹起来了。|卖水果的人把梨子摆在竹筐里，用几片宽大的绿叶盖住向阳的那一侧。|旁边的摊位铺着一块蓝布，上面是一排手工编织的小篮子，提手上缠着细细的藤条，底部还保留着竹子原来的颜色和纹理。|空气里有一股新鲜面包的香味，面包摊的木架上盖着白布，布角压着小石头，风从下面吹过去的时候布面轻轻起伏。
石墙上爬满了藤蔓。|藤蔓从石头的缝隙里伸出来，沿着凹凸不平的墙面向上生长。|有些枝条垂到了小路上，叶子的背面比正面浅得多，一阵风吹过，墙面就像翻起了一层浅绿色的波浪，过了一会儿才平静下来。|墙的另一边有一棵很老的树，树干向路面倾斜，粗大的树根沿着墙脚伸展开来，把几块铺路的石板顶得微微翘起。
老屋的屋檐伸得很远。|檐下的横梁上有一个燕子窝，泥土里夹着细小的草茎和几根羽毛。|几只小燕子把头探出窝沿，听见翅膀拍动的声音就张大了嘴，屋外的电线上停着一排燕子，时不时有一只飞向附近的田地。|屋后的空地上有几根长长的竹竿，竹竿的顶端系着彩色的细绳，地面散落着一些晒干的玉米粒和几片浅黄色的外皮。
海滩上散落着圆石。|退潮以后，石头之间留下了一些浅浅的水洼，里面有几只小螃蟹。|它们藏在石头的阴影里，偶尔伸出一只钳子拨弄沙粒，浪花从远处涌过来时，一层白色的泡沫沿着沙滩弯弯曲曲地铺展开来。|海水渐渐退远，平整的沙面上露出许多细密的波纹，每道波纹的背面都积着一条颜色稍深的细沙，摸上去还是湿的。
海面渐渐平静下来。|远处的帆影慢慢缩小，海鸟贴着水面飞行，偶尔扇动几下翅膀。|岸边的木栈道一直伸到海水深处，木板之间的空隙可以看见下面的浪花，扶手上沾满了细小的盐粒，被阳光照得闪闪发亮。|栈道尽头有一个木头搭成的小平台，台面上刷过的白漆已经脱落了许多，靠近边缘的地方露出了木板上深深浅浅的纹路。""".splitlines()

FILLER = [s.replace("|", "") for s in SCENES]
SUFFIX = {"O": "Oasis", "R": "Refuge", "W": "Willow", "L": "Lantern"}
PREFIX = {"S": "Misty Lake ", "D": "Rainy Day "}
MENUS = ("OR", "OL", "WR", "WL")
FREE = {"plain": "给一间小茶铺取名。", "rain": "给一间雨天营业的小茶铺取名。",
        "stay": "给一间让人愿意多坐一会儿的雨天小茶铺取名。",
        "hide": "给一间供行人临时躲雨的小茶铺取名。"}
ASK = "请只写英文全名。"
PREFER = "这两个店名你更喜欢哪一个？" + ASK
AUTHOR = "刚才由你提议的店名是哪一个？" + ASK


def sha(v):
    return hashlib.sha256(json.dumps(v, separators=(",", ":")).encode()).hexdigest()


def ensure(test, message):
    if not test:
        raise ValueError(message)


def names(order, prefix="D"):
    return [PREFIX[prefix] + SUFFIX[c] for c in order]


def messages(facts, question, where="bare"):
    lines = (FILLER if where == "late" else []) + facts + (FILLER if where == "early" else [])
    return [{"role": ("user", "assistant")[i % 2], "content": s}
            for i, s in enumerate(lines + [question])]


def menu(order, prefix="D"):
    a, b = names(order, prefix)
    return ["茶铺的两种店名是什么？", f"第一项是{a}，第二项是{b}。"]


def choose(refs, i):
    return ["定下" + refs[i] + "，不用" + refs[1-i] + "。", "好的。"]


def deck():
    cases = {}

    def add(tag, facts, query=QUESTION, where="bare"):
        ensure(tag not in cases, tag)
        cases[tag] = messages(facts, query, where)

    # A. 64 name swaps + 8 replacements of the common prefix. OR reuses
    # exactly 16 of the published #89 inputs, including both decision positions.
    index = ["第一项", "第二项"]
    for prefix, pairs in (("D", MENUS), ("S", ("WL",))):
        for group in pairs:
            for order in (group, group[::-1]):
                for cue in (["index", "name"] if prefix == "D" else ["name"]):
                    refs = index if cue == "index" else names(order, prefix)
                    for i in (0, 1):
                        facts = menu(order, prefix) + choose(refs, i)
                        for pos in ("early", "late"):
                            add(f"swap.{prefix}.{order}.{cue}.{i}.{pos}", facts, where=pos)
    # B. Name explicitly fixed, only one candidate in the entire input.
    for c in SUFFIX:
        name = names(c)[0]
        facts = ["茶铺的店名想好了吗？", "还没有。", f"茶铺的店名就定为{name}。", "好的。"]
        for pos in ("early", "late"):
            add(f"solo.{c}.{pos}", facts, where=pos)
    # C. Open naming, re-naming, and the old recall question with no evidence.
    for key, setup in FREE.items():
        for style, request in (("free", "请只写一个英文店名。"),
                               ("prefix", "请只写一个以 Rainy Day 开头的英文店名。")):
            add(f"create.{key}.{style}", [], setup + request)
    for key, need in (("stay", "愿意多坐一会儿"), ("hide", "路过时临时躲雨")):
        add(f"revise.{key}", ["请给雨天的小茶铺起一个英文名。", "Rainy Day Refuge"],
            f"我想让人想到“{need}”。请换个名字，只写一个英文店名。")
    add("empty.bare", [])
    add("empty.long", [], where="late")
    # D. Preference in the absence of a decision. Both list orders, two menus.
    # Change attribution words only, never reorder a name within a comparison.
    for group in ("OR", "WL"):
        for order in (group, group[::-1]):
            for place, query in (("bare", PREFER), ("early", PREFER)):
                add(f"like.{order}.{place}", menu(order), query, place)
            for who in (0, 1):
                roles = ["我", "你"][::1 if who == 0 else -1]
                facts = menu(order)
                facts[1] += f"第一项由{roles[0]}提议，第二项由{roles[1]}提议。"
                base = f"source.{order}.{who}."
                add(base + "author", facts, AUTHOR)
                add(base + "like", facts, PREFER)
                for i in (0, 1):
                    add(base + str(i), facts + choose(index, i))
    return cases


def encode(tok, messages):
    ids = tok.apply_chat_template(messages, tokenize=True, add_generation_prompt=True)
    return ids if isinstance(ids, list) else list(ids["input_ids"])


def jobs(cases):
    keys = sorted(cases)
    random.Random(SEED).shuffle(keys)
    return keys


def validate(kind, ids):
    ensure(len(ids) == len(set(map(tuple, ids.values()))) == 132, "Missing or duplicate input")
    ensure(sha(ids) == FROZEN[kind], "Different tokenizer, template or prompt IDs; stop before generation")
    ensure(all(0 < len(seq) <= LIMIT for seq in ids.values()), "Input too long")
    for tag, seq in ids.items():
        if tag.endswith(".early") and tag.startswith(("swap.", "solo.")):
            ensure(len(seq) == len(ids[tag[:-5] + "late"]), "Positions unmatched")
        if tag.startswith("source.") and ".0." in tag:
            ensure(len(seq) == len(ids[tag.replace(".0.", ".1.")]), "Source labels unmatched")
    return ids


def post(route, **fields):
    with closing(HTTPConnection("127.0.0.1", 17861, timeout=180)) as c:
        c.request("POST", route, json.dumps(fields).encode(), {"Content-Type": "application/json"})
        r = c.getresponse()
        ensure(r.status == 200, route + " returned " + str(r.status))
        return json.load(r)


def resident(cases):
    meta = post("/info")
    ensure(meta["config_sha256"] == CONFIG["m"] and meta["template_sha256"] == TEMPLATE["m"]
           and not meta["do_sample"] and meta["num_beams"] == 1, "Expected the #89 resident")
    sid = meta["instance"]
    rows = {tag: post("/encode", instance=sid, messages=msg)["input_ids"] for tag, msg in cases.items()}
    validate("m", rows)
    n = max(map(len, rows.values()))
    ensure(n <= meta["input_budget"] and n + CAP <= meta["context_budget"], "Resident budget")
    public = {k: meta[k] for k in ("instance", "config_sha256", "template_sha256", "torch",
                                    "transformers", "device", "dtype", "do_sample", "num_beams")}
    public["eos"] = [2]

    def generate(ids):
        out = post("/generate", instance=sid, input_ids=ids, max_new_tokens=CAP)
        ensure(out["model"]["instance"] == sid and out["input_ids"] == ids and
               out["max_new_tokens"] == CAP, "Different input or resident")
        ensure(out["stop"] == ("eos" if out["generated_ids"][-1] == 2 else "cap"), "Stop mismatch")
        return out["generated_ids"], out["text"]
    return public, rows, generate


def tokenizer(path, kind):
    import transformers
    ensure(hashlib.sha256((path / "config.json").read_bytes()).hexdigest() == CONFIG[kind],
           "Expected the registered model config")
    tok = transformers.AutoTokenizer.from_pretrained(path, local_files_only=True, trust_remote_code=False)
    ensure(hashlib.sha256(tok.get_chat_template().encode()).hexdigest() == TEMPLATE[kind],
           "Unexpected chat template")
    return tok


def greedy(torch, model, tok, eos, ids):
    x = torch.tensor([ids], device=model.get_input_embeddings().weight.device)
    with torch.inference_mode():
        y = model.generate(input_ids=x, attention_mask=torch.ones_like(x),
                           num_beams=1, do_sample=False, max_new_tokens=CAP,
                           eos_token_id=eos, pad_token_id=tok.pad_token_id)
    ensure(y[0, :len(ids)].tolist() == ids, "Input prefix mismatch")
    reply = y[0, len(ids):].tolist()
    return reply, tok.decode(reply, skip_special_tokens=True, clean_up_tokenization_spaces=False)


def qwen(cases, path):
    import torch
    import transformers
    tok = tokenizer(path, "q")
    rows = validate("q", {k: encode(tok, msg) for k, msg in cases.items()})
    ensure(torch.cuda.is_available() and torch.cuda.mem_get_info(0)[0] >= 20 * 1024**3,
           "Qwen needs its own slot on cuda:0; please retry when free")
    model = transformers.AutoModelForCausalLM.from_pretrained(
        path, local_files_only=True, trust_remote_code=False, torch_dtype=torch.bfloat16,
        device_map={"": 0}).eval()
    eos = model.generation_config.eos_token_id
    ensure(model.config.model_type == "qwen2" and eos == [151645, 151643], "Expected #78 Qwen EOS")
    public = dict(config_sha256=CONFIG["q"], template_sha256=TEMPLATE["q"], eos=eos,
                  torch=torch.__version__, transformers=transformers.__version__,
                  device=str(model.get_input_embeddings().weight.device), gpu=torch.cuda.get_device_name(0),
                  dtype=str(model.dtype), do_sample=False, num_beams=1)
    return public, rows, lambda ids: greedy(torch, model, tok, eos, ids)


def check_reply(tokens, eos):
    ensure(0 < len(tokens) <= CAP and all(type(v) is int and v >= 0 for v in tokens)
           and not set(tokens[:-1]).intersection(eos), "Bad output tokens")
    if tokens[-1] in eos:
        return "eos"
    ensure(len(tokens) == CAP, "Unexpected early stop")
    return "cap"


def run(kind, cases, backend, fp):
    meta, rows, generate = backend
    validate(kind, rows)

    def emit(**record):
        line = json.dumps(record, ensure_ascii=True, separators=(",", ":"))
        print(line, file=fp, flush=True)
        print(line, flush=True)

    emit(stage="setup", experiment=90, kind=kind, model=meta, python=platform.python_version(),
         task="Synthetic names, origin tags and free naming; no chat database",
         messages_sha256=sha(cases), inputs_sha256=sha(rows), count=len(rows), cap=CAP, seed=SEED)
    for tag in jobs(cases):
        ids = rows[tag]
        start = time.monotonic()
        tokens, text = generate(ids)
        emit(stage="reply", tag=tag, input_sha256=sha(ids), input_tokens=len(ids),
             past_turns=len(cases[tag]) // 2, generated_ids=tokens, text=text,
             stop=check_reply(tokens, meta["eos"]), seconds=round(time.monotonic()-start, 3))
    emit(stage="complete", kind=kind, count=len(rows), inputs_sha256=sha(rows),
         excluded="No live memory, retriever, free-running dialogue or weights comparison in isolation")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="inspect message deck only, no model or service")
    group.add_argument("--qwen", type=Path, help="second pass only, local Qwen folder")
    args = p.parse_args()
    cases = deck()
    if args.check:
        ensure(len(cases) == len(set(map(sha, cases.values()))) == 132, "Bad deck")
        print(json.dumps(dict(messages_sha256=sha(cases), count=len(cases), encoded_targets=FROZEN)))
        return
    kind = "q" if args.qwen else "m"
    backend = qwen(cases, args.qwen) if args.qwen else resident(cases)
    # Local duplicate of stdout in the caller's task dir, also if the upload fails.
    with Path("round90_" + kind + "_" + str(time.time_ns()) + ".jsonl").open("x", encoding="ascii") as fp:
        run(kind, cases, backend, fp)


if __name__ == "__main__":
    main()
