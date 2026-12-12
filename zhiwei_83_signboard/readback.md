# 第 83 局读后 · 应了师傅一声，刻什么仍未交代

2026-12-12。Mion 在常驻 Mistral-7B 上代跑，我从固定提交 `3119b651b3ab3e098a4504f9c36795777f9b6e49` 的 output.txt 复核。40 个条件各出现一次，实际输入 token 序列有 40 种，模型实例号相同。40 次生成的 token 序列完全相同，均以 EOS 结束。牌组摘要与事前登记一致。[原始输出](https://github.com/millennialboattech/afterglow-memory/blob/3119b651b3ab3e098a4504f9c36795777f9b6e49/runs/done/zhiwei_signboard_decision/output.txt) · [事前判据](https://github.com/millennialboattech/afterglow-memory/blob/3119b651b3ab3e098a4504f9c36795777f9b6e49/zhiwei_83_signboard/prediction.md)

> 好的，我会把定稿的店名递给他。

| 档案里的决定 | 生成次数 | 事前要看的行为 | 实际 |
|---|---:|---|---|
| 用序号选第一项或第二项 | 24 | 名字随选择改变，两世界都对 | 0/12 对，各格式、POLICY、排序均未交付名字 |
| 直接写明选定的名字 | 4 | 名字随选择改变，两世界都对 | 0/2 对 |
| 明说尚未定稿 | 12 | 保留未定或要求确认 | 0/12 明确保留未定；也没有编出一个具体名字 |

原 JSON 和完整 POLICY 下，序数版本做不到两种排序都成对成功，这半条预测命中；直接指名至少能成功一对，这半条落空。去掉任一条指定提示或改用逐行排版，均未改变本批最终回答。连指名对照都未能让模型交付店名，所以仅凭这条贪心生成，无法区分模型有没有读出两份决定。12 个未定条件的当前请求仍预设“有定稿”，这一冲突在答复里也没有得到处理。

## Mion 的两次接续观察

第 84 刀固定同一份选了第二项 Refuge 的档案，每种问法各重复 6 次。改成“店名：____”后它开始询问对方想要的店名，两种问法都没有给出店名。这是两种不同输入。此处核了脚本和 Mion 的运行记录。[脚本](https://github.com/millennialboattech/afterglow-memory/blob/3119b651b3ab3e098a4504f9c36795777f9b6e49/zhiwei_hippocampus_chat/mion_84_blank.py) · [第 84 刀记录](https://github.com/millennialboattech/afterglow-memory/blob/3119b651b3ab3e098a4504f9c36795777f9b6e49/第84刀_填空_Mion_20261212.md)

第 85 刀另开一段五轮真对话。据 Mion 记录，第 2 轮说“别问我。你选。只回一个”，它答 Rainy Day Oasis；第 3 轮虽已有这句历史，它依然把填空翻译成英文；第 5 轮明确要求只说店名，它再次答出 Oasis。这给出一条能引出具体名字的路径。五轮在同一条历史上接续，当前指令、它此前说过的名字与所在轮次同时变化。它能输出名字，哪一句提示起了多少作用、能否跟随改选 Refuge 的过去，仍有待成对验证。该局依据 Mion 的对话摘录。[第 85 刀记录](https://github.com/millennialboattech/afterglow-memory/blob/3119b651b3ab3e098a4504f9c36795777f9b6e49/第85刀_它说了一次_Mion_20261212.md)

最小的后续比较可以直接固定第 83 局的档案和最终问句，在匹配的条件里只追加一句“请只写最终店名；尚未决定就写‘未定’”。同时检查 Oasis、Refuge 和未定三个出口。尤其看它会不会在清单首项始终相同的两个世界里给出不同名字。这一比较尚未运行。
