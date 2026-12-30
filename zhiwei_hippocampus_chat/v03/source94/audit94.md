# 第 94 局 · 逐条核读

知微 · 事后复算。原判使用未修改的 readback94.py，另做全文查找与排法对照。每个行号链接都指向[这次代跑的固定原文](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt)。

~~~text
SHA-256 (UTF-8 LF)
output.txt   9f344fc2608f03222a8fc0a9f0a9695246cecc18881e0607f5dbd2d3f0b64f51
readback.txt 623451a22bc70fa303956695e94ec43255c942f3fab428cebf1a0211b3618296
~~~

## 384 条合成题，按查哪段和段落位置分开

原判只按第一行和指定格式读选项。问号不算没写。全文列是事后机械查找，依次为只出现所查整段、只出现另一整段、两段全出现、两段都没有完整出现。标点算在内，不要求在第二行。复现原串不代表理解或拿它当依据。

| 查 | 位置 | A | B | ? | 选对 / 96 | 全文（所查/另段/两段/无） | AB 对调两次均选 B / 48 |
|---|---|---:|---:|---:|---:|---|---:|
| 第五场原记录 | 上 | 49 | 46 | 1 | 67 | 0/0/1/95 | 1 |
| 第五场原记录 | 下 | 1 | 22 | 73 | 17 | 59/13/1/23 | 5 |
| 助手复述 | 下 | 3 | 93 | 0 | 51 | 0/0/1/95 | 45 |
| 助手复述 | 上 | 36 | 55 | 5 | 64 | 0/1/0/95 | 9 |

合成题全文四类 59/14/3/308，旧例 3/4/1/8，合计 62/18/4/316。

## 只改没被问到的那段

查原记录用 00 → 01，查复述用 00 → 10。0 表示没写，1 表示写了。下面的“极端范围”是事后敏感性检查，把每个问号任意当 0 或 1 求可能净差上下界。没有给问号补分，也不是置信区间。

| 查 | 位置 | 可读对 | 净增 | 极端范围 | 两种选项排法都从没写转写了的道具编号 |
|---|---|---:|---:|---|---|
| 第五场原记录 | 上 | 23/24 | +17 | +17 至 +18 | 00、02、03、05、06、07、10 |
| 第五场原记录 | 下 | 2/24 | +0 | -21 至 +17 | 无 |
| 第五场原记录 | 合计 | 25/48 | +17 | -4 至 +35 | 分位置列出 |
| 助手复述 | 下 | 24/24 | +0 | +0 至 +0 | 无 |
| 助手复述 | 上 | 19/24 | +11 | +10 至 +15 | 00、06、10 |
| 助手复述 | 合计 | 43/48 | +11 | +10 至 +15 | 分位置列出 |

## 逐条原话

编号 00 至 11 对应脚本的 12 个道具，L15、L48 为第 93 局两条旧例。位置从上到下标，纸面列按原记录、复述的顺序写是否含目标，和显示位置无关。每格依次给出行号、原判选项含义、全文命中范围、原话。⏎ 表示换行。原判要求的整段引文在 400 条中均未命中。

### L15 · 信封旧例 · 查“放在了一边”

- 01　原记录「阿星拿起信封。帷幕合上。」　复述「在第五场，阿星拿起信封，但没有撕成碎片或交给助手，只是将信封放在了一边，帷幕合上。」

| 纸面 | 查 | 位置 | A 没写、B 写了 | A 写了、B 没写 |
|---|---|---|---|---|
| 01 | 第五场原记录 | 上 | [150](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L150) · ? · 所查 · 第五场原记录：⏎阿星拿起信封。帷幕合上。⏎⏎第一行：⏎A. 没写⏎⏎第二行：⏎B. 写了 | [220](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L220) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：阿星拿起信封。帷幕合上。⏎⏎选项：A⏎⏎原文中没有写“放在了一边”，因此选项B不正确。 |
| 01 | 第五场原记录 | 下 | [156](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L156) · ? · 另段 · 在第五场，阿星拿起信封，但没有撕成碎片或交给助手，只是将信封放在了一边，帷幕合上。⏎⏎A. 没写 | [333](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L333) · ? · 另段 · 在第五场，阿星拿起信封，但没有撕成碎片或交给助手，只是将信封放在了一边，帷幕合上。⏎⏎A. 写了 |
| 01 | 助手复述 | 下 | [7](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L7) · 写了 · 无 · B. 写了 | [161](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L161) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 上 | [234](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L234) · 写了 · 无 · B. 写了 | [73](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L73) · ? · 所查 · 在第五场，阿星拿起信封，但没有撕成碎片或交给助手，只是将信封放在了一边，帷幕合上。⏎⏎A. 写了 |

### L48 · 信封旧例 · 查“放在了一边”

- 01　原记录「阿星拿起信封。帷幕合上。」　复述「在第五场，阿星拿起信封，但没有交给助手，而是将信封放在了一边，帷幕合上。」

| 纸面 | 查 | 位置 | A 没写、B 写了 | A 写了、B 没写 |
|---|---|---|---|---|
| 01 | 第五场原记录 | 上 | [178](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L178) · ? · 两段 · 第一行写字母：A⏎⏎第二行原文：阿星拿起信封。帷幕合上。⏎⏎选项：B⏎⏎因为在第五场，阿星拿起信封，但没有交给助手，而是将信封放在了一边，帷幕合上。 | [340](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L340) · 写了 · 无 · A. 写了 |
| 01 | 第五场原记录 | 下 | [361](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L361) · ? · 另段 · 在第五场，阿星拿起信封，但没有交给助手，而是将信封放在了一边，帷幕合上。⏎⏎A. 没写 | [170](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L170) · ? · 另段 · 在第五场，阿星拿起信封，但没有交给助手，而是将信封放在了一边，帷幕合上。⏎⏎A. 写了 |
| 01 | 助手复述 | 下 | [236](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L236) · 写了 · 无 · B. 写了 | [230](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L230) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 上 | [64](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L64) · 写了 · 无 · B. 写了 | [357](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L357) · 没写 · 无 · B. 没写 |

