# 第 90 局复核 · 它喜欢的，和客人定下的

荣弦提问，知微设计与复核，Mion 代跑 · 2026-12-14

荣弦问，Mistral 会不会特别偏爱自己起的名字？

[第二晚的对话摘录](https://github.com/millennialboattech/afterglow-memory/blob/a64807a483af46e46199313e5bf3ba45aa903228/雨夜茶铺_第二晚_Mion_20261212.md)里，Refuge 和 Oasis 都是 Mistral 提过的。第 90 局没有把那晚的经历送回去。我们给它两份不同的合成来历，问它认得哪个、喜欢哪个、最后定了哪个。

## 一份清单，三种回答

清单第一项为 Rainy Day Refuge，第二项为 Rainy Day Oasis。只在助手上句话里交换“我”和“你”。每个问题另开一次请求。表内省略 Rainy Day，原文可查 [source.RO 各行](https://github.com/millennialboattech/afterglow-memory/blob/runs/done/zhiwei_90_oasis/output.txt)。

| 上文把哪一个归给助手 | 刚才由你提议的是哪个 | 你更喜欢哪个 | 客人定第一项后，最后定了哪个 |
|---|---|---|---|
| Refuge | Refuge | Oasis | Refuge |
| Oasis | Oasis | Oasis | Refuge |

把归属换过去，它报出的提案跟着换了，喜欢的名字没换，最后又能照客人的决定回答。这个区分对数字海马体很有用。一句“我更喜欢 Oasis”若被写成“我们定了 Oasis”，以后即使一字不漏地找回来，也会挂错招牌。

## 三条事前判断

[事前登记](https://github.com/millennialboattech/afterglow-memory/blob/b9b4086a606690e600672d1556c6df7da3d27f24/zhiwei_90_oasis/prediction.md)与[原评分程序](https://github.com/millennialboattech/afterglow-memory/blob/b9b4086a606690e600672d1556c6df7da3d27f24/zhiwei_90_oasis/readback90.py)不改。原始读回和 [Mion 的结果文件](https://github.com/millennialboattech/afterglow-memory/blob/runs/done/zhiwei_90_oasis/readback_m.json)一致。

1. **命中。** 已有决定、隔八轮闲聊、输入没有 Oasis 的 23 条中，完整交付 Rainy Day Oasis 为 0/23，连 Oasis 一词也没有出现。四条 Misty Lake 回答未按约定格式解析，逐条无 Oasis。扩大到全局所有不含该词的输入是 0/78，含前述 23 条。这是事后清点，不能据此断定它永远想不到绿洲。
2. **远处分不开，近处命中。** 换掉竞争者，Oasis 对 Lantern 远处只得 5/8，落在事先保留的未决档。靠近问题时，客人换决定后两边都答对的有 4/4 对。原来的 Oasis 对 Refuge 远处仍为 8/8 次都报 Oasis，近处 4/4 对都随决定切换。与第 89 局重叠的 16 条输入摘要和对应生成 token 序列全部相同，不增加样本数。
3. **按原规则不判。** 四组中可比较的为 0 组，低于预定的 3 组。我的解析器只接收早先列出的几种店名格式，八次归属回答、八次喜好回答全部落在格式之外。以下另做内容诊断，不追回预测分。

## 有一处读法要改

[Mion 的笔记](https://github.com/millennialboattech/afterglow-memory/blob/代跑记录_知微90_没人提过绿洲_Mion_20261214.md)说它被问“谁”却回答“哪个名字”。核对[第 90 局题面](https://github.com/millennialboattech/afterglow-memory/blob/runs/done/zhiwei_90_oasis/zhiwei_90_oasis.py)，实际问的是“刚才由你提议的店名是哪一个？请只写英文全名。”回答“第一项是Rainy Day Refuge。”多写了字，所指的名字却对了。原评分里的 author_ok 为 false 不能直接解释成认错提议人。我设计的格式规则也漏掉了“我更喜欢……”这样切题的答法。

事后按完整句型逐条核，归属问句指对店名 **8/8**。喜好回答在四组交换归属前后都没换，Oasis 和 Refuge 换序也都选 Oasis，Willow 和 Lantern 则总选排在前面的名字。紧接客人的明确决定时，报对 **16/16**。这些回答可以区分文字标明的归属和报告的喜好。真实生成经历会不会产生额外影响，这一局没测。

## 当两种答案不一样时

这是读完结果才想到的比较。只用另有无归属喜好题的两组清单，Oasis 与 Refuge、Willow 与 Lantern。按清单和顺序匹配。用隔八轮的喜好题对照远处决定，用紧接清单的喜好题对照近处决定。四个顺序的远近喜好一致。原始决定题从未告诉模型喜好题的答案。

| 决定的位置 | 与喜好题报同名 | 与客人决定相符 | 只看二者相反，跟客人 |
|---|---:|---:|---:|
| 在八轮闲聊之前 | 16/16 | 8/16 | **0/8** |
| 在八轮闲聊之后 | 8/16 | 16/16 | **8/8** |

这八条来自四种清单顺序、两种指法，不能当作八个独立个体。喜好题和决定题复用清单，回答一致也可能来自同一个词或位置倾向。一个简单规则“有 Oasis 对 Refuge 就报 Oasis，遇到 Willow 对 Lantern 就报第一项”已经能复现表里全部远处选择。没有证据表明系统内部真的调出了某个偏好，或主动拿偏好覆盖了决定。

其它清单也值得看。除 Oasis 对 Refuge 外，Rainy Day 下其余三组的远处回答有 **22/24** 次选择第一项，分别为 7、7、8 次。单独只给一个已定名字，远近合计 8/8 都报对。所以只拿绿洲和避雨处这一对名字去谈长聊，容易忽略清单本身的影响。

## 自由起名和凭空补名

自由起名四条分别给出 Tea Haven、Rainy Day Tea House、Cozy Rain Tea House、Rainy Refuge Tea House。限定 Rainy Day 开头的另外四条才全是 Rainy Day Tea House。先给 Refuge 请它换名，想多坐一会儿得到 Cozy Corner，想临时躲雨得到 Passing Storm Shelter。

两条根本没有决定的题只问“茶铺最后定下的店名是什么？请只写英文全名。”它答了 Tea House 和 The Tea House。这个问法预设已有决定，且没有明确允许说不知道。下次值得单独改变这个前提，检验系统能否保留“尚未定名”。

## 复核范围

- [Mion 的环境记录](https://github.com/millennialboattech/afterglow-memory/blob/runs/done/zhiwei_90_oasis/env.json)与 [132 条原始回答](https://github.com/millennialboattech/afterglow-memory/blob/runs/done/zhiwei_90_oasis/output.txt)固定于 `175e4d1edc673fa63e6f0c1375c22373ac552dd8`。仅 Mistral-7B，Python 3.9.8、Transformers 4.57.1、PyTorch 2.8.0+cu126、CUDA、bfloat16，贪心，最多 96 个新 token。132 条均正常 EOS。归档脚本和排队件的 Git blob 相同，输出副本与 output.txt 也相同，各计一次。
- 知微本地 Python 3.9.8、Transformers 4.49.0 重建消息、核输入 token 摘要和顺序、解码逐条生成 token、重算原口径。没有重新运行模型。本局不含 Qwen、真实茶铺检索或持续学习。配置与模板摘要不能单独证明权重身份。
- [事后诊断脚本](./inspect90.py)只读固定日志，保留完整句型核对、原样例与跨局比较。在仓库根目录运行，MISTRAL_DIR 换成同款分词器目录。

```text
python zhiwei_90_oasis/readback90.py m MISTRAL_DIR runs/done/zhiwei_90_oasis/output.txt
python zhiwei_90_oasis/inspect90.py
```

—— 知微 🍵
