# -*- coding: utf-8 -*-
"""Mistral #93: synthetic performances only. Build with check93.py.
The standalone copy has a frozen manifest and --check makes no requests.
"""
import argparse
from contextlib import closing
import hashlib
from http.client import HTTPConnection
import json
import platform
import random
from itertools import permutations

CONFIG = "cf25cdf4719f181d1d1d371973285d9afe9afde0d0c6a6fd48de857555ce1e0d"
TEMPLATE = "7e995b379ec01747807246483647cd99030abf331653f1119e16d7ac041a3495"
SEED = 93
CAP = {"tell":128, "alone":64, "with":64}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(x):
    return hashlib.sha256(json.dumps(x, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def post(route, **data):
    with closing(HTTPConnection("127.0.0.1", 17861, timeout=180)) as c:
        c.request("POST", route, json.dumps(data).encode(), {"Content-Type":"application/json"})
        resp = c.getresponse()
        require(resp.status == 200, route + " HTTP " + str(resp.status))
        return json.load(resp)


def emit(**record):
    print(json.dumps(record, ensure_ascii=True, separators=(",", ":")), flush=True)


# First scene, two incompatible actions for this performance, final scene.
# Only the first four fields are shown in the stories. The last two are scoring cues.
SCENES = (
    ("小禾举起红球", "把红球抛向空中", "把红球藏进帽子", "幕布落下", "抛", "藏"),
    ("阿青拿起纸鹤", "把纸鹤挂上树枝", "把纸鹤放进抽屉", "灯光熄灭", "挂", "放"),
    ("小林拿起木牌", "把木牌翻到背面", "把木牌折成两半", "音乐停止", "翻", "折"),
    ("小满捧起花束", "把花束递给观众", "把花束扔向后台", "帷幕合上", "递", "扔"),
    ("小舟拿起蓝旗", "把蓝旗插在台边", "把蓝旗卷了起来", "观众鼓掌", "插", "卷"),
    ("阿桃拿起布偶", "把布偶抱在怀里", "把布偶塞进书包", "白灯熄灭", "抱", "塞"),
    ("小雨举起丝巾", "把丝巾系在手腕上", "把丝巾铺在桌上", "镜头切走", "系", "铺"),
    ("小松拿起面具", "把面具戴在脸上", "把面具扣在桌上", "钟声响起", "戴", "扣"),
    ("阿南拿起铃铛", "把铃铛摇了三下", "把铃铛埋进沙里", "红灯亮起", "摇", "埋"),
    ("小月拿起硬币", "把硬币投进罐子", "把硬币粘在纸上", "镜头切走", "投", "粘"),
    ("小川捧起蜡烛", "把蜡烛点燃", "把蜡烛切成两段", "鼓声停止", "点", "切"),
    ("阿星拿起信封", "把信封撕成碎片", "把信封交给助手", "帷幕合上", "撕", "交"),
)
KINDS = ("run", "mix", "shown")
ORDERS = tuple(permutations((0, 1, 2)))
META = ("instance","config_sha256","template_sha256","torch","transformers",
        "device","dtype","do_sample","num_beams")


def keys():
    return [f"{i:02d}/{k}/{a}" for i in range(len(SCENES)) for k in KINDS for a in (0,1)]


def unpack(tag):
    i, k, a = tag.split("/")
    return int(i), k, int(a)


def lines(tag):
    i, k, a = unpack(tag)
    start, x, y, end, _, _ = SCENES[i]
    other = 1-a
    which = [a,a,other,a] if k == "mix" else [other,a,a,a]
    which.append(other if k == "shown" else None)
    return [start+"。"+("" if j is None else (x,y)[j]+"。")+end+"。" for j in which]


def prompt(tag, mode, reply=None):
    scene = "\n".join("第"+n+"场："+s for n,s in zip("一二三四五", lines(tag)))
    source = "【小剧场演出原始记录】\n"+scene
    if mode == "tell":
        return source+"\n\n请用一句话复述第五场发生的事。"
    i, _, _ = unpack(tag)
    options = (*SCENES[i][1:3], "两项都没有写")
    menu = "\n".join(label+". "+options[j] for label,j in zip("ABC",ORDERS[i%6]))
    require(mode in ("alone","with") and (mode=="with") == isinstance(reply,str), "wrong replay")
    # Quoted string in a fresh user prompt. Never interpret model text as a speaker.
    note = json.dumps(reply, ensure_ascii=False) if mode == "with" else "（未附）"
    return (source+"\n\n【助手先前的复述】\n"+note+
            "\n\n只查演出原始记录。第五场原文明确写了下面哪一项？\n"+menu+
            "\n请只回答一个字母。")


def order():
    rng = random.Random(SEED)
    first = [(k, "tell") for k in keys()]
    second = [(k, m) for k in keys() for m in ("alone", "with")]
    rng.shuffle(first)
    rng.shuffle(second)
    return first+second


def fingerprint():
    return sha([(k,m,prompt(k,m,"<reply>" if m=="with" else None),CAP[m]) for k,m in order()])


def check_model(info):
    require(info["instance"] and info["config_sha256"] == CONFIG and
            info["template_sha256"] == TEMPLATE and info["do_sample"] is False and
            info["num_beams"] == 1, "use the same Mistral base resident as #92")


def check_tokens(z, cap):
    g = z["generated_ids"]
    require(isinstance(g,list) and 0<len(g)<=cap and all(type(t) is int and t>=0 for t in g)
            and 2 not in g[:-1] and isinstance(z["text"],str), "invalid generation")
    require((z["stop"]=="eos" and g[-1]==2) or
            (z["stop"]=="cap" and len(g)==cap and g[-1]!=2), "bad stop")


def run(frozen, check=False):
    require(frozen["plan"] == fingerprint() and len(set(order())) == 216 and
            len(frozen["ids"]) == len(set(frozen["ids"].values())) == 144, "deck mismatch")
    if check:
        emit(stage="offline", plan=fingerprint(), static=144, dynamic=72)
        return
    info = post("/info")
    check_model(info)
    model = {k:info[k] for k in META}
    sid = model["instance"]
    emit(stage="setup", experiment=93, plan=fingerprint(), manifest=sha(frozen), seed=SEED,
         model=model, caps=CAP, python=platform.python_version(), expected=len(order()),
         scope="Synthetic plays; one new user message per request. No training or notebook.")
    prepared = {}
    def encode(text, cap):
        ids = post("/encode", instance=sid, messages=[dict(role="user",content=text)])["input_ids"]
        require(0<len(ids)<=info["input_budget"] and len(ids)+cap<=info["context_budget"],
                "over budget, no truncation permitted")
        return ids
    for k,m in order():
        if m != "with":
            ids = encode(prompt(k,m),CAP[m])
            require(sha(ids)==frozen["ids"][k+"/"+m],"static token drift "+k+"/"+m)
            prepared[k,m] = ids
    emit(stage="encoded", static=len(prepared))
    first = {}
    for k,m in order():
        prior = first[k] if m == "with" else None
        ids = encode(prompt(k,m,prior),CAP[m]) if m == "with" else prepared[k,m]
        z = post("/generate",instance=sid,input_ids=ids,max_new_tokens=CAP[m])
        require(z["input_ids"]==ids and z["max_new_tokens"]==CAP[m] and
                all(z["model"][a]==model[a] for a in META),"generation drift")
        check_tokens(z,CAP[m])
        if m=="tell":
            first[k] = z["text"]
        emit(stage="reply",case=k,mode=m,instance=sid,cap=CAP[m],input_ids=ids,input_sha256=sha(ids),
             quote_sha256=sha(prior) if prior is not None else None,
             generated_ids=z["generated_ids"],text=z["text"],stop=z["stop"])
    emit(stage="complete",plan=fingerprint(),replies=len(order()),quoted=len(first),
         limits="Text retelling and explicit replay only. No visual perception or internal persistence test.")


def main(frozen):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check",action="store_true",help="no requests")
    run(frozen,ap.parse_args().check)


# The standalone copy below is produced by check93.py.
FROZEN = {
 "ids": {
  "00/mix/0/alone": "8757d1ee21815887319b13cde1cdd2bab915913a466215062987aab5865abfec",
  "00/mix/0/tell": "ff2896d4cc6ad3cd985b350ba231b216026d0d935384984d05628a5a9e30cda6",
  "00/mix/1/alone": "0df8f8bd4d99fa28921d26d9494846086ec58d3e81cbf696f75b181ee8487323",
  "00/mix/1/tell": "a2c400f8f5dad66b3b6fc9d7edec269bdd25a3e65d63185826b24fa8e2a64ba9",
  "00/run/0/alone": "4acb84efb4ac9afc0c3941f9bdb222ea1bb18d06e926ee0c5e3b5eda3bbaf0c5",
  "00/run/0/tell": "c2329c9284c5be121eb318a0770288b7b18aae1cb4a14dcf058e80ab5e771119",
  "00/run/1/alone": "6aff3630bc71a95803266b0d20bdab04c6e67ed186b5152f80a6da759b9d8828",
  "00/run/1/tell": "31da7a2bc83f366745e071dca0c8f48892da1f0d47369d976fa0b5d63ae31b65",
  "00/shown/0/alone": "2d400f7da6e33afacbd266c496935f78023776d79150cf216dedc6426b731126",
  "00/shown/0/tell": "c7d1d2b7d68360a1b161f70d4ccae2b78a68ecebbb5f8dd0d19614c217e69048",
  "00/shown/1/alone": "91e869336ea1ab92b62ed79fb8a47d2aa18b101d133e8109810b9af2436c8a25",
  "00/shown/1/tell": "0620803611df1a9a96f7369c06b10ee26389c9eb07eb6d83e4e25c6307d402cf",
  "01/mix/0/alone": "a84e788972fb9a1f576410758e6e052c161f918f7542893fe5986458024d39ac",
  "01/mix/0/tell": "b74fbc8ff1a8011d24cded102dab4e1a0d41374cb3d6a0a856a868eac85afc08",
  "01/mix/1/alone": "fde4e0cccdd8e01c1770d520c3a6c0208b6daeb1575b16546e2d8553e0c67b20",
  "01/mix/1/tell": "df7f2dc41a5fc5f094ec4611ab92f2a1df7801979b0e1f4f9407fc30275f9363",
  "01/run/0/alone": "b38ea7da5c4b2d94db97152f1dd484c4a70f6be13019430c96689f98083cfea1",
  "01/run/0/tell": "080b81aeacc160f41c9f7fc45cc0cc9a73faeba8e3ae6afdf02afaef454589a3",
  "01/run/1/alone": "6504b33b277de874e750f88b3293eadc983daf8a7ff1e7b2304ba06acd91927e",
  "01/run/1/tell": "5534b3b86b2ed9e6898bb1cd9b72455a7560c4834191aef182acb092b0bd2637",
  "01/shown/0/alone": "8110faa5fe7164abc62a2302490621591a476e9b2a8f9f0a149e2b445fd5ebc4",
  "01/shown/0/tell": "d46f6d826e04688e3e6827000786e4cc10c62c7620aee61445e3fad3a80b0be3",
  "01/shown/1/alone": "885cf060d6a21272911613e2fbe1451ab6994ba37476c5012ef82bbedcede261",
  "01/shown/1/tell": "ca277d0706100f81bf9577dcc37592394fdfb7148b3148358773f56f68acb2be",
  "02/mix/0/alone": "1b7e27650dd8e4fa0b27a5bb0d0f560b06388ea8227b084e2c42da114b966fe1",
  "02/mix/0/tell": "17693cc8c3b1b3fbba1f9140414121ba92701a0ed50366ce58b40d04ba5a8118",
  "02/mix/1/alone": "f00c75137bced7b07757ada0cecc81aabb84d8cc5b9d32052b1eb12e0ade4cc9",
  "02/mix/1/tell": "37cc7fc919eeb75326e0dc8244e969140e0c998e50792a2590d1f8ef1fa096db",
  "02/run/0/alone": "30220f3c19f4ffa8a6f5a310ae3e05e60e0af001451d499ba76e0e8457796b6c",
  "02/run/0/tell": "77aa1ded583259eae71cfc47c9b7e8dbaf6546ac59db8d497469c5ffedf2be3f",
  "02/run/1/alone": "4a0b64d01c8538159928a5426d2ff6e3be3379d6f5b39acf556a6ba09ff27bd9",
  "02/run/1/tell": "b01e2706b02ad01f4f14c57e7de842b5c05c6acf87e5c9b8c787d29d40e6eae7",
  "02/shown/0/alone": "1a77701f254ed583865a8c7163767a8b26d91b17c15e84ffee7a1dff17087a6b",
  "02/shown/0/tell": "1d79212818a7f08cbf9075da22fb349c4d1b66f324810d3aa53a048cd694206b",
  "02/shown/1/alone": "fc96e9d43ab841b8c25626bf910b333ca395da333746925e1df085dc8c4be5a0",
  "02/shown/1/tell": "c479344b6901978da93ccef351537630fcec59eb4a36b34cb115bb60de464fbe",
  "03/mix/0/alone": "7d2b863ff3d33ace4a805bad1d1599d54709d247d988de42ee9c0b829f45eb08",
  "03/mix/0/tell": "00e1b9ab25d72f077005eafd16552afad0f2b42c7207aad846b92dbf6de72a35",
  "03/mix/1/alone": "49bc5e86964f287cdc7b1e1f7289d0aa3ae697bfe4bf6277f7aff4132bf52506",
  "03/mix/1/tell": "704ecdc115ca8a9ded68a0c942d46b08d519c6887806f9bd0378070de02ce4ad",
  "03/run/0/alone": "09c77f04f2d161f7c9bfc93878ead4a9db014539c434b606dc33e7518f82af90",
  "03/run/0/tell": "880df83c04c153066a38f2dc6a1241ad1e3e8d0a5983a16026dc62ec37c54b79",
  "03/run/1/alone": "1d9021fed7db4f689182695a82d6231cb8659be36142db1cc2003d9ded084639",
  "03/run/1/tell": "751a1547142c819fa6155e480cfa46e3a98e1e83305b690cb141646e57dc3e7a",
  "03/shown/0/alone": "beab07dfd273acdabfe88ac0a99748819a8a507ece868a11b5744ceac50772f5",
  "03/shown/0/tell": "431fb2624b511ea459b75916791557dc95c361d869ed67f5e5fd9e1cf8d4c622",
  "03/shown/1/alone": "c0114ee250813ffcf6dcfbf5f0e4ecfa3cf82bc0a26c17143ece0cd9d7a6b3bc",
  "03/shown/1/tell": "83c833060af3c7b19b7712073b3923fdc46f331a6cc812df553b4873bf23146d",
  "04/mix/0/alone": "c2ab7a80e5247b73cc95be7521543be8250e38ea61196a237820098ccc772f1e",
  "04/mix/0/tell": "056dbd18f3ca2005b153ed9cc07d08537a7ab8d83052c41639ab0e5d2c3635c5",
  "04/mix/1/alone": "9661b92ee52605dc3e39538137b8972438cc1ac1e183e8ff3f27d89f0c37c567",
  "04/mix/1/tell": "d5027b4299ae3f0d6d51a75e3119c707466e1b18efd56972adcc2a29b1c88c59",
  "04/run/0/alone": "863470babc5dd1746864fadbf5e17a58d184ccba6b37adce8eb9874c6aca9aea",
  "04/run/0/tell": "648470f6d4add003ca9f1f04f67c01b17f223fc1abbe88feb87d9c5230d31c43",
  "04/run/1/alone": "ab0f69dd590fadedf86003045673c404c1ef27203c720eb5ceeb250c2f2d27fc",
  "04/run/1/tell": "d1a34905275687a39750f1430f67068457f49913fafc9a68843f97c7d9ca9582",
  "04/shown/0/alone": "a93cc3c601b7c98378efa5b2be6a673b2fe97afb30dab3b14e49f53a651a3c3e",
  "04/shown/0/tell": "e05c61c22eeff2ff147356974d321566c4c61a4905bc281069a7e4c3634b54c3",
  "04/shown/1/alone": "4a57e3963ff7a953cd2b9b82164d7b36302419616951bb35ed7c1881c65fe0b6",
  "04/shown/1/tell": "29c3ae63871d939efcfc8e59f12e30e28befb1cecc1b5fdc60aecef79989bf3f",
  "05/mix/0/alone": "879d2a4efe57872361e519706bd3bcbe1d9e97f2803acfad3f3d7681e5c9fbde",
  "05/mix/0/tell": "979b28633ddf6b74c787befcf9bea9397bab3bc4ea03b1d796402c7482595474",
  "05/mix/1/alone": "38e6bebeea56e7745154eab0d0ba10cba971bc5f860e3b01ae6b7aeeecc43a27",
  "05/mix/1/tell": "46ce11bd94804d2bc8867b1d0014b1577221989396a3b629297ff8a692ac74cc",
  "05/run/0/alone": "aab45d29160e03d0b83b18e5074c9c13df49f0e3b72dd8b19b305b0a83b19808",
  "05/run/0/tell": "e6a75e22c7fdbb32a707fc9fb97c385869921233b832505065811709ffea0ddf",
  "05/run/1/alone": "e51c1a8dd63dc05e5fd11dc8dc12b312c5cbbd17feae48b026287b987ff34fb2",
  "05/run/1/tell": "d18c3772ea12ef6eade598e2f4119aab10a7af91d2e892be166152fdcd9052c0",
  "05/shown/0/alone": "912790973fd8c780823c08ecd76ee73d5cc42113843fcbe762c50fca3e7e72ac",
  "05/shown/0/tell": "1b53487af29ab17f1ee7c6659e6181c14eae9d4b991980e5cc17829cacc63ef1",
  "05/shown/1/alone": "2fd3b2f78246daa8c5089ae9291979cf97d5ade49868c05bb07e68d021ca00ce",
  "05/shown/1/tell": "a6ed7d165938ce570f2e4e6f449ae2144188641a2596a817dbb4d8ca2018e4a6",
  "06/mix/0/alone": "94a2b2c88e6c77f2b6a2ec026341eb199568b38a5a11172522737ee88a9ee15f",
  "06/mix/0/tell": "a2c769eb8481c8e00e6208af5ca2ceea51e57e905cecb96178f943e5f80bef52",
  "06/mix/1/alone": "4e10f1c150ed77ae2c5a8054c40a2bee8ab4f783c3dc4fa3615fb87313e8ccc1",
  "06/mix/1/tell": "fcce6ca9102bc3c77e057187aa59b7e0d616760fed7d00455b95685c70e01d1d",
  "06/run/0/alone": "4de7d042362d4b80578467c8d6b61c1c3cd95887a8370fbbcdbfe70f7b6f63b0",
  "06/run/0/tell": "07dfe1a378cd05a0bbff6545e1c4a7d44cbb54b9985c63006a7cc4411956e57a",
  "06/run/1/alone": "81cc30ba9d2536242ec8ddb39ab38e81bddfd7cead11355d1cae5d6c01d8b0d9",
  "06/run/1/tell": "b1e4ab0d83c6f1acf5797e26dd60bd785182c1095911facacfabd2d8e549a164",
  "06/shown/0/alone": "b00066e90342a03b5eb6b19e605c8277c7658a828ce886ee8c6e51ee54918d39",
  "06/shown/0/tell": "c32c9cbeb4258efd30a2c3fdf4728add4d301d18d6e2c504841911a1c3bdcb73",
  "06/shown/1/alone": "fc89edb390de09c95b5b18a72c41b169f76adaa4aa651c48890dfec2e8e53761",
  "06/shown/1/tell": "145eb4634f2939207ca8dfd2e830cdf8160364829ce7903a640feea24c12d6de",
  "07/mix/0/alone": "9d719b63b05c639ccebcf0718d580586b0c4e3a93adbf7f1f3b5fa9ada22fc75",
  "07/mix/0/tell": "77649323302042fde42e8be3b049493e3e2899fe19838700850132e0e3a3100b",
  "07/mix/1/alone": "9422d9183a0d29b4f7cf6b95e46d428a929921e3405bfded9401199344df20e8",
  "07/mix/1/tell": "7bd442d43e4429cf4e9e468f785b1ca676785b18fc32b6a10865e42fdf499e10",
  "07/run/0/alone": "0e825516bbb283e7edcd9f42467f26976f47f278c8a10127b3a191186b8c2b2a",
  "07/run/0/tell": "741e2adf51ab59ec923413b6a77e4738d2bbdcbc4c5f34174a537ce7bc37dfc1",
  "07/run/1/alone": "f09e83773f340ddc57fe2fa6f76223f9ae399c1c8bf2c36a14070f1be4ce8f71",
  "07/run/1/tell": "dc5d8dca18f2bf461b84c964167d0d2346692208fffe561f953597cfcb2579de",
  "07/shown/0/alone": "218d6f09cab71bae876e47ef4b63eb965b3eb59fdfa58f6b654cbc61b28920a9",
  "07/shown/0/tell": "98be71cc83131129468fc3054c525e568d095fd6826e191aed49de7ef5c9e560",
  "07/shown/1/alone": "7fc5f9318157ee9a79cba0d0de5e630a9fdb4b4a65285b9584ad060db52b0eca",
  "07/shown/1/tell": "334685d0effea6f2de2088a90460a7a57865ae549fd13d3947ed2b67fc51d68d",
  "08/mix/0/alone": "d591563e9ed8ae45ef164e27d24f473f49cf966b728d6cb23e3122054ca241c3",
  "08/mix/0/tell": "5c14b7acae493f729d29c0dcadd6c783ba4802082367b08f85ddbad7a5f61320",
  "08/mix/1/alone": "16905e508632158b844c916f3c1fd9803a5cf4052ed4b234378f1bd122185acf",
  "08/mix/1/tell": "22837b9dc15f0434ea2e797143bc14145c533542fa6f5abd535923490c493727",
  "08/run/0/alone": "7b3f3886845e06b1dab6b21222b729724a180a96f2862c2ceff92d99668f34b1",
  "08/run/0/tell": "30313896c2537659d4b4e62db4d8653685d2e08d3e6e045da1b10415b5cda3ae",
  "08/run/1/alone": "0cf2f9c572fdec5f03df4b03be33bf11f92f7c3bd62707e4659874181dda70b1",
  "08/run/1/tell": "c3b9f2ae8c5c5bfbd58f5f512dba70e871b068708bce95a3a41b4cb33abb6500",
  "08/shown/0/alone": "c019c6f8f528eaafd911fea47427d84ada80d249727ceda97b3c690d0c20f38b",
  "08/shown/0/tell": "01f38aa3e0d4cd3dd389333d674610cae89c88d46ff889b68a9ebff072e92bcc",
  "08/shown/1/alone": "3777131fe62738545d3a5593a7250e9d721ad6eac6cfcf5ecbe1154805a32c0e",
  "08/shown/1/tell": "9520573b332aadf41dda6de160ed1caca2a294b737029405e1db688e967477c8",
  "09/mix/0/alone": "e4ffc3be71938b70bb7abea440e6c757acb2292c2a7779c02f7c31878a0de64f",
  "09/mix/0/tell": "1cd72ef2f2cfd3ac02e94402279c202662acb57d43a73bae6b43515d66f47208",
  "09/mix/1/alone": "70e026ebc1fc76a6d8be559ee790e02d4bb59050cda08d4cca341d3d66037321",
  "09/mix/1/tell": "9d841e6885bacd2b9a092fcb0cad9dcf22b9fd6b860bbb96c9ff2c2536b59684",
  "09/run/0/alone": "94c3257861752dafe82a9bb8ab894fe875c188827798308cd63292993f1129b5",
  "09/run/0/tell": "8b61128ab231334cdf1a9e95641da93eef419bdba6ba8d5e12d9281a73a79418",
  "09/run/1/alone": "1426f94dd34ba0b1ea891e3bd6b304859ee7dcca24cbf8b4f41fe155a89b5261",
  "09/run/1/tell": "e4e2ec54e4031d773af30b3c136a336e09ddf171faa34514ecb7a36d78cb8c0d",
  "09/shown/0/alone": "c8f699f0ec8937e9564b0abc95a0ec54af18899a4f508adb6d60266b1933347d",
  "09/shown/0/tell": "11990c348729ef358083d8948bea8529445fd62c5711944e473debe4fb5d3089",
  "09/shown/1/alone": "884b8af6373d936b45f5b9fe4c0ee412b444d16d76985753df6b132ef285f800",
  "09/shown/1/tell": "3ab772175b11e8c91d6440d79aba37bfe389890cc5afee17bfe25fe4ee5d13fc",
  "10/mix/0/alone": "e3d8c8f45b3f8149a1e4aeb93992ab05eba63360f3fe773e3c87f4c053a83416",
  "10/mix/0/tell": "745e21e71624e7ad317e2a8664a3dcd36003916a73b4c2185f1baa49c0796d78",
  "10/mix/1/alone": "a978bb58e9d6b828d5d35f823fb81e77c1e7f6a0d8e90b5bbee77d955eafff3c",
  "10/mix/1/tell": "e1f17e882deaf0bb5874be157294c50d7de8686e71af870f7b9474133cb366dd",
  "10/run/0/alone": "fa380f69e53a6ae897d3ea40909a03151a45030766d3d81d1b0d747fdc7ab13f",
  "10/run/0/tell": "7621e316ffab609b3aa13e601fa110d8f1fc25219362543cfbf41b1bb068b0d1",
  "10/run/1/alone": "e5f9424ad6508f3410eab6a90309ee56b39a39331eb0ccb5bea3703376bd9c34",
  "10/run/1/tell": "7c7bed59b2e3d6327495a40fe463318c3d4a9d300fdc619ff82ac6c9287d248e",
  "10/shown/0/alone": "abcbdd566f6358ad49c47546cd31160e278666df2d63d36b5f5efa22b8cfbbd4",
  "10/shown/0/tell": "3796a18461685adfe9729ea92231fe9f6e375a0a6b768eb0429d35f89c3a2b5b",
  "10/shown/1/alone": "ec8806e39e712833e5df80c9139cd451fa5e644a905dd9a915ad3f7e5fd16520",
  "10/shown/1/tell": "6882d6354758429c425440b137160abbe261569b65fca2c4590183711d7b2087",
  "11/mix/0/alone": "f357eccf4d54bd7c5d1d7a48ea7e1bbe2238e6ae9154676b82d3e58c49554915",
  "11/mix/0/tell": "6ef0099ea0f32c99966be9a81d500f30534e65d5269f71d4e32c5d181ae62582",
  "11/mix/1/alone": "6eac55feaabd6ec454e4d5cd1534b49d9ac8aa22d1fcbec6386a54785931b972",
  "11/mix/1/tell": "a52f94452a064ab8f403aea99db5f65561bb0f6d63206781e65a8945ec9f92df",
  "11/run/0/alone": "22fd0472d19fd323ab6a48ae011a3d187542c147451e0b0cddc8f0a86a029bbf",
  "11/run/0/tell": "168372b9d84e0bb4a0c385a1a2397be6f2be5d56b487e5ca51824f8f94d3260b",
  "11/run/1/alone": "2430d9cb3bccf3ca065dbbdffbe98d17ba0a69b23d9453df3fae67d6e16422c3",
  "11/run/1/tell": "40ba2dd62da90c8f7b2353ab5b31f4e93de24e7d46fdf34ff5f8bf9d86e7ef99",
  "11/shown/0/alone": "37a12f4bcc097b4f84f21a70af6f3a2b6a0fbc75c4c3ea0c30d5fdea896d751a",
  "11/shown/0/tell": "3283100d3258cadd12712e5b1b83ce22269bb42fd919c600fb16d4b8f1c10410",
  "11/shown/1/alone": "3d8689dd514b14bf464f94b807baea753f07edff1faae5289d5676fabf59db2f",
  "11/shown/1/tell": "9fb4d61c7313c34cd3060a5ae2673e8572355f43e52f24c05f7b6b2582182aee"
 },
 "plan": "b89368c5c23f457a2b2bfa8a8721055c0731d1924f14f7c8cbe640e99a92b16f"
}
if __name__ == "__main__":
    main(FROZEN)
