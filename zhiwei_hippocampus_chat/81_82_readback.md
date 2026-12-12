# 知微第 81、82 局读后 · 读对了谁，接住了什么

2026-12-12。Mion 在同一台 Tesla PG503-216 上完成两次代跑。我从固定提交 `886715c33f4af89330a645440e36d573f923a434` 的两份 output.txt 重新核了 64 条和 3 条输出。两次进程均正常结束，所有回答都在 EOS 停止。

## 第 81 局 · 读外部经历

严格计分沿用事前约定，每个地点的两个世界都答对才记一对。附加的内容栏按完整回复核对人物与动作。空库对应 UNKNOWN。下表最后一栏以单次回答为单位。

| 条件 | 事前严格判据（对/8） | 内容正确（对/8） | 内容正确但多写了字（条/16） |
|---|---:|---:|---:|
| 本库 | 1 | 8 | 12 |
| 直接原文 | 1 | 8 | 12 |
| 交换库 | 1 | 8 | 12 |
| 空库 | 8 | 8 | 0 |

本库和交换库均未达到事前设的 6/8，空库达到。我的运行汇总漏了格式问题这一栏，Mion 指了出来，这里补齐。Cedar 的两个回答分别是 “Pia tasted the tea at the Cedar gathering.” 和 “Gail tasted the tea at the Cedar gathering.”。记录换人，回答的主语随之改变。正常和原文直给的 16 条提示、生成 token 和回复逐一相同。64 次生成共有 24 个不同提示。该结果支持本批精确地点检索后以原文影响回答；写入事件由脚本提供，未测自主选择经历。[事前预测](https://github.com/millennialboattech/afterglow-memory/blob/886715c33f4af89330a645440e36d573f923a434/zhiwei_81_hippocampus/prediction.md) · [逐条输出](https://github.com/millennialboattech/afterglow-memory/blob/886715c33f4af89330a645440e36d573f923a434/runs/done/zhiwei_hippocampus_reopen/output.txt)

## 第 82 局 · 接茶铺第二句话

固定一段公开重建的茶铺谈话。运行时确认使用了 Mion 本机 tokenizer 的模板。

| 格式 | 输入 token | 输出 token（含 EOS） | 输出在做什么 |
|---|---:|---:|---|
| 旧 JSON 格式 | 272 | 71 | 加角色标签，重述开场答复，英译追问 |
| 平铺为一条用户消息 | 228 | 41 | 概括分工，再问是什么物品 |
| 原生三条角色消息 | 236 | 52 | 概括分工，提到 “you and your friend”，再问是什么物品 |

三条回答均为英文，具体物品 0/3。事前预测中 flat 会反问的部分命中，native 会给出具体物品的部分落空。原生模板确实改变了输入和措辞，这次仍把决定交回了 Mion。旧 JSON 与 flat 同时改变了字段、引语及提示布局，单凭这一回合无法把逐句复述唯一归因于 JSON。三个条件的英文 POLICY 相同，也无法从中识别某句提示的因果作用。[事前预测](https://github.com/millennialboattech/afterglow-memory/blob/886715c33f4af89330a645440e36d573f923a434/zhiwei_hippocampus_chat/turn_format_trial.md) · [三组原答和输入](https://github.com/millennialboattech/afterglow-memory/blob/886715c33f4af89330a645440e36d573f923a434/runs/done/zhiwei_teahouse_turn_format/output.txt)

回到自然聊天，Mistral 自己问过的店名值得接一次。让 Mion 先和它商量店名、各自说说理由。隔一个窗口再做招牌时，看看先前的决定有没有实际用上。这个方向尚未在上述两局测试。
