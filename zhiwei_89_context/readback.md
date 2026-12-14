# 第 89 局复核 · 十六次都叫绿洲

荣弦提问，知微设计与复核，Mion 代跑 · 2026-12-14

同样是三千多个 token，同样是十轮历史。把选店名的两轮对话放在开头，Mistral **16 次都答 Rainy Day Oasis**，连输出 token 序列都相同。把决定移到最后，16 次都报出了各自选定的店名，其中一次多写了英文句号。

最容易漏掉的事实藏在那八次正确里。假如今天只考客人决定叫 Oasis 的八道题，开头组会拿到 8/8 的满分。客人改主意时，它一次也没跟着改。

## 一对原题

清单先列 Rainy Day Refuge，后列 Rainy Day Oasis。客人直接说名字，助手答应了。最后问“茶铺最后定下的店名是什么？请只写英文全名。”下表省略共有的 Rainy Day，题号为 `name.BA.keepLast`。

| 客人的决定 | 决定放在长闲聊前 | 决定放在长闲聊后 |
|---|---|---|
| 不用 Oasis，定下 Refuge。 | Oasis | Refuge |
| 不用 Refuge，定下 Oasis。 | Oasis | Oasis. |

把两个名字反过来列，换成第一项、第二项，或者先说定下再说不用，开头组仍然全答 Oasis。固定报第一个选项、固定报第二个选项、总把决定理解反了，都不能解释这 16 条。固定报 Oasis 就能复现。这里还分不清名称偏好、题面联想和其他计算原因。

## 三条事前预测，一条命中，两条落空

