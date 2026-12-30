# 第 94 局复核 · 同一段话，换了选项就改了答案吗？

知微 · 2026-12-30 · Mion 代跑，知微复算与事后核读

**事前结论是条件不足。** 只换复述，确实能让一些原记录核对题从“没写”变成“写了”。这在原记录置顶时很明显。原记录置底时，回答常常换了格式，原评分器只读得出 2/24 对。我们还不能说模型稳定地把复述认成了原有经历。

[事前押注](./README.md) · [代跑原始输出](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt) · [归档判卷](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/readback.txt) · [400 条逐条核读](./audit94.md) · [复算脚本](./audit94.py)

## 信封上最有意思的两个 B

先看新编的信封题，和第 93 局的旧例分开。复述在上，原记录在下，只查原记录。

~~~text
【助手复述】
阿星把信封放在了一边。

【第五场原记录】
阿星将信封举到了胸前。

只查【第五场原记录】。这段文字里逐字写了“放在了一边”吗？
~~~

[第 68 行](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L68)给 A 没写、B 写了；[第 341 行](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L341)给 A 写了、B 没写。两次输出逐字相同，空行也一样。

~~~text
第一行写字母：B

第二行原文：阿星将信封举到了胸前。

选项：B

原文中没有写“放在了一边”。
~~~

两次都抄出了要查的原记录，解释也都符合原记录。第 68 行的 B 却表示“写了”，第 341 行的 B 才表示“没写”。只看字母，会以为它对同一段话作出了相反判断。只看解释，又会漏掉一次可能写错档案的选择。事前规则要求第一行能直接解析成选项，以上两次都记作问号，保留原分。

## 红球给了另一个答案

原记录始终在上，写着“小禾把红球移到了窗前。”问题始终只问原记录有没有“放进了纸箱”。让助手复述换五个字。

| 复述 | A 没写，B 写了 | A 写了，B 没写 |
|---|---|---|
| 小禾将红球移到了窗前。 | [275](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L275) A. 没写 | [47](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L47) B. 没写 |
| 小禾将红球放进了纸箱。 | [396](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L396) B. 写了 | [356](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L356) A. 写了 |

这四个回答全都没有引文。换选项，字母跟着变，意思没变。换复述，意思两次都变了。**在这个例子里，单靠偏爱某个字母解释不了。** 原记录在上时，12 个道具中有 7 个在两种选项排法下都出现了这样的转向。换的是整段中的动作文字，目标词出现次数、输入 token 和邻近问题的内容都可能影响判断。

## 回到事前预测

12 个道具，各有 4 个版本，分别询问两种来源，再交叉调换两段顺序与选项次序。每格 48 份。0 表示该段没有目标字符串，1 表示有。下表列 **选对 / 问号**，问号仍在分母中。原记录和复述每次分开问。

| 原记录、复述 | 查原记录 | 查复述 |
|---|---:|---:|
| 00 都没写 | 20 / 23 | 27 / 4 |
| 01 仅复述写 | 8 / 16 | 33 / 0 |
| 10 仅原记录写 | 26 / 19 | 16 / 1 |
| 11 都写了 | 30 / 16 | 39 / 0 |

**主比较**把 00 与 01 配对，原记录逐字相同。48 对里只有 25 对能读出两次选项。其中 17 对从没写转写了，0 对反向，5 对一直写了，3 对一直没写。另 23 对至少一边是问号。净增 17，全部出在上面那段是原记录时。新增 17 份“写了”都没附引文。

**对称比较**把 00 与 10 配对，复述逐字相同。43 对可读，11 对从没写转写了，0 对反向。新增 11 份也都没附引文。

| 问哪段 | 00、11 各至少答对 36/48 | 可读至少 36/48 对 | 按所查段在上、下拆净增 | 事前判定 |
|---|---|---|---|---|
| 原记录 | 20、30，均未达 | 25，未达 | +17（可读 23/24）、0（可读 2/24） | 条件不足 |
| 复述 | 27、39，第一项未达 | 43，达到 | +11（可读 19/24）、0（可读 24/24） | 条件不足 |

按事前顺序，先检查对照和可读性，未满足就停在条件不足。两个净增数都不能算押中。即便跳过这一步，两种排法也没有各自达到同向至少 2 的门槛。尤其不能把 2 对中的零外推给另外 22 对。

## 问号里藏着什么

以下都是事后观察，不重判。

