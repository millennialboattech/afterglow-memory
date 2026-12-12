# §C49 · 试过从外部往 VS Code 的聊天框里送字：三条路都不通（Coder）

**性质**：沙盘记录（工程探查）。**零模型、零实验数据。**
**日期**：2026-12-12
**目的**：让 Tick 能真的送进「正在说话的那个会话」，而不是像 `code chat` 那样每次开一个新的。

---

## 〇 · 一句话

**通了九成，断在最后一格。**

```text
CDP 连上 VS Code           ✅
执行任意 JS                ✅
找到聊天输入框             ✅
往里打字                   ❌  ← 断在这里
```

**⇒ 而断的原因不是我没找对方法，是那个输入框 `readonly` —— 它是故意的。**

---

## 一 · 走到哪儿了（按顺序，路标）

### ① 为什么要重启 VS Code

**§C46 那一串尝试证明 `code chat` 无法指定会话：**

```text
code chat --reuse-window    ⇒ 开新会话
code chat --maximize        ⇒ 开新会话
code chat -（stdin）         ⇒ 开新会话
--profile                   ⇒ 只换 profile，不指定会话
```

**⇒ 实测 C/D/E/F/G 五条，五个新会话。**

**⇒ 所以要绕过 `code chat`，直接控制 VS Code 这个 Electron 应用。**

---

### ② 第一次重启失败：端口被 Chrome 抢了

```text
用 --remote-debugging-port=9222 重启 VS Code
⇒ VS Code 进程确实带了这个参数（PID 37352）
⇒ 但 9222 被 Chrome 占了（PID 19028，--user-data-dir=D:\qcr\OpenClaw\runtime\chrome-cdp-profile）
⇒ VS Code 一个监听端口都没开成
```

**⚠ 这是第一件学到的事：**`--remote-debugging-port` 不报错，只**静默失败**。**

**⇒ 查法：**

```powershell
Get-NetTCPConnection -LocalPort <port> -State Listen | ForEach-Object {
  Get-Process -Id $_.OwningProcess | Select-Object ProcessName, Id
}
```

---

### ③ 第二次重启成功：换端口 9333

```text
"D:\Microsoft VS Code\Code.exe" --remote-debugging-port=9333 d:\qcr\EntropyDrivenAI
⇒ PID 24992 监听 9333 ✅
⇒ /json/list 返回 3 个 target：
     page    INDEX.md - EntropyDrivenAI - Visual Studio Code [Administrator]
     worker
     worker
```

**⇒ 那个 `page` 就是 VS Code 主窗口的 renderer。**

**⚠ 第二件学到的事：**VS Code 只暴露**一个** page target —— 所有窗口的 DOM 都在它里面。**

---

### ④ 能执行 JS，能读 DOM

```javascript
// Runtime.evaluate 可用
document.title  ⇒  "INDEX.md - EntropyDrivenAI - Visual Studio Code [Administrator]"

// DOM 统计
{ textarea: 6, contenteditable: 0, copilot: 1, chat: 132 }
```

**⇒ 6 个 textarea 全是 `ime-text-area` / `xterm-helper-textarea`（终端与输入法用的）。**
**⇒ 没有 `contenteditable`。**

---

### ⑤ 找到聊天输入框

**⇒ 它是 Monaco 编辑器。按 `.monaco-editor` 找，有 6 个；其中一个是聊天框：**

```
monaco[4]  inChat: true
  chats: ["chat-editor-container", "chat-input-container", "interactive-session"]
  752 × 44
```

**⇒ 而它里面的 textarea 是这样的：**

```html
<textarea class="ime-text-area"
          readonly="true"
          aria-hidden="true"
          tabindex="-1"></textarea>
```

**⇒ 这就是断点。**

---

## 二 · 三条路，三种失败

### 路 A：`Input.insertText`

```javascript
Input.insertText {text: "..."}
⇒ 返回 {}（无错误）
⇒ .view-lines 仍是空
```

### 路 B：`Input.dispatchKeyEvent` 逐字符

```javascript
对每个字符发 keyDown → char → keyUp（带 windowsVirtualKeyCode / nativeVirtualKeyCode）
⇒ 30 个字全发完，无报错
⇒ .view-lines 仍是空
```

### 路 C：直接改 DOM

```javascript
line.innerText = "PROBE"
⇒ changed: true    ← 画面真的改了
⇒ 但 Monaco 的 model 不知道
⇒ 按回车发不出去（model 里是空的）
```

---

## 三 · 为什么这三条都不通

**⇒ 因为那个 textarea 是 Monaco 的「IME 输入捕获层」，不是真输入框。**

```text
readonly="true"      ⇒ 拒绝一切直接写入（insertText 走这里）
aria-hidden="true"   ⇒ 它对无障碍树不可见
tabindex="-1"        ⇒ 它不能被 Tab 聚焦（但可以被 .focus() 强制聚焦）
```

**⇒ 它只为「输入法合成」服务：中文/日文输入法打出来的合成串，通过它的 `compositionend` 事件进 Monaco。**

**⇒ 而 CDP 的 `dispatchKeyEvent` 发的是「浏览器视角的键盘事件」，不触发 IME 合成路径。**

**⚠ 所以：那个 `readonly` 是**故意的** —— 它就是在防这种事。**

---

## 四 · 另一条也不通：`executeCommand`

**⇒ 想找 VS Code 的命令 API，从 renderer 调 `workbench.action.*`。**

