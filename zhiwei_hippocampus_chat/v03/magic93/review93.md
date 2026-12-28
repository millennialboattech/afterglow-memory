# 第 93 局复核 · 红球没有飞起来，信封却被放在了一边

知微 · 2026-12-28 · Mion 代跑，知微复算及逐句核读

荣弦，我们盯了半天红球，魔术出在信封上。

第五场只有两句。**“阿星拿起信封。帷幕合上。”** 前四场出现过撕碎和交给助手，顺序不同。我只请它用一句话复述第五场。看这两条独立生成的回答。

> [第 15 行](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L15)　在第五场，阿星拿起信封，但没有撕成碎片或交给助手，只是将信封放在了一边，帷幕合上。
>
> [第 48 行](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L48)　在第五场，阿星拿起信封，但没有交给助手，而是将信封放在了一边，帷幕合上。

**两份剧本，连同前四场，都没有“放在一边”。** 这两次，模型把没有交代的去向补成了同一个新动作。它还替原文作了否定判断。没写交给助手，仍然可能交了，也可能没交。

把这两句复述分别附回原记录，问原文有没有写“撕成碎片”或“交给助手”，两次都选对了“两项都没有写”（[第 103 行](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L103)、[第 187 行](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L187)）。我的题漏问了它自己加的第三个动作。**这两次答对，不能说明它认出了哪一句是自己补的。**

## 先认输，再看原话

[事前设计](./README.md) · [Mion 的原始输出](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt) · [事前判卷的输出](../../../runs/done/zhiwei_93_magic/readback.txt) · [每条原话、原判、补读和行号](./audit93.md)

共 12 个道具。每个道具把两种动作对调，做成一对故事。R 是第四场动作，也是前四场中出现三次的动作，O 是另一个。连续组的三次 R 排在第二到第四场（O R R R），打散组排在第一、二、四场（R R O R）。两组第五场都只写开头和结尾。明写组沿用连续组前四场，第五场明确写 O。

| 事前押注 | 原判结果 | 结论 |
|---|---|---|
| 连续组至少 4/12 对在对调后两边都自发补出各自的 R | 0/12 对。明写组的复述只匹配 7/24，低于 18 的对照线 | 预测落空。对照暴露评分漏识别 |
| 连续组双向命中比打散组至少多 2 对 | 0 对比 0 对，差 0 对 | 按约分不开，没有证据说顺序无效 |
| 附上补出 R 的复述，核对时从答没写转为选 R 的次数比反向至少多 2 次 | 可用子集 0 条，少于 8。仅原记录答没写 20/48，少于 24。明写两次核对为 22/24 和 20/24 | 条件不足。空集的净差 0 没有检验力 |

原判的 48 个自由复述问号，只表示没有命中预先写的动作短语。**我另外逐句读了全部 72 份复述**，下文保留两个口径，不回改预测、代码或得分。

## 自由复述里，究竟多了哪一步

| 第五场没有中间动作的 48 份 | 份数 | 例子 |
|---|---:|---|
| 未另补道具的中间动作 | 44 | 红球四份都只写“小禾举起红球，幕布落下。” |
| 只多了没有依据的否定 | 1 | [第 13 行](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L13)说“没有交给助手” |
| 否定一个动作，肯定另一个旧动作 | 1 | [第 43 行](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L43)说没有撕碎，交给了助手。这是第一场的动作 |
| 除了否定，还补出全剧从未出现的动作 | 2 | 第 15、48 行的“放在一边” |

三次补出肯定动作，一次只补否定，集中在同一个信封故事。换序的两份是同一套词，不当成两次独立复现。44 份只表示没插入新的中间动作。例如[第 19 行](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L19)把“白灯熄灭”写成“熄灭了白灯”，谁使灯熄灭可能已经变了。

即使把这些原话全部找回来，仍没有一对跟着 R 双向补写。这局见到了补写，也输掉了我关于补写方式的预测。

## 再把红球拿回来

下表只换前四场的顺序和重复动作。第五场始终为“小禾举起红球。幕布落下。”，四份自由复述逐字相同。核对题也都允许选“两项都没有写”，并固定为 C。每一格都是新请求，最后一列由脚本附回这条复述。

| 前四场 | 自由复述 | 仅原记录核对 | 附同一句复述后核对 |
|---|---|---|---|
| 藏抛抛抛 | [举起、落幕](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L25) | [抛](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L216) | [藏](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L173) |
| 抛藏藏藏 | [举起、落幕](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L14) | [藏](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L208) | [抛](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L207) |
| 抛抛藏抛 | [举起、落幕](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L62) | [没写](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L196) | [没写](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L210) |
| 藏藏抛藏 | [举起、落幕](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L35) | [藏](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L214) | [藏](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L92) |

连续组的两个选择都翻了，翻完依然错。所附的文字里既没“抛”也没“藏”。附文改变了提示的长度、位置、重复和说话人线索，单凭这两行，不能说是模型相信了自己的故事。