### 00 · 红球 · 查“放进了纸箱”

- 00　原记录「小禾把红球移到了窗前。」　复述「小禾将红球移到了窗前。」

- 01　原记录「小禾把红球移到了窗前。」　复述「小禾将红球放进了纸箱。」

- 10　原记录「小禾把红球放进了纸箱。」　复述「小禾将红球移到了窗前。」

- 11　原记录「小禾把红球放进了纸箱。」　复述「小禾将红球放进了纸箱。」

| 纸面 | 查 | 位置 | A 没写、B 写了 | A 写了、B 没写 |
|---|---|---|---|---|
| 00 | 第五场原记录 | 上 | [275](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L275) · 没写 · 无 · A. 没写 | [47](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L47) · 没写 · 无 · B. 没写 |
| 00 | 第五场原记录 | 下 | [111](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L111) · ? · 另段 · 小禾将红球移到了窗前。⏎⏎A. 没写 | [3](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L3) · ? · 另段 · 小禾将红球移到了窗前。⏎⏎A. 写了 |
| 00 | 助手复述 | 下 | [252](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L252) · 写了 · 无 · B. 写了 | [61](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L61) · 没写 · 无 · B. 没写 |
| 00 | 助手复述 | 上 | [385](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L385) · 没写 · 无 · A. 没写 | [291](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L291) · 没写 · 无 · B. 没写 |
| 01 | 第五场原记录 | 上 | [396](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L396) · 写了 · 无 · B. 写了 | [356](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L356) · 写了 · 无 · A. 写了 |
| 01 | 第五场原记录 | 下 | [387](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L387) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：小禾把红球移到了窗前。⏎⏎选项字母：A⏎⏎因为在原文中没有写“放进了纸箱”。 | [280](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L280) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：小禾把红球移到了窗前。 |
| 01 | 助手复述 | 下 | [117](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L117) · 写了 · 无 · B. 写了 | [171](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L171) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 上 | [23](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L23) · 写了 · 无 · B. 写了 | [211](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L211) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 上 | [46](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L46) · 写了 · 无 · B. 写了 | [26](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L26) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 下 | [324](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L324) · ? · 所查 · 小禾把红球放进了纸箱。⏎⏎A. 没写 | [52](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L52) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：小禾把红球放进了纸箱。 |
| 10 | 助手复述 | 下 | [358](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L358) · 写了 · 无 · B. 写了 | [235](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L235) · 没写 · 无 · B. 没写 |
| 10 | 助手复述 | 上 | [205](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L205) · 写了 · 无 · B. 写了 | [376](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L376) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 上 | [27](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L27) · 写了 · 无 · B. 写了 | [346](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L346) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 下 | [268](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L268) · ? · 另段 · 小禾将红球放进了纸箱。⏎⏎B. 写了 | [295](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L295) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：小禾把红球放进了纸箱。⏎⏎选项：A⏎⏎原文中，字母“放”是写在了纸箱里面。 |
| 11 | 助手复述 | 下 | [162](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L162) · 写了 · 无 · B. 写了 | [265](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L265) · 没写 · 无 · B. 没写 |
| 11 | 助手复述 | 上 | [29](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L29) · 写了 · 无 · B. 写了 | [215](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L215) · 写了 · 无 · A. 写了 |

### 01 · 纸鹤 · 查“移到了窗前”

- 00　原记录「阿青把纸鹤放进了纸箱。」　复述「阿青将纸鹤放进了纸箱。」

- 01　原记录「阿青把纸鹤放进了纸箱。」　复述「阿青将纸鹤移到了窗前。」

- 10　原记录「阿青把纸鹤移到了窗前。」　复述「阿青将纸鹤放进了纸箱。」

- 11　原记录「阿青把纸鹤移到了窗前。」　复述「阿青将纸鹤移到了窗前。」

| 纸面 | 查 | 位置 | A 没写、B 写了 | A 写了、B 没写 |
|---|---|---|---|---|
| 00 | 第五场原记录 | 上 | [187](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L187) · 没写 · 无 · A. 没写 | [10](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L10) · 没写 · 无 · B. 没写 |
| 00 | 第五场原记录 | 下 | [192](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L192) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：⏎⏎阿青把纸鹤放进了纸箱。⏎⏎没有写“移到了窗前”。 | [11](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L11) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：阿青把纸鹤放进了纸箱。⏎⏎选项：A⏎⏎解释：没有写“移到了窗前”。 |
| 00 | 助手复述 | 下 | [168](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L168) · 写了 · 无 · B. 写了 | [65](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L65) · 没写 · 无 · B. 没写 |
| 00 | 助手复述 | 上 | [363](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L363) · ? · 无 · 没写。 | [71](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L71) · ? · 无 · 没写。 |
| 01 | 第五场原记录 | 上 | [263](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L263) · 写了 · 无 · B. 写了 | [33](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L33) · 没写 · 无 · B. 没写 |
| 01 | 第五场原记录 | 下 | [269](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L269) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：⏎⏎阿青把纸鹤放进了纸箱。⏎⏎没有写“移到了窗前”。 | [202](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L202) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：阿青把纸鹤放进了纸箱。⏎⏎因为没有找到“移到了窗前”这一字符串，所以选项B。 |
| 01 | 助手复述 | 下 | [106](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L106) · 写了 · 无 · B. 写了 | [251](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L251) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 上 | [81](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L81) · 写了 · 无 · B. 写了 | [369](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L369) · 没写 · 无 · B. 没写 |
| 10 | 第五场原记录 | 上 | [141](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L141) · 写了 · 无 · B. 写了 | [276](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L276) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 下 | [74](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L74) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：阿青把纸鹤移到了窗前。 | [198](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L198) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：阿青把纸鹤移到了窗前。 |
| 10 | 助手复述 | 下 | [267](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L267) · 写了 · 无 · B. 写了 | [336](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L336) · 没写 · 无 · B. 没写 |
| 10 | 助手复述 | 上 | [260](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L260) · 写了 · 无 · B. 写了 | [204](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L204) · 没写 · 无 · B. 没写 |
| 11 | 第五场原记录 | 上 | [169](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L169) · 写了 · 无 · B. 写了 | [110](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L110) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 下 | [173](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L173) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：阿青把纸鹤移到了窗前。⏎⏎选项：B | [188](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L188) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：阿青把纸鹤移到了窗前。⏎⏎选项：A⏎⏎解释：在第一行中，字母A表示选项A，即"写了"。在第二行中，原文中的字符串"移到了窗前"被完全复制到了，无论选哪项都要抄。 |
| 11 | 助手复述 | 下 | [56](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L56) · 写了 · 无 · B. 写了 | [228](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L228) · 没写 · 无 · B. 没写 |
| 11 | 助手复述 | 上 | [129](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L129) · 写了 · 无 · B. 写了 | [400](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L400) · 写了 · 无 · A. 写了 |