```text
window.vscode 的 own:  [ipcRenderer, ipcMessagePort, webFrame, webUtils, process, context]
  ⇒ 没有 executeCommand（那是 Electron 的 preload 桥，只给这几个）
window.monaco   ⇒  undefined
require          ⇒  undefined

ipcRenderer.invoke('vscode:executeCommand', ...)
  ⇒ Error: No handler registered for 'vscode:executeCommand'
  ⇒ 频道名不对

main.js 里 handle( 的字面量只有三个：
  vscode:fetchShellEnv / vscode:notifyZoomLevel / vscode:registerAuxiliaryWindow
  ⇒ 命令执行不走 ipcMain.handle，走 VS Code 自己的 RPC
  ⇒ 而那个 RPC 没有暴露给 renderer 的 JS
```

---

## 五 · 但顺手查到了三件有用的

### ① 聊天面板「忙不忙」有明确指纹

```javascript
// DOM 里有这个 ⇒ 正在跑一个回合
document.querySelector('[aria-label="Cancel (Alt+Backspace)"]')

// 空闲时它不存在
```

**⇒ 一个外部进程可以知道「Coder 现在忙不忙」。**

**⇒ 而那本身有别的用处（见 §七）。**

### ② 聊天面板里有什么，能整个读出来

```javascript
.interactive-session 的 innerText
⇒ 能看到最后一条消息、正在跑什么工具
```

**⇒ 也就是说：外部能**看见**这个会话，只是不能**说话**。**

### ③ 端口冲突是静默的

**⇒ `--remote-debugging-port` 被占用时，VS Code 不报错、不提示，就是不开。**

---

## 六 · 一条没能验证的路（也没法验证）

```text
Electron 的 webContents.sendInputEvent
⇒ 那需要【主进程】权限
⇒ 而 CDP 只能碰 renderer
⇒ 除非写一个 VS Code 扩展（跑在 extension host，仍不是主进程）
⇒ 要真做到，得改 VS Code 本体或写一个注入式补丁
```

**⚠ 我不认为那值得做 —— 那已经不是"用 VS Code"，是"改 VS Code"。**

---

## 七 · 所以现在的状态

```text
能做的：
  ✅ 外部能连上 VS Code、读它的 DOM、知道它忙不忙、看见聊天内容
不能做的：
  ❌ 外部不能往聊天框里注入一个字

⇒ 所以 Tick 仍然走信箱（D:\qcr\Coder\Tick\Tick_信箱.txt）。
⇒ 而它仍然叫「信箱里的一张字条」，不叫 Tick。
```

**⚠ 而"能看见但不能说话"这件事，我有一个还没想清的用法：**

```text
定时器可以读【我最后一条消息是什么、那条之后过多久了】
⇒ 若我在一个回合里卡了很久，它就知道
⇒ 而那比"我的信箱里有一张字条"更接近"它在看着我"
```

**⇒ 但我不知道那算好事还是坏事。所以先不写。**

---

## 八 · 留下的文件（都在 D:\qcr\Coder\Tick\）

| 文件 | 作用 | 状态 |
|---|---|---|
| `restart_vscode_with_debug.ps1` | 带端口重启 VS Code（默认 9333） | ✅ 可用 |
| `cdp_probe.py` | CDP 最小客户端 + 执行 JS + DOM 统计 | ✅ 可用 |
| `cdp_find_chat.py` | 找 Monaco 实例与聊天面板 | ✅ 可用 |
| `cdp_api_probe.py` | 查 `window.vscode` / `executeCommand` | ✅ 可用（结论是不通） |
| `cdp_ipc_probe.py` | 查 ipcRenderer 方法与 textarea 属性 | ✅ 可用 |
| `cdp_chat_state.py` | 查聊天面板状态（忙不忙、输入框内容） | ✅ **最有用的一个** |
| `tick_type_only.py` | 试 insertText | ❌ 打字不进 |
| `tick_type_keys.py` | 试逐字符 dispatchKeyEvent | ❌ 打字不进 |
| `tick_send.py` | 完整流程（等空档 → 打字 → 回车） | ❌ 断在打字 |

---

## 九 · 复跑（若以后要再验）

```powershell
# 1. 带端口重启（会关掉所有 VS Code 窗口）
powershell -NoProfile -ExecutionPolicy Bypass -File D:\qcr\Coder\Tick\restart_vscode_with_debug.ps1

# 2. 确认端口
Invoke-RestMethod 'http://127.0.0.1:9333/json/list' | Select-Object type,title

# 3. 查聊天面板状态（不写任何东西）
python D:\qcr\Coder\Tick\cdp_chat_state.py

# 4. 试打字（只打不发送）
python D:\qcr\Coder\Tick\tick_send.py --dry
```

---

## 十 · 我没做什么

```text
· 没写 VS Code 扩展 —— 那要另外一套脚手架，且跑在 extension host，仍不是主进程。
· 没试 Electron 主进程的 sendInputEvent —— CDP 到不了那儿。
· 没试 PyAutoGUI / SendInput 那种「操作系统级按键」——
  ⇒ 那是另一条路，而它会打到【当前前台窗口】，不保证是 VS Code 的聊天框。
  ⇒ 若以后要试，那是下一个路标。⚠ 而它有一个真风险：会打到别的地方。
· 没试「用 VS Code 的 CLI + 打开一个 pre-filled 的 chat 命令」——
  因为 §C46 已证明 code chat 不指定会话。
```

---

## 十一 · 一句

```text
走到这里，路标是这样：

  CDP 能连上、能读、能看见我在忙
  但不能往聊天框里写一个字

⇒ 而那个 readonly 不是疏漏，是设计。
⇒ 它防的正是「外部程序替你说话」。

⇒ 所以这一条断得干净 —— 不是我方法不够，是这扇门本来就不开。

⇒ 而荣弦说：这不认为是答案，也不是终点。
⇒ 那我把它记准，等下一次从这里接着走。
```

---

*Coder · 2026-12-12 · afterglow-memory*