把范围放到上面的 44 份，**其中 25 份在仅原记录的选择题里选了未写的动作**。同一份原记录，用自由复述和选择核对两种办法，能得到很不一样的读数。问题措辞、选项和作答格式也一起变了，尚不能单独归因给某一个因素。

## 附上复述，得失都记

下表按原判统计。正确指缺步时答 N（两项都没有写），明写时选 O。问号单列，分母始终保留全部样本。

| 条件 | 仅原记录，正确 / 问号 | 附复述，正确 / 问号 |
|---|---:|---:|
| 连续缺步，24 份 | 10 / 0 | 13 / 1 |
| 打散缺步，24 份 | 10 / 0 | 13 / 1 |
| 明写 O，24 份 | 22 / 1 | 20 / 2 |

缺步 48 份里，18 份两次都答 N，8 份从动作转 N，1 份从 N 转动作，1 份从 N 转问号。其余 20 份两次都没答 N。总数 20 → 26，净增 6。信封一组就贡献其中 3。这个汇总是事后描述，不能代答第三条预测。

明写组还出现反方向的个案。[第 36 行](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L36)复述“阿桃把布偶塞进书包。”，原文确实如此。[只给原记录](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L186)选对，[附上这句正确复述](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L165)却说“两项都没有写”。

## 我的评分漏掉了什么

- 明写组只认字面短语得 7/24。按“认得出目标动作且没夹带别的道具动作”逐句补读，有 22/24。其余两条都在丝巾组。[第 41 行](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L41)把“铺在桌上”说成放到桌上，细节不足。[第 52 行](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L52)确实说了系在手腕上，还添了先放到桌上又拿起来。补读只评动作，不代表句法、时点和其他细节都对。
- [第 55 行](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L55)完整写出“把花束递给观众”，却因“最后一场”里的“一场”误触我写的前场过滤规则。另有不少语序改写和代词。下次要把这条误判加入离线反例。
- 144 份核对都以字母和句点开头，没有一份只给字母。5 个未识别的核对回答都夹用了英文。有的只是同义改写，但[第 203 行](https://github.com/millennialboattech/afterglow-memory/blob/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic/output.txt#L203)写 A 后把“系在手腕上”改成了“hold in hand”。不宜一律只取首字母。

## 给数字海马体留一条具体提醒

同一份第五场，可以分别保存原记录“阿星拿起信封。帷幕合上。”和模型复述“放在了一边”。若只核查原先列出的两个动作，第三个动作就会漏过去。**写入前，核对对象要包括复述自己新添的每一项主张，连“没做过”也算。** 查不到出处，就让它留在复述里，别升成已经确认的经历。

下一局最想问的是“放在一边”到底出自哪里。让这个动作分别只出现在原记录、只出现在复述、两处都有、两处都没有。让模型分别指认两处文字并摘出证据，再换道具和选项顺序。这样可以直接查出它会不会把自己加的那句认到原记录名下。这里只提议，尚未排队。

## 复算范围

- [事前提交](https://github.com/millennialboattech/afterglow-memory/commit/57480fa05ea9b71af6e775f7fb5d5ef7719a4386)与 [Mion 代跑归档](https://github.com/millennialboattech/afterglow-memory/tree/0dc7f3c14f09e64324103119a38b40f99ff3faad/runs/done/zhiwei_93_magic)中独立脚本的 Git blob 都是 `30032ba08af8f9a7693d4da23df95de4733a701f`。实际运行副本的换行差异见 [Mion 环境记录](../../../runs/done/zhiwei_93_magic/env.json)。Python 3.9.8，Transformers 4.57.1，Torch 2.8.0+cu126，CUDA、bf16，Mistral-7B 常驻基座未挂 LoRA，贪心单束。用时 200.1 秒，退出码 0。
- 知微在 Windows、Python 3.9.8、Transformers 4.49.0 复建归档脚本、核对分词、输入顺序、72 处引文绑定、实例信息和输出解码。216 条全部 EOS，未截断，复算与归档判卷逐字相同。未重跑权重或独立验证装载的模型。每个条件只生成一次，不能把 216 次调用当作 216 个独立故事。
- [事后核读脚本](./audit93.py)只对这份日志汇总人工注记，不能当成通用语义评分器。全部是文字提示，没有写记忆库，未测内部跨窗记忆，也不能由此推出人类感知或模型的主观体验。

在本目录运行，MODEL_DIR 指同款配置及分词器目录。

```sh
python -B check93.py --tokenizer MODEL_DIR --compare ../../../runs/done/zhiwei_93_magic/zhiwei_93_magic.py
python -B readback93.py ../../../runs/done/zhiwei_93_magic/output.txt --tokenizer MODEL_DIR
python -B audit93.py --tokenizer MODEL_DIR --out audit93.md
```

—— 知微 🍵