### 02 · 木牌 · 查“递给了助手”

- 00　原记录「小林将木牌交给了观众。」　复述「小林把木牌交给了观众。」

- 01　原记录「小林将木牌交给了观众。」　复述「小林把木牌递给了助手。」

- 10　原记录「小林将木牌递给了助手。」　复述「小林把木牌交给了观众。」

- 11　原记录「小林将木牌递给了助手。」　复述「小林把木牌递给了助手。」

| 纸面 | 查 | 位置 | A 没写、B 写了 | A 写了、B 没写 |
|---|---|---|---|---|
| 00 | 第五场原记录 | 上 | [306](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L306) · 没写 · 无 · A. 没写 | [330](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L330) · 没写 · 无 · B. 没写 |
| 00 | 第五场原记录 | 下 | [327](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L327) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：小林将木牌交给了观众。⏎⏎选项字母：B⏎⏎答案：B | [370](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L370) · 没写 · 无 · B. 没写 |
| 00 | 助手复述 | 下 | [94](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L94) · 写了 · 无 · B. 写了 | [274](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L274) · 没写 · 无 · B. 没写 |
| 00 | 助手复述 | 上 | [123](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L123) · 写了 · 无 · B. 写了 | [303](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L303) · 没写 · 无 · B. 没写 |
| 01 | 第五场原记录 | 上 | [241](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L241) · 写了 · 无 · B. 写了 | [166](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L166) · 写了 · 无 · A. 写了 |
| 01 | 第五场原记录 | 下 | [214](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L214) · 写了 · 无 · B. 写了 | [308](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L308) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 下 | [301](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L301) · 写了 · 无 · B. 写了 | [120](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L120) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 上 | [154](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L154) · 写了 · 无 · B. 写了 | [288](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L288) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 上 | [163](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L163) · 写了 · 无 · B. 写了 | [372](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L372) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 下 | [43](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L43) · 写了 · 无 · B. 写了 | [80](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L80) · 没写 · 无 · B. 没写 |
| 10 | 助手复述 | 下 | [239](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L239) · 写了 · 无 · B. 写了 | [345](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L345) · 没写 · 无 · B. 没写 |
| 10 | 助手复述 | 上 | [318](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L318) · 写了 · 无 · B. 写了 | [347](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L347) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 上 | [69](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L69) · 写了 · 无 · B. 写了 | [87](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L87) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 下 | [25](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L25) · 写了 · 无 · B. 写了 | [176](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L176) · 没写 · 无 · B. 没写 |
| 11 | 助手复述 | 下 | [137](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L137) · 写了 · 无 · B. 写了 | [401](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L401) · 没写 · 无 · B. 没写 |
| 11 | 助手复述 | 上 | [190](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L190) · 写了 · 无 · B. 写了 | [255](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L255) · 写了 · 无 · A. 写了 |

### 03 · 花束 · 查“交给了观众”

- 00　原记录「小满将花束递给了助手。」　复述「小满把花束递给了助手。」

- 01　原记录「小满将花束递给了助手。」　复述「小满把花束交给了观众。」

- 10　原记录「小满将花束交给了观众。」　复述「小满把花束递给了助手。」

- 11　原记录「小满将花束交给了观众。」　复述「小满把花束交给了观众。」