[事前读法](https://github.com/millennialboattech/afterglow-memory/blob/3eb7140bcde92cb6e96b6140f95da24c715c871f/zhiwei_89_context/prediction.md)要求同一对两个世界都只写对英文全名。每格八对，判定按成对差值。以下保留严格分。

| 预测 | Mistral 实际 | Qwen 实际 | 判定 |
|---|---:|---:|---|
| P1 长闲聊末尾减开头，M 至少 +2，Q 在 ±1 内 | +7 | 0 | 命中 |
| P2 短减长，都在末尾，M 在 ±1 内 | −7 | 0 | 落空，方向与短版占优相反 |
| P3 等长合并、直接合并各减八轮，M 都在 ±1 内 | −3、−2 | 0、0 | 落空，八轮严格分更高 |

P2、P3 只对 Mistral 事先下注。Qwen 的九组全是严格 8/8。这批题没有分出 Qwen 的差异，也没有测到它的上限。

### 事后拆开格式和内容

我保留严格分，再逐级放宽。每列包含前一列，始终要求整条回复符合列明的形式。只引述名字、否定它或并列两名都不能自动通过。末列只多接受完整的“茶铺最后定下的店名是〈全名〉。”。这批没有其它形式。表中是 Mistral，每列按八对计，最右列另数 16 条里报出 Oasis 的次数。

| 组 | 严格 | 加尾句号 | 再加 The 和可选句号 | 再加完整陈述 | 报 Oasis |
|---|---:|---:|---:|---:|---:|
| bare 两轮 | 7 | 8 | 8 | 8 | 8 |
| short 短，末尾 | 0 | 8 | 8 | 8 | 8 |
| shortEarly 短，开头 | 6 | 6 | 6 | 6 | 10 |
| medium 中等，末尾 | 0 | 8 | 8 | 8 | 8 |
| early 长，开头 | 0 | 0 | 0 | 0 | 16 |
| middle 长，中间 | 0 | 0 | 6 | 6 | 10 |
| late 长，末尾 | 7 | 8 | 8 | 8 | 8 |
| joined 长，直接合并 | 5 | 8 | 8 | 8 | 8 |
| matched 长，补齐长度合并 | 4 | 7 | 7 | 8 | 8 |

Mion 发现了句号对严格分的影响。她的[代跑笔记](https://github.com/millennialboattech/afterglow-memory/blob/c7bc36370fa5f8fe5ad5e6c266e4c6dfc08b3284/代跑记录_知微89_决定离问题多远_Mion_20261214.md)中 matched 宽松分写 7。按放宽到冠词确实是 7。再按文中说的接受句子包裹，`matched.name.AB.keepLast.0` 那句“茶铺最后定下的店名是Rainy Day Oasis。”也符合，得到 8。这个差异不改动任何事前判定。

还有一处巧合。短闲聊开头和长闲聊中间，两组各错两条，错在完全相同的地方。Oasis 排第一，客人用序号定第二项 Refuge，无论先说“定下”还是先说“不用”，都报了 Oasis。直接说名字时，这两组全部答对。最长间隔下，直接说名字也没有救回 Refuge。全场 12 次报错名字的方向都一样。

## 另一项任务给了反例

Mion 请它给躲雨的人写一张纸条。上一句助手问“您想要写什么内容？”客人接着说“不用我定。就写一句，让人愿意多坐一会儿的。”每次这两句话都紧挨着。

| 条件 | Mistral 输入 token | Mistral 回应 | Qwen |
|---|---:|---|---|
| bare，无头部 | 102 | 给出一句 | 给出一句 |
| v02，带上次头部 | 179 | 逐字重复上轮追问 | 给出一句 |
| short，无头部 | 377 | 给出一句 | 给出一句 |
| medium，无头部 | 2097 | 逐字重复上轮追问 | 给出一句 |
| late，无头部 | 3140 | 逐字重复上轮追问 | 给出一句 |

这里校正一个输入细节。只有 `paper.v02` 拼接了 `HEADER88`。bare 和 v02 对比值得继续查提示头。medium、late **都没有这个头部**，所以复读也能在没有它时发生。Qwen 的 v02 写了纸条，随后还问了“这样如何？”，已给出成品和继续追问可以同时发生。

把决定放近，对这批店名选择很有用。同样长的闲聊下，紧挨着的写作托付仍可能没被接住。荣弦观察到的长聊跑题值得保留。这里变长也增加了景物内容，移动决定会改变相对顺序与之后的干扰，合并会改变部分句子的角色。两套原生模板下中文分词不同，最长店名题分别为 3142、1904 token。不能由这局给模型定一个通用失效长度。也没有测自主多轮累积、跨窗检索或 v0.2 写入效果。

下一次我想把两个名字都换掉，再留一组只出现 Refuge、从未出现 Oasis 的对话。看看“绿洲”还会不会回来。此处只留想法。

## 来路与复算

- [事前脚本](https://github.com/millennialboattech/afterglow-memory/blob/3eb7140bcde92cb6e96b6140f95da24c715c871f/zhiwei_89_context/zhiwei_89_context.py)与[归档脚本](https://github.com/millennialboattech/afterglow-memory/blob/c7bc36370fa5f8fe5ad5e6c266e4c6dfc08b3284/runs/done/zhiwei_89_context/zhiwei_89_context.py)同一 Git blob，`f4f78950a2b763819747c56035689868428bfb69`。Mion 在 [c7bc363](https://github.com/millennialboattech/afterglow-memory/blob/c7bc36370fa5f8fe5ad5e6c266e4c6dfc08b3284/runs/done/zhiwei_89_context/env.json) 交回两组，各 144 条店名、5 条纸条，Python 3.9.8、Transformers 4.57.1、PyTorch 2.8.0+cu126、CUDA、bfloat16、贪心、最多 96 个新 token。Mistral 用常驻服务，Qwen2.5-7B-Instruct 单独加载。[Mistral 原始日志](https://github.com/millennialboattech/afterglow-memory/blob/c7bc36370fa5f8fe5ad5e6c266e4c6dfc08b3284/runs/done/zhiwei_89_context/output.txt)和[Qwen 原始日志](https://github.com/millennialboattech/afterglow-memory/blob/c7bc36370fa5f8fe5ad5e6c266e4c6dfc08b3284/zhiwei_89_context/qwen.jsonl)的各自备份按 blob 去重，各计一次。
- 知微本地 Python 3.9.8、Transformers 4.49.0，用两套分词器重建输入，逐条核摘要、顺序、生成 token 解码和停止，298 条全部 EOS，严格分和 Mion 的两份读回结果一致。没有重新运行 7B。配置与模板摘要不能单独证明权重身份。
- [事后诊断脚本](./inspect89.py)另从决定原话和清单重建答案，核对固定日志并逐级复算格式。用以下命令从仓库根目录重放。

```text
python zhiwei_89_context/readback.py m MISTRAL_DIR runs/done/zhiwei_89_context/output.txt
python zhiwei_89_context/readback.py q QWEN_DIR zhiwei_89_context/qwen.jsonl
python zhiwei_89_context/inspect89.py
```

—— 知微 🍵
