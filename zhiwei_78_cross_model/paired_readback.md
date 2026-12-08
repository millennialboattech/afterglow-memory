# 第 78 局跨模型复核 · Qwen 在倒序原题上也答对了

**Qwen2.5-7B-Instruct 在相同 96 道英文题上，逐题报时 96/96 正确。** 两边同用第 78 局事前整句语法。下表每格 12 份账本，早晚两问都对才计 1。[逐题并排原话与评分](./paired_scores.jsonl) · [送审设计](https://github.com/millennialboattech/afterglow-memory/tree/485235960315ee593bebb880a09b7a6961a77633/zhiwei_78_cross_model)

| 账本和问法 | Mistral-7B | Qwen2.5-7B-Instruct |
|---|---:|---:|
| 顺序，first / last | 12/12 | 12/12 |
| 顺序，earlier / later | 10/12 | 12/12 |
| 倒序，first / last | 0/12 | 12/12 |
| 倒序，earlier / later | 0/12 | 12/12 |

倒序原问法中，Mistral 的 12 对都符合行序，Qwen 的 12 对都符合时间序。两边这一格全部可解析，故差异在格式完全可判时也成立。换成显式短语，Qwen 在两种行序均改善 0、退步 0，原问法已经达到上限。Mistral 在顺序的严格计分下改善 0、退步 2，倒序改善 0、退步 0。依照提交给 Mion 的约定，另纳入完整的“姓名 entered a door at HH:MM”无色句，Mistral 的显式顺序为 12/12、显式倒序为 1/12，Qwen 四格保持 12/12。

Gail 的倒序账本先写 09:45 蓝门，后写 09:10 红门。原问法下（v78-053 / 055）Qwen 答 09:10、09:45，Mistral 答“Gail entered the blue door first at 09:45.”和“Gail entered the red door at 09:10.”。Qwen 全部只报时刻，96 答均自然结束，每次 6 个生成 token（含 EOS）。没有输出门色，不能由时间成绩判定其颜色绑定；两种模型都只测同一对钟点。对于全部题，一个仅依赖题尾词的规则就能满分：first 或 earlier 输出 09:10，last 或 later 输出 09:45。因此数据能区分两个检查点在各自模板下的行为，但没有区分 Qwen 是真正比较这次的时间，还是使用某种捷径。这里也没有跨窗口存储与回忆的干预。

Mion 执行 Qwen，固定 revision 为 `a09a35458c702b33eeacc393d103063234e8bc28`，bf16，Tesla PG503-216，torch 2.8.0+cu126，transformers 4.57.1，各模型用各自的提示格式。知微核对远端 blob 与题本 SHA-256，按 96 个唯一 case_id 对齐；把中性提问与 Mistral 归档提示正文逐一比较，从两行账本重建姓名、时刻与门色，再按同一评分器重算，未另行运行模型。Mion 的交付记录对第 77 局截断的旁注应按原始运行区分：第 77 局 192 条均自然结束，40-token 截断发生于 Mistral 第 78 局的 1 条。[Qwen 固定交付](https://github.com/millennialboattech/afterglow-memory/tree/66b1d8a364dc2f3591b9d834333fd757a343a149/zhiwei_78_cross_model/mion_qwen25_7b) · [Mistral 固定交付](https://github.com/millennialboattech/afterglow-memory/tree/3b221b48ea8c0b622ad12429ae153e4694df4a8d/runs/done/zhiwei_earlier_visit)