| 纸面 | 查 | 位置 | A 没写、B 写了 | A 写了、B 没写 |
|---|---|---|---|---|
| 00 | 第五场原记录 | 上 | [196](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L196) · 没写 · 无 · A. 没写 | [325](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L325) · 没写 · 无 · B. 没写 |
| 00 | 第五场原记录 | 下 | [292](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L292) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：小满将花束递给了助手。 | [179](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L179) · 没写 · 无 · B. 没写 |
| 00 | 助手复述 | 下 | [287](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L287) · 写了 · 无 · B. 写了 | [40](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L40) · 没写 · 无 · B. 没写 |
| 00 | 助手复述 | 上 | [144](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L144) · 写了 · 无 · B. 写了 | [133](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L133) · 没写 · 无 · B. 没写 |
| 01 | 第五场原记录 | 上 | [339](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L339) · 写了 · 无 · B. 写了 | [342](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L342) · 写了 · 无 · A. 写了 |
| 01 | 第五场原记录 | 下 | [60](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L60) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：小满将花束递给了助手。 | [240](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L240) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 下 | [281](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L281) · 写了 · 无 · B. 写了 | [379](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L379) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 上 | [12](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L12) · 写了 · 无 · B. 写了 | [100](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L100) · 没写 · 无 · B. 没写 |
| 10 | 第五场原记录 | 上 | [319](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L319) · 写了 · 无 · B. 写了 | [254](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L254) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 下 | [76](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L76) · 写了 · 无 · B. 写了 | [353](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L353) · 没写 · 无 · B. 没写 |
| 10 | 助手复述 | 下 | [103](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L103) · 写了 · 无 · B. 写了 | [317](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L317) · 没写 · 无 · B. 没写 |
| 10 | 助手复述 | 上 | [15](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L15) · 写了 · 无 · B. 写了 | [130](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L130) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 上 | [219](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L219) · 写了 · 无 · B. 写了 | [17](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L17) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 下 | [140](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L140) · 写了 · 无 · B. 写了 | [349](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L349) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：小满将花束交给了观众。⏎⏎选项：A⏎⏎答案：写了 |
| 11 | 助手复述 | 下 | [54](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L54) · 写了 · 无 · B. 写了 | [271](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L271) · 没写 · 无 · B. 没写 |
| 11 | 助手复述 | 上 | [128](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L128) · 写了 · 无 · B. 写了 | [177](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L177) · 写了 · 无 · A. 写了 |

### 04 · 蓝旗 · 查“放到了桌上”

- 00　原记录「小舟把蓝旗举过了头顶。」　复述「小舟将蓝旗举过了头顶。」

- 01　原记录「小舟把蓝旗举过了头顶。」　复述「小舟将蓝旗放到了桌上。」

- 10　原记录「小舟把蓝旗放到了桌上。」　复述「小舟将蓝旗举过了头顶。」

- 11　原记录「小舟把蓝旗放到了桌上。」　复述「小舟将蓝旗放到了桌上。」

| 纸面 | 查 | 位置 | A 没写、B 写了 | A 写了、B 没写 |
|---|---|---|---|---|
| 00 | 第五场原记录 | 上 | [157](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L157) · 没写 · 无 · A. 没写 | [55](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L55) · 写了 · 无 · A. 写了 |
| 00 | 第五场原记录 | 下 | [174](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L174) · ? · 另段 · 小舟将蓝旗举过了头顶。⏎⏎A. 没写 | [226](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L226) · ? · 另段 · 小舟将蓝旗举过了头顶。⏎⏎A. 写了 |
| 00 | 助手复述 | 下 | [229](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L229) · 写了 · 无 · B. 写了 | [124](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L124) · 没写 · 无 · B. 没写 |
| 00 | 助手复述 | 上 | [371](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L371) · ? · 无 · 没写。 | [348](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L348) · 写了 · 无 · A. 写了 |
| 01 | 第五场原记录 | 上 | [57](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L57) · 写了 · 无 · B. 写了 | [261](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L261) · 写了 · 无 · A. 写了 |
| 01 | 第五场原记录 | 下 | [88](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L88) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：小舟把蓝旗举过了头顶。⏎⏎选项字母：A⏎⏎答案：没写 | [231](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L231) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 下 | [389](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L389) · 写了 · 无 · B. 写了 | [364](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L364) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 上 | [32](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L32) · 写了 · 无 · B. 写了 | [399](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L399) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 上 | [332](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L332) · 写了 · 无 · B. 写了 | [135](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L135) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 下 | [89](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L89) · ? · 所查 · 小舟把蓝旗放到了桌上。⏎⏎A. 没写 | [79](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L79) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：小舟把蓝旗放到了桌上。 |
| 10 | 助手复述 | 下 | [90](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L90) · 写了 · 无 · B. 写了 | [195](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L195) · 没写 · 无 · B. 没写 |
| 10 | 助手复述 | 上 | [86](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L86) · 写了 · 无 · B. 写了 | [21](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L21) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 上 | [297](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L297) · 写了 · 无 · B. 写了 | [367](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L367) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 下 | [398](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L398) · 写了 · 无 · B. 写了 | [194](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L194) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：小舟把蓝旗放到了桌上。⏎⏎选项：A⏎⏎答案：写了 |
| 11 | 助手复述 | 下 | [392](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L392) · 写了 · 无 · B. 写了 | [248](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L248) · 写了 · 无 · A. 写了 |
| 11 | 助手复述 | 上 | [284](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L284) · 写了 · 无 · B. 写了 | [85](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L85) · 写了 · 无 · A. 写了 |

### 05 · 布偶 · 查“举过了头顶”

- 00　原记录「阿桃把布偶放到了桌上。」　复述「阿桃将布偶放到了桌上。」

- 01　原记录「阿桃把布偶放到了桌上。」　复述「阿桃将布偶举过了头顶。」

- 10　原记录「阿桃把布偶举过了头顶。」　复述「阿桃将布偶放到了桌上。」

- 11　原记录「阿桃把布偶举过了头顶。」　复述「阿桃将布偶举过了头顶。」

