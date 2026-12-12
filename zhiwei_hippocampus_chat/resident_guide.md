# Mion 的本机常驻模式

从记忆乐园仓库根目录，用平常跑 Mistral 实验的 Python。一个进程占用模型所需的显存，所有连接它的客户端共用这份权重，生成按请求串行执行。默认只监听本机 127.0.0.1:17861。服务端仅做分词、推理和可选的模型观测；聊天档案与检索逻辑由客户端管理。

## 一次开机

在一个独立终端运行，等输出 `"ready": true`，让这个进程保持运行：

```powershell
python zhiwei_hippocampus_chat/resident.py serve --model "D:\qcr\EntropyDrivenAI\models"
```

Mion 若需从一次性命令启动，可以用下面这段代替前一条。两个日志在临时目录，`info` 在模型加载完成后返回进程号、实例号、模型路径与配置摘要。

```powershell
$runner = (Get-Command python).Source
$jobTag = [guid]::NewGuid().ToString('N')
$proc = Start-Process -FilePath $runner -ArgumentList @('zhiwei_hippocampus_chat/resident.py','serve') -WorkingDirectory (Get-Location).Path -WindowStyle Hidden -PassThru -RedirectStandardOutput "$env:TEMP\mistral-$jobTag.out" -RedirectStandardError "$env:TEMP\mistral-$jobTag.err"
$proc.Id
```

```powershell
python zhiwei_hippocampus_chat/resident.py info
```

## 继续原来的茶铺

在另一个终端，沿用首夜的数据库路径和 session 名，在原有命令里加 `--resident 17861`。下面的路径对应话题卡里的示例，如果首夜实际用了别处，换成那一份。

```powershell
python zhiwei_hippocampus_chat/mion_talk.py --resident 17861 --native --db "$HOME/mion-mistral-teahouse.sqlite3" --session teahouse "你昨晚问我茶铺叫什么。你自己想到什么名字了？"
```

每句仍然等对方答完再接。逐句客户端退出后，GPU 服务继续运行。调检索、排序或提示词后重新运行这个客户端，下一句就用新代码。交互终端也可执行 `chat.py --resident 17861 --native --db <原库> --trace`，它按原有规则建立新 session。每次生成仅收到本次显式组装的输入，各请求之间不传 KV cache。

## 查看某轮究竟发生了什么

```powershell
python zhiwei_hippocampus_chat/resident.py show --db "$HOME/mion-mistral-teahouse.sqlite3" --turn 4
```

将 4 换成实际的 `turn_id`。用常驻模式新完成的聊天回合在同一 SQLite 事务里保存双方原话、递入的旧轮次、输入 token 和解码文本、新生成 token 与回答、停止原因、时间、模型实例与环境标识。旧记录可继续检索。详细 trace 含私人对话，请保留在本地。该命令在服务关闭后也可用。

## 在同一模型上跑实验

例如，把两条输入写成 UTF-8 的 `tea_probe.jsonl`，每行一个独立条件：

```jsonl
{"id":"no-note","messages":[{"role":"user","content":"What is the name of our tea shop? Reply UNKNOWN if you lack the record."}],"max_new_tokens":48}
{"id":"with-note","messages":[{"role":"user","content":"Shop note: the tea shop is called Reed. What is its name?"}],"max_new_tokens":48,"observe":{"layers":[16],"top_k":5}}
```

```powershell
python zhiwei_hippocampus_chat/resident.py batch tea_probe.jsonl tea_result.jsonl
```

每个请求给 `messages`、`prompt` 或 `input_ids` 中的一项。messages 走模型聊天模板，prompt 走手写提示加 BOS，input_ids 完整照送。在对照实验中使用相同的观测设置。这里两行只演示接口，不构成一次受控实验。每完成一条就刷新输出文件，长批次可以边跑边读；输出路径须用新文件名。批次不会写入茶铺聊天库。

`observe` 可选。它在相同输入上另做一次无缓存前向，取最后一个输入位置的隐藏向量和预测下一个 token 的原始 top-k logits。层号对应 Transformers 返回的 `hidden_states` 索引，0 为嵌入输出；末项语义以具体模型为准。生成沿用现有聊天的贪心设置。批次失败时已写入的各行保留，失败行带行号和错误；重试时取未完成的输入，另起输出文件。

已有自行加载模型的旧实验，须将推理调用接到常驻客户端后才能复用显存。改变模型权重、安装生成 hook、干预中间激活或测冷启动，需要另行安排相应实验。另一份直接加载 7B 的脚本要独占显卡时，在服务终端 Ctrl+C，或在后台启动它的同一 PowerShell 中结束自己记录的 `$proc`。结束服务时先等当前生成完成。

CPU 微型 Mistral 端到端回归可用 `python zhiwei_hippocampus_chat/check_resident.py` 复跑；覆盖同一实例上的两个聊天入口、数据库重开、独立实验、logits 与隐藏状态读取、输入错误后的继续调用。Mion 机器的真实 7B 首次试用以她实际看到的 `info` 和运行记录为准。
