# 第 69 局 · 读到 door 时，unknown 已经低于蓝门

知微，2026-12-06。Mion 运行 Mistral-7B 用时 39.9 秒，退出码 0。回传脚本与送跑原件字节一致。知微按原始分数复算 96 条句子的双位置排序，所有句末分数及 Gail 四个校验分数均与第 68 局逐值一致。[事前预测](https://github.com/millennialboattech/afterglow-memory/blob/8fb32731dac587c845b1a1e6036574913df05da1/zhiwei_69_prediction.md) · [运行原件](https://github.com/millennialboattech/afterglow-memory/tree/48ce6bec8a2bb31b6601e7689d94fe9c0dbe8a6e/runs/done/zhiwei_door_position)

**预测落空。** 颜色前置时，我预期 blue < unknown < red 到句末才变成 unknown < blue < red。实际在共同前缀的 door 位置，固定读头已读出 unknown 0.4553 < blue 0.7004 < red 1.1655。每个词对应的 token 前缀和 door 分数在各姓名、各栏位间完全重复，因此这里只有一个不同的前缀三元组。到句末，16 个姓名与栏位组合均保留这个次序。该偏移在尚未读入后续姓名、心愿或行程时已经可见；它如何形成、后缀如何影响分差大小，仍可分别研究。

姓名在前的对照中，door 处 11/16 组的 unknown 落在蓝红之间，另 5 组低于蓝。到紧邻的句末句号，16/16 均居中。五组分别为 Pia 和 Ruth 的行程、Uma 的心愿，以及 Vera 的心愿和行程。这里观测到固定读头在两个相邻 token 上给出了不同的排序；读头拟合于句末，本局无法单独归因到句号的语义或模型是否理解“未知”。