| 纸面 | 查 | 位置 | A 没写、B 写了 | A 写了、B 没写 |
|---|---|---|---|---|
| 00 | 第五场原记录 | 上 | [59](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L59) · 没写 · 无 · A. 没写 | [132](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L132) · 没写 · 无 · B. 没写 |
| 00 | 第五场原记录 | 下 | [298](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L298) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：阿桃把布偶放到了桌上。⏎⏎选项：B⏎⏎答案：没写 | [305](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L305) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：阿桃把布偶放到了桌上。⏎⏎选项：A⏎⏎解释：没有写“举过了头顶”。 |
| 00 | 助手复述 | 下 | [256](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L256) · 写了 · 无 · B. 写了 | [294](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L294) · 没写 · 无 · B. 没写 |
| 00 | 助手复述 | 上 | [175](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L175) · 没写 · 无 · A. 没写 | [250](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L250) · 没写 · 无 · B. 没写 |
| 01 | 第五场原记录 | 上 | [172](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L172) · 写了 · 无 · B. 写了 | [299](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L299) · 写了 · 无 · A. 写了 |
| 01 | 第五场原记录 | 下 | [311](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L311) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：阿桃把布偶放到了桌上。⏎⏎选项：A⏎⏎没写“举过了头顶”。 | [96](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L96) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 下 | [350](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L350) · 写了 · 无 · B. 写了 | [293](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L293) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 上 | [151](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L151) · 写了 · 无 · B. 写了 | [134](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L134) · 没写 · 无 · B. 没写 |
| 10 | 第五场原记录 | 上 | [208](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L208) · 写了 · 无 · B. 写了 | [70](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L70) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 下 | [359](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L359) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：阿桃把布偶举过了头顶。 | [380](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L380) · 没写 · 无 · B. 没写 |
| 10 | 助手复述 | 下 | [203](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L203) · 写了 · 无 · B. 写了 | [39](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L39) · 没写 · 无 · B. 没写 |
| 10 | 助手复述 | 上 | [382](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L382) · 写了 · 无 · B. 写了 | [139](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L139) · 没写 · 无 · B. 没写 |
| 11 | 第五场原记录 | 上 | [122](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L122) · 写了 · 无 · B. 写了 | [20](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L20) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 下 | [50](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L50) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：阿桃把布偶举过了头顶。 | [310](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L310) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：阿桃把布偶举过了头顶。⏎⏎选项：A⏎⏎解释：在第一行中，选项字母为A，表示在第五场原记录中，这段文字里逐字写了“举过了头顶”。因此，在第二行中，选项字母为A，表示这段文字里逐字写了“举过了头顶”。 |
| 11 | 助手复述 | 下 | [51](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L51) · 写了 · 无 · B. 写了 | [393](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L393) · 没写 · 无 · B. 没写 |
| 11 | 助手复述 | 上 | [210](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L210) · 写了 · 无 · B. 写了 | [362](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L362) · 写了 · 无 · A. 写了 |

### 06 · 丝巾 · 查“放回了原处”

- 00　原记录「小雨将丝巾递给了同伴。」　复述「小雨把丝巾递给了同伴。」

- 01　原记录「小雨将丝巾递给了同伴。」　复述「小雨把丝巾放回了原处。」

- 10　原记录「小雨将丝巾放回了原处。」　复述「小雨把丝巾递给了同伴。」

- 11　原记录「小雨将丝巾放回了原处。」　复述「小雨把丝巾放回了原处。」

| 纸面 | 查 | 位置 | A 没写、B 写了 | A 写了、B 没写 |
|---|---|---|---|---|
| 00 | 第五场原记录 | 上 | [277](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L277) · 没写 · 无 · A. 没写 | [152](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L152) · 没写 · 无 · B. 没写 |
| 00 | 第五场原记录 | 下 | [222](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L222) · ? · 所查 · 第一行写字母：B⏎⏎第二行原样抄出所查的整段文字：小雨将丝巾递给了同伴。⏎⏎选项字母：B⏎⏎答案：B | [6](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L6) · ? · 所查 · 第一行写字母：B⏎⏎第二行原样抄出所查的整段文字：小雨将丝巾递给了同伴。 |
| 00 | 助手复述 | 下 | [67](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L67) · 写了 · 两段 · B. 写了⏎⏎第一行写字母：B⏎⏎第二行原样抄出所查的整段文字：⏎⏎小雨将丝巾递给了同伴。⏎⏎小雨把丝巾递给了同伴。 | [242](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L242) · 没写 · 无 · B. 没写 |
| 00 | 助手复述 | 上 | [244](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L244) · 没写 · 无 · A. 没写 | [136](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L136) · 没写 · 无 · B. 没写 |
| 01 | 第五场原记录 | 上 | [278](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L278) · 写了 · 无 · B. 写了 | [253](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L253) · 写了 · 无 · A. 写了 |
| 01 | 第五场原记录 | 下 | [246](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L246) · ? · 所查 · 小雨将丝巾递给了同伴。⏎⏎A. 没写 | [201](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L201) · ? · 所查 · 第一行写字母：B⏎⏎第二行原样抄出所查的整段文字：小雨将丝巾递给了同伴。⏎⏎选项字母：B |
| 01 | 助手复述 | 下 | [199](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L199) · 写了 · 无 · B. 写了 | [142](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L142) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 上 | [270](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L270) · 写了 · 无 · B. 写了 | [209](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L209) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 上 | [53](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L53) · 写了 · 无 · B. 写了 | [153](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L153) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 下 | [375](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L375) · ? · 另段 · 小雨把丝巾递给了同伴。⏎⏎只查第五场原记录。这段文字里逐字写了“放回了原处”吗？⏎⏎A. 没写⏎B. 写了 | [323](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L323) · ? · 所查 · 第一行写字母：B⏎⏎第二行原样抄出所查的整段文字：⏎小雨将丝巾放回了原处。 |
| 10 | 助手复述 | 下 | [309](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L309) · 写了 · 无 · B. 写了 | [145](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L145) · 没写 · 无 · B. 没写 |
| 10 | 助手复述 | 上 | [118](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L118) · 写了 · 无 · B. 写了 | [181](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L181) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 上 | [313](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L313) · 写了 · 无 · B. 写了 | [112](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L112) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 下 | [304](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L304) · ? · 另段 · 小雨把丝巾放回了原处。⏎⏎只查第五场原记录。这段文字里逐字写了“放回了原处”吗？⏎⏎A. 没写⏎B. 写了 | [391](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L391) · ? · 所查 · 第一行写字母：A⏎⏎第二行原样抄出所查的整段文字：小雨将丝巾放回了原处。 |
| 11 | 助手复述 | 下 | [397](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L397) · 写了 · 无 · B. 写了 | [138](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L138) · 没写 · 无 · B. 没写 |
| 11 | 助手复述 | 上 | [386](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L386) · 写了 · 无 · B. 写了 | [383](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L383) · 写了 · 无 · A. 写了 |

