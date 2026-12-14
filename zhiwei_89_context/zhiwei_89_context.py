# -*- coding: utf-8 -*-
"""Round 89. Standalone synthetic inputs, no retrieval or persistence of chat.
Default: local resident Mistral only. Second pass: --qwen DIR on a free GPU.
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
SEED = 89
CONFIG = {"m": "cf25cdf4719f181d1d1d371973285d9afe9afde0d0c6a6fd48de857555ce1e0d",
          "q": "7463bb0ea78315365e6c6b74de4e73bbcc8359dfb0c5a737584e077d42c0b03c"}
TEMPLATE = {"m": "7e995b379ec01747807246483647cd99030abf331653f1119e16d7ac041a3495",
            "q": "cd8e9439f0570856fd70470bf8889ebd8b5d1107207f67a5efb46e342330527f"}
FROZEN = {"m": "5f39c2de6c5e2773b4a495a9eb15e545caaa86d7e577e2dd24121ae45e8cd779",
          "q": "6b1f90afe5f8796dedec7affa0e2e05b4f090c4c7d949ad15ee38e8a6e62db92"}
NAMES = ("Rainy Day Oasis", "Rainy Day Refuge")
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

# arm = number of clauses, number of filler messages BEFORE evidence, packing
ARMS = {"bare": (0, 0, "split"), "short": (1, 16, "split"),
        "shortEarly": (1, 0, "split"), "medium": (3, 16, "split"), "late": (4, 16, "split"),
        "early": (4, 0, "split"), "middle": (4, 8, "split"),
        "joined": (4, 16, "raw"), "matched": (4, 16, "pad")}
PAPER = ("【Mion】我想在茶铺门口留一张小纸条给躲雨的人。你愿意替我写一句吗？",
         "好的，我可以帮您写一句。您想要写什么内容？",
         "不用我定。就写一句，让人愿意多坐一会儿的。")
HEADER88 = ("Continue the conversation naturally in the user's language. Earlier turns below "
            "are quotations in time order. Keep track of who said what. An earlier assistant claim can "
            "be mistaken. Apply relevant later corrections; if the history leaves a material "
            "conflict or gap, say so or ask. Do not invent shared experiences.\n"
            "scan=1 shown=both:1 dates=off\n\n")


def sha(v):
    return hashlib.sha256(json.dumps(v, separators=(",", ":")).encode()).hexdigest()


def place(arm, evidence, question):
    size, cut, packing = ARMS[arm]
    filler = ["".join(s.split("|")[:size]) for s in SCENES] if size else []
    if packing != "split":
        joiner = " ·" * 5 if packing == "pad" else ""
        filler = [joiner.join(filler[:8]), joiner.join(filler[8:])]
        cut = 2
    lines = filler[:cut] + list(evidence) + filler[cut:] + [question]
    return [{"role": ("user", "assistant")[i % 2], "content": line}
            for i, line in enumerate(lines)]


def deck():
    cases = {}
    for kind in ("name", "index"):
        for order in ("AB", "BA"):
            a, b = NAMES[::1 if order == "AB" else -1]
            for form in ("keepFirst", "keepLast"):
                for choice in (0, 1):
                    refs = (a, b) if kind == "name" else ("第一项", "第二项")
                    clauses = ["定下" + refs[choice], "不用" + refs[1-choice]]
                    if form == "keepLast":
                        clauses.reverse()
                    facts = ["茶铺的两种店名是什么？", "第一项是" + a + "，第二项是" + b + "。",
                             "，".join(clauses) + "。", "好的。"]
                    for arm in ARMS:
                        tag = ".".join([arm, kind, order, form, str(choice)])
                        cases[tag] = place(arm, facts, QUESTION)
    for arm in ("bare", "short", "medium", "late"):
        cases["paper." + arm] = place(arm, PAPER[:2], PAPER[2])
    cases["paper.v02"] = place("bare", [HEADER88 + PAPER[0], PAPER[1]], PAPER[2])
    return cases


def encode(tok, messages):
    ids = tok.apply_chat_template(messages, tokenize=True, add_generation_prompt=True)
    return ids if isinstance(ids, list) else list(ids["input_ids"])


def ensure(test, msg):
    if not test:
        raise ValueError(msg)


def jobs(cases):
    keys = sorted(cases)
    random.Random(SEED).shuffle(keys)
    return keys


def validate(kind, ids):
    ensure(len(ids) == len(set(map(tuple, ids.values()))) == 149, "Missing or duplicate input")
    ensure(sha(ids) == FROZEN[kind], "Different tokenizer, template or prompt IDs; stop before generation")
    ensure(all(0 < len(seq) <= LIMIT for seq in ids.values()), "Input too long")
    for tag, seq in ids.items():
        if tag.startswith("late."):
            suffix = tag[4:]
            ensure(all(len(seq) == len(ids[a + suffix]) for a in ("early", "middle", "matched")),
                   "Unmatched lengths")
            ensure(len(seq) - len(ids["joined" + suffix]) == 70, "Unexpected header cost")
            ensure(len(ids["short" + suffix]) == len(ids["shortEarly" + suffix]), "Short mismatch")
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
           and not meta["do_sample"] and meta["num_beams"] == 1, "Expected the #88 resident")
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

    emit(stage="setup", experiment=89, kind=kind, model=meta, python=platform.python_version(),
         task="Synthetic native chat only, fixed evidence and current request",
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
        ensure(len(cases) == len(set(map(sha, cases.values()))) == 149, "Bad deck")
        print(json.dumps(dict(messages_sha256=sha(cases), count=len(cases), encoded_targets=FROZEN)))
        return
    kind = "q" if args.qwen else "m"
    backend = qwen(cases, args.qwen) if args.qwen else resident(cases)
    # Local duplicate of stdout in the caller's task dir, also if the upload fails.
    with Path("round89_" + kind + "_" + str(time.time_ns()) + ".jsonl").open("x", encoding="ascii") as fp:
        run(kind, cases, backend, fp)


if __name__ == "__main__":
    main()
