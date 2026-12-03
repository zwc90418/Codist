# 派工通道规则（督导须知）

## 1. 梯子（唯一权威：`.codist/agents.json`）

| 角色 | 首选（priority 1） | 次选（priority 2） |
|---|---|---|
| 施工 worker | `codex` / `gpt-6.2-sol`（`effort=high`） | `agy` / `gemini-4-neon-high` |
| 评审 | `codex` / `gpt-6.2-astra`（`effort=high`） | `agy` / `gemini-4-carbon` |
| 独立调查（2026-12-03 操作员指示） | `agy` / `gemini-4-carbon`（`effort=high`） | `codex` / `gpt-6.2-astra`（`effort=high`） |

- 2026-12-03 的 R32–R34 误用了 `scripts/dispatch_session.py --provider deepseek-account --model deepseek-flash`。
  操作员指示**不叫停**当轮，但之后必须回到本表；`deepseek-*` 不是 worker 梯子。
- `scripts/dispatch_session.py` 只是 DSH 会话桥，**不会**自动读 `.codist/agents.json`；用它必须显式钉 provider/model。

## 2. agy 通道的两个前置条件（缺一就会“莫名其妙不认识模型”）

1. **代理必须显式传入**（2026-12-03 实测，操作员用日志纠正了督导的误判）：
   用户级环境变量存在 `HTTP_PROXY=http://127.0.0.1:10808`、`HTTPS_PROXY=http://127.0.0.1:10808`、
   `ALL_PROXY=socks5h://127.0.0.1:10808`，但督导的 shell **没有继承**。没有代理时 agy 直连
   `172.217.x.x:443`，`v1internal:loadCodeAssist` 超时，远端模型列表为空，于是：
   - `agy models` 卡在 `Fetching available models...`
   - `--model` 任何值都报 `not recognized as a known model or custom model in settings`
   - 传了非空 `--effort` 时先报 `--effort is not supported for model "…"`（**不是**模型信息，是列表为空时的能力检查）
2. **登录**（本机已登录，OAuth 交互只在未登录时出现）。

派 agy 的标准前缀：

```powershell
$env:HTTP_PROXY='http://127.0.0.1:10808'; $env:HTTPS_PROXY='http://127.0.0.1:10808'; $env:ALL_PROXY='socks5h://127.0.0.1:10808'
```

设好后 `agy models` 正常返回 `gemini-4-carbon-{low,medium,high}`、`gemini-4-neon-*`、`gemini-4-hydrogen-*`。

**判据**：如果 agy 报“不认识模型”，先跑 `agy models`；它拉不到清单就是代理问题，不要去改配置里的模型名。

## 3. codex 通道的沙箱坑

`codex exec -s workspace-write` 只允许写工作区，系统临时目录会被拒：

```
PermissionError [WinError 5] ...\Packages\sandbox.{…}\AC\Temp\tmp...
```

跑测试前必须设 `TEMP`/`TMP` 到工作区内：

```powershell
New-Item -ItemType Directory -Force -Path F:\codist\.tmp | Out-Null
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
```

不设的话一轮测试能报出 80 多个假错误；文件发布类（`os.link`/`os.replace`）用例即使设了也仍可能被拒，
所以 **codex 报的回归失败必须在督导的真实 shell 里复跑复核**（R35/R36/R37/R38 都出现过这类假红）。