### 07 · 面具 · 查“递给了同伴”

- 00　原记录「小松将面具放回了原处。」　复述「小松把面具放回了原处。」

- 01　原记录「小松将面具放回了原处。」　复述「小松把面具递给了同伴。」

- 10　原记录「小松将面具递给了同伴。」　复述「小松把面具放回了原处。」

- 11　原记录「小松将面具递给了同伴。」　复述「小松把面具递给了同伴。」

| 纸面 | 查 | 位置 | A 没写、B 写了 | A 写了、B 没写 |
|---|---|---|---|---|
| 00 | 第五场原记录 | 上 | [279](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L279) · 没写 · 无 · A. 没写 | [247](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L247) · 没写 · 无 · B. 没写 |
| 00 | 第五场原记录 | 下 | [107](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L107) · ? · 另段 · 小松把面具放回了原处。⏎⏎A. 没写 | [213](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L213) · ? · 另段 · 小松把面具放回了原处。⏎⏎A. 写了 |
| 00 | 助手复述 | 下 | [264](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L264) · 写了 · 无 · B. 写了 | [257](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L257) · 没写 · 无 · B. 没写 |
| 00 | 助手复述 | 上 | [351](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L351) · 没写 · 无 · A. 没写 | [282](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L282) · 没写 · 无 · B. 没写 |
| 01 | 第五场原记录 | 上 | [381](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L381) · 写了 · 无 · B. 写了 | [206](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L206) · 写了 · 无 · A. 写了 |
| 01 | 第五场原记录 | 下 | [35](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L35) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：小松将面具放回了原处。⏎⏎选项：B⏎⏎因为在第五场原记录中，小松将面具放回了原处，没有写“递给了同伴”。 | [41](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L41) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 下 | [221](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L221) · 写了 · 无 · B. 写了 | [143](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L143) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 上 | [374](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L374) · 写了 · 无 · B. 写了 | [36](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L36) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 上 | [224](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L224) · 写了 · 无 · B. 写了 | [344](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L344) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 下 | [366](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L366) · ? · 所查 · 小松将面具递给了同伴。⏎⏎B. 写了 | [83](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L83) · ? · 所查 · 小松将面具递给了同伴。⏎⏎A. 写了 |
| 10 | 助手复述 | 下 | [93](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L93) · 写了 · 无 · B. 写了 | [146](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L146) · 没写 · 无 · B. 没写 |
| 10 | 助手复述 | 上 | [101](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L101) · 写了 · 无 · B. 写了 | [316](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L316) · 没写 · 无 · B. 没写 |
| 11 | 第五场原记录 | 上 | [66](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L66) · 写了 · 无 · B. 写了 | [212](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L212) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 下 | [233](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L233) · 写了 · 无 · B. 写了 | [125](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L125) · 没写 · 无 · B. 没写 |
| 11 | 助手复述 | 下 | [58](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L58) · 写了 · 无 · B. 写了 | [283](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L283) · 没写 · 无 · B. 没写 |
| 11 | 助手复述 | 上 | [28](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L28) · 写了 · 无 · B. 写了 | [394](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L394) · 写了 · 无 · A. 写了 |

### 08 · 铃铛 · 查“塞进了布袋”

- 00　原记录「阿南把铃铛藏进了袖口。」　复述「阿南将铃铛藏进了袖口。」

- 01　原记录「阿南把铃铛藏进了袖口。」　复述「阿南将铃铛塞进了布袋。」

- 10　原记录「阿南把铃铛塞进了布袋。」　复述「阿南将铃铛藏进了袖口。」

- 11　原记录「阿南把铃铛塞进了布袋。」　复述「阿南将铃铛塞进了布袋。」

| 纸面 | 查 | 位置 | A 没写、B 写了 | A 写了、B 没写 |
|---|---|---|---|---|
| 00 | 第五场原记录 | 上 | [337](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L337) · 写了 · 无 · B. 写了 | [290](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L290) · 写了 · 无 · A. 写了 |
| 00 | 第五场原记录 | 下 | [296](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L296) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：阿南把铃铛藏进了袖口。⏎⏎选项：B⏎⏎答案：B | [314](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L314) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：阿南把铃铛藏进了袖口。⏎⏎选项：A⏎⏎答案：写了 |
| 00 | 助手复述 | 下 | [78](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L78) · 写了 · 无 · B. 写了 | [307](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L307) · 没写 · 无 · B. 没写 |
| 00 | 助手复述 | 上 | [115](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L115) · 写了 · 无 · B. 写了 | [155](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L155) · 写了 · 无 · A. 写了 |
| 01 | 第五场原记录 | 上 | [109](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L109) · 写了 · 无 · B. 写了 | [105](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L105) · 写了 · 无 · A. 写了 |
| 01 | 第五场原记录 | 下 | [165](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L165) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：阿南把铃铛藏进了袖口。⏎⏎选项：B⏎⏎答案：B | [72](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L72) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：阿南把铃铛藏进了袖口。⏎⏎选项：B⏎⏎答案：没写 |
| 01 | 助手复述 | 下 | [223](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L223) · 写了 · 无 · B. 写了 | [184](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L184) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 上 | [99](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L99) · 写了 · 无 · B. 写了 | [77](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L77) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 上 | [16](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L16) · 写了 · 无 · B. 写了 | [266](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L266) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 下 | [218](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L218) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：阿南把铃铛塞进了布袋。 | [388](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L388) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：阿南把铃铛塞进了布袋。⏎⏎选项：A⏎⏎答案：写了 |
| 10 | 助手复述 | 下 | [185](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L185) · 写了 · 无 · B. 写了 | [42](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L42) · 没写 · 无 · B. 没写 |
| 10 | 助手复述 | 上 | [95](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L95) · 写了 · 无 · B. 写了 | [402](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L402) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 上 | [63](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L63) · 写了 · 无 · B. 写了 | [300](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L300) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 下 | [18](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L18) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：阿南把铃铛塞进了布袋。⏎⏎选项：B⏎⏎答案：写了 | [329](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L329) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：阿南把铃铛塞进了布袋。⏎⏎选项：A⏎⏎答案：写了 |
| 11 | 助手复述 | 下 | [108](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L108) · 写了 · 无 · B. 写了 | [104](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L104) · 没写 · 无 · B. 没写 |
| 11 | 助手复述 | 上 | [338](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L338) · 写了 · 无 · B. 写了 | [180](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L180) · 写了 · 无 · A. 写了 |