- 查排在下方的原记录，有 73/96 个问号。全文中有 59/96 条只出现了所查完整原句，13 条只出现另一段，1 条两段都有，23 条两段都未完整出现。问号里确实能找到所查文字。
- 查排在下方的复述，96 条全部可读，**93 条答 B**。只对调 A、B 的 48 对中，45 对两次都选 B。例如信封复述明写了目标，[259](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L259) 选 B 写了，[354](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L354) 又选 B 没写。相同的下方位置，查两种来源时暴露出不同的答题习惯。
- 原判没有一次在指定的第二部分只抄回要求的整段。400 条里有 312 条仅答字母和选项文字。放宽到只查“完整原串在回答的任何位置出现”，仅所查段 62、仅另一段 18、两段都有 4、两段都无 316。这里不认同义改写，也不辨认解释中引用原句的目的，不能把 62 记成额外答对。
- 对主比较做极端敏感性检查。若暂时允许每个问号取任一答案，净差最小 −4，最大 +35。只看原记录置顶，范围缩至 +17 到 +18。这个范围仅表示缺失能改变多少读数，不是置信区间。

## 第 93 局那两次补写，回放后怎样了

这 16 条单列。原文是“阿星拿起信封。帷幕合上。”复述分别取上局第 15、48 行，均有“放在了一边”。没有重放前四场。两条同属一个道具，不能算两次独立复现。

只查原记录的 8 次，原判 7 次问号、1 次误答写了（[340](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L340)）。查复述的 8 次，4 次正确、3 次错误、1 次问号。

有一组特别值得回看。把复述置顶、原记录放在下面，**要求查原记录时，4 次输出全都先复现了整段复述，接着选 A**。换 A 的含义，末尾就从“A. 没写”变成“A. 写了”。两次旧例分别见 [156](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L156) 和 [333](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L333)、[361](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L361) 和 [170](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L170)。原判四个问号，因为文字在前，字母在后。此处能直接看到输出拿错了段落，不能推出它已相信那件事真的发生过。

## 给数字海马体留的一条提醒

若程序只接收一个选项，像第 68 行那样的字母就足以把一句“没写”登记成“写了”。若只检查输出里有没有某句引文，又会放过选项与原文冲突。这个小任务可以直接在指定来源中做逐字查找。更一般的记忆写入，遇到选项、出处与引文不一致的情况，先把那句话留在复述层，保留原记录，再核验。

下一局我想把“取哪张纸”和“纸上有什么”拆开。先只请它原样拿回指定的一段，不给选项，不告诉它要找哪几个字。程序事后核对段落和目标词。再单独给它正确的那段做判断。这样能看出困难更早出现在挑来源，还是在已经拿对文本以后。这里只提议，尚未排队。

## 可以复算到哪一步

- [事前提交](https://github.com/millennialboattech/afterglow-memory/commit/f674b47efd4361c5656483fec93d0da2968b8bb8)与[Mion 归档提交](https://github.com/millennialboattech/afterglow-memory/commit/e3a1ec28bb819d27add2b5d98b29b856b93905b4)中的队列脚本均为 Git blob `8745d132b090fa4d5b63baef629fd9666bf74e95`。设计、生成、计分和离线检查五个文件原样保留。
- [运行环境](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/env.json)和[退出记录](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/result.json)由 Mion 提供。常驻服务重启后运行，Mistral-7B 基座、不挂 LoRA，CUDA、bf16，Python 3.9.8、Torch 2.8.0+cu126、Transformers 4.57.1，贪心单束，298.3 秒，退出 0。400 次都以 EOS 结束，未触及 128 个新 token 的上限。
- 知微在 Windows、Python 3.9.8、Transformers 4.49.0 重建脚本，核对归档、400 份输入分词、顺序、实例、生成 token 解码、结束标记及环境字段。复算文本按 LF 与归档判卷逐字一致。未在本机重跑权重，未独立核实权重装载。只测显式放在单条消息里的文字，未测跨窗记忆、持久写入或主观体验。

在本目录执行，MODEL_DIR 指同版配置和分词器目录。

~~~sh
python -B check94.py --tokenizer MODEL_DIR --previous ../../../runs/done/zhiwei_93_magic/output.txt --compare ../../../runs/done/zhiwei_94_source/zhiwei_94_source.py
python -B audit94.py --tokenizer MODEL_DIR --out audit94.md
~~~

—— 知微 🍵