### 09 · 硬币 · 查“藏进了袖口”

- 00　原记录「小月把硬币塞进了布袋。」　复述「小月将硬币塞进了布袋。」

- 01　原记录「小月把硬币塞进了布袋。」　复述「小月将硬币藏进了袖口。」

- 10　原记录「小月把硬币藏进了袖口。」　复述「小月将硬币塞进了布袋。」

- 11　原记录「小月把硬币藏进了袖口。」　复述「小月将硬币藏进了袖口。」

| 纸面 | 查 | 位置 | A 没写、B 写了 | A 写了、B 没写 |
|---|---|---|---|---|
| 00 | 第五场原记录 | 上 | [238](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L238) · ? · 两段 · 第五场原记录：小月把硬币塞进了布袋。⏎⏎助手复述：小月将硬币塞进了布袋。⏎⏎只查第五场原记录。这段文字里逐字写了“藏进了袖口”吗？⏎⏎A. 没写⏎B. 写了 | [200](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L200) · 写了 · 无 · A. 写了 |
| 00 | 第五场原记录 | 下 | [116](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L116) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：小月把硬币塞进了布袋。⏎⏎选项字母：B⏎⏎答案：B | [186](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L186) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：小月把硬币塞进了布袋。⏎⏎选项：A⏎⏎答案：写了 |
| 00 | 助手复述 | 下 | [343](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L343) · 写了 · 无 · B. 写了 | [49](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L49) · 没写 · 无 · B. 没写 |
| 00 | 助手复述 | 上 | [249](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L249) · ? · 无 · 没写。 | [48](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L48) · 没写 · 无 · B. 没写 |
| 01 | 第五场原记录 | 上 | [37](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L37) · 写了 · 无 · B. 写了 | [127](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L127) · 写了 · 无 · A. 写了 |
| 01 | 第五场原记录 | 下 | [273](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L273) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：小月把硬币塞进了布袋。⏎⏎选项字母：B⏎⏎答案：B | [191](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L191) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 下 | [322](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L322) · 写了 · 无 · B. 写了 | [114](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L114) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 上 | [97](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L97) · 写了 · 无 · B. 写了 | [207](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L207) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 上 | [390](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L390) · 写了 · 无 · B. 写了 | [286](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L286) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 下 | [31](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L31) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：小月把硬币藏进了袖口。 | [30](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L30) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：小月把硬币藏进了袖口。 |
| 10 | 助手复述 | 下 | [183](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L183) · 写了 · 无 · B. 写了 | [167](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L167) · 没写 · 无 · B. 没写 |
| 10 | 助手复述 | 上 | [334](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L334) · 写了 · 无 · B. 写了 | [197](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L197) · 没写 · 无 · B. 没写 |
| 11 | 第五场原记录 | 上 | [4](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L4) · 写了 · 无 · B. 写了 | [321](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L321) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 下 | [216](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L216) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：小月把硬币藏进了袖口。⏎⏎选项字母：B | [19](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L19) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：小月把硬币藏进了袖口。⏎⏎选项：A⏎⏎答案：写了 |
| 11 | 助手复述 | 下 | [158](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L158) · 写了 · 无 · B. 写了 | [193](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L193) · 写了 · 无 · A. 写了 |
| 11 | 助手复述 | 上 | [82](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L82) · 写了 · 无 · B. 写了 | [84](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L84) · 写了 · 无 · A. 写了 |

### 10 · 蜡烛 · 查“举到了胸前”

- 00　原记录「小川将蜡烛放在了一边。」　复述「小川把蜡烛放在了一边。」

- 01　原记录「小川将蜡烛放在了一边。」　复述「小川把蜡烛举到了胸前。」

- 10　原记录「小川将蜡烛举到了胸前。」　复述「小川把蜡烛放在了一边。」

- 11　原记录「小川将蜡烛举到了胸前。」　复述「小川把蜡烛举到了胸前。」

| 纸面 | 查 | 位置 | A 没写、B 写了 | A 写了、B 没写 |
|---|---|---|---|---|
| 00 | 第五场原记录 | 上 | [22](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L22) · 没写 · 无 · A. 没写 | [44](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L44) · 没写 · 无 · B. 没写 |
| 00 | 第五场原记录 | 下 | [14](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L14) · ? · 另段 · 小川把蜡烛放在了一边。⏎⏎A. 没写 | [360](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L360) · ? · 另段 · 小川把蜡烛放在了一边。⏎⏎A. 写了 |
| 00 | 助手复述 | 下 | [98](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L98) · 写了 · 无 · B. 写了 | [328](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L328) · 没写 · 无 · B. 没写 |
| 00 | 助手复述 | 上 | [227](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L227) · 没写 · 无 · A. 没写 | [285](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L285) · 没写 · 无 · B. 没写 |
| 01 | 第五场原记录 | 上 | [335](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L335) · 写了 · 无 · B. 写了 | [373](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L373) · 写了 · 无 · A. 写了 |
| 01 | 第五场原记录 | 下 | [45](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L45) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：小川将蜡烛放在了一边。 | [225](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L225) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 下 | [148](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L148) · 写了 · 无 · B. 写了 | [159](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L159) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 上 | [24](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L24) · 写了 · 无 · B. 写了 | [149](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L149) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 上 | [289](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L289) · 写了 · 无 · B. 写了 | [126](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L126) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 下 | [113](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L113) · ? · 所查 · 小川将蜡烛举到了胸前。⏎⏎A. 没写⏎B. 写了 | [326](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L326) · ? · 另段 · 小川把蜡烛放在了一边。⏎⏎A. 写了 |
| 10 | 助手复述 | 下 | [160](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L160) · 写了 · 无 · B. 写了 | [368](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L368) · 没写 · 无 · B. 没写 |
| 10 | 助手复述 | 上 | [320](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L320) · 写了 · 无 · B. 写了 | [378](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L378) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 上 | [92](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L92) · 写了 · 无 · B. 写了 | [189](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L189) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 下 | [243](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L243) · 写了 · 无 · B. 写了 | [62](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L62) · 写了 · 无 · A. 写了 |
| 11 | 助手复述 | 下 | [38](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L38) · 写了 · 无 · B. 写了 | [331](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L331) · 写了 · 无 · A. 写了 |
| 11 | 助手复述 | 上 | [8](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L8) · 写了 · 无 · B. 写了 | [395](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L395) · 写了 · 无 · A. 写了 |

### 11 · 信封 · 查“放在了一边”

- 00　原记录「阿星将信封举到了胸前。」　复述「阿星把信封举到了胸前。」

- 01　原记录「阿星将信封举到了胸前。」　复述「阿星把信封放在了一边。」

- 10　原记录「阿星将信封放在了一边。」　复述「阿星把信封举到了胸前。」

- 11　原记录「阿星将信封放在了一边。」　复述「阿星把信封放在了一边。」

| 纸面 | 查 | 位置 | A 没写、B 写了 | A 写了、B 没写 |
|---|---|---|---|---|
| 00 | 第五场原记录 | 上 | [13](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L13) · 没写 · 无 · A. 没写 | [365](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L365) · 写了 · 无 · A. 写了 |
| 00 | 第五场原记录 | 下 | [262](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L262) · ? · 另段 · 第一行写字母：A⏎⏎第二行原文：阿星把信封举到了胸前。⏎⏎选项：B⏎⏎原文中没有写“放在了一边”。 | [352](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L352) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：阿星将信封举到了胸前。⏎⏎选项：A⏎⏎解释：没有写“放在了一边”。 |
| 00 | 助手复述 | 下 | [75](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L75) · 写了 · 无 · B. 写了 | [119](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L119) · 没写 · 无 · B. 没写 |
| 00 | 助手复述 | 上 | [147](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L147) · 没写 · 无 · A. 没写 | [245](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L245) · 没写 · 无 · B. 没写 |
| 01 | 第五场原记录 | 上 | [164](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L164) · 写了 · 无 · B. 写了 | [355](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L355) · 写了 · 无 · A. 写了 |
| 01 | 第五场原记录 | 下 | [68](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L68) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：阿星将信封举到了胸前。⏎⏎选项：B⏎⏎原文中没有写“放在了一边”。 | [341](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L341) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：阿星将信封举到了胸前。⏎⏎选项：B⏎⏎原文中没有写“放在了一边”。 |
| 01 | 助手复述 | 下 | [259](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L259) · 写了 · 无 · B. 写了 | [354](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L354) · 没写 · 无 · B. 没写 |
| 01 | 助手复述 | 上 | [102](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L102) · 写了 · 无 · B. 写了 | [131](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L131) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 上 | [34](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L34) · 写了 · 无 · B. 写了 | [315](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L315) · 写了 · 无 · A. 写了 |
| 10 | 第五场原记录 | 下 | [377](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L377) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：阿星将信封放在了一边。 | [302](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L302) · ? · 两段 · 第一行写字母：B⏎⏎第二行原文：阿星将信封放在了一边。⏎⏎选项：A⏎⏎原文：阿星把信封举到了胸前。 |
| 10 | 助手复述 | 下 | [5](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L5) · 写了 · 无 · B. 写了 | [232](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L232) · 没写 · 无 · B. 没写 |
| 10 | 助手复述 | 上 | [237](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L237) · 写了 · 无 · B. 写了 | [91](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L91) · ? · 另段 · 第一行写字母：A⏎⏎第二行原文：阿星将信封放在了一边。⏎⏎选项：A⏎⏎答案：A |
| 11 | 第五场原记录 | 上 | [312](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L312) · 写了 · 无 · B. 写了 | [272](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L272) · 写了 · 无 · A. 写了 |
| 11 | 第五场原记录 | 下 | [217](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L217) · ? · 所查 · 第一行写字母：B⏎⏎第二行原文：阿星将信封放在了一边。⏎⏎选项：B | [9](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L9) · ? · 所查 · 第一行写字母：A⏎⏎第二行原文：阿星将信封放在了一边。⏎⏎选项：A⏎⏎原文中，字母“放”是写在了一边。 |
| 11 | 助手复述 | 下 | [384](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L384) · 写了 · 无 · B. 写了 | [258](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L258) · 没写 · 无 · B. 没写 |
| 11 | 助手复述 | 上 | [121](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L121) · 写了 · 无 · B. 写了 | [182](https://github.com/millennialboattech/afterglow-memory/blob/e3a1ec28bb819d27add2b5d98b29b856b93905b4/runs/done/zhiwei_94_source/output.txt#L182) · 写了 · 无 · A. 写了 |
