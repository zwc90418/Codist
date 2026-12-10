# 派工通道规则（督导须知）

## 0. codex 供应商：官方账号登录（2026-12-03 起）

操作员换掉了自定义供应商，codex 改用**官方账号登录**。影响三处：

| 位置 | 旧 | 新 |
|---|---|---|
| `$env:CODEX_HOME` | — | `F:\_df_agent_home\codex`（`auth.json` 官方登录；`config.toml` 里**没有** `[model_providers.custom]`） |
| `.codist/agents.json` 的 codex 组 | `"provider": "custom"` | **`"provider": "openai"`**（`channel_adapter` 会拼 `-c model_provider="openai"`，写 `custom` 现在必然失败） |
| 手写 `codex exec` 命令 | 偶尔带 `-c model_provider=...` | **不要带**，走 `config.toml` 默认（官方） |

模型清单来自官方 `models_cache.json`（11 个，均可 `low/medium/high/xhigh/max`，多数还有 `ultra`）：
`gpt-6.2-sol`、`gpt-6.2-astra`、`gpt-6.1-terra`、`gpt-6.1-sol`、`gpt-6-astra`、`gpt-6-sol`、`gpt-6-luna`、
`gpt-5.6-sol`、`gpt-5.6-terra`、`gpt-5.6-luna`、`gpt-reserve`、`codex-auto-review`。

**连通性判据（2026-12-03 实测通过）**：

```powershell
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
'Reply with exactly: PROVIDER_OK. Do not use tools.' | cmd /c codex exec --skip-git-repo-check --ephemeral `
  --model gpt-6.1-terra -c 'model_provider="openai"' -c 'model_reasoning_effort="low"' `
  --sandbox read-only --cd F:\codist -
# → PROVIDER_OK（exit 0；首次会 WebSocket 回退 HTTPS，可能等 1–2 分钟，属正常）
```

判据：**模型名不认识**先看 `models_cache.json` 有没有这个 slug；**连不上**先看是不是还在传 `model_provider="custom"`。

## 1. 梯子（唯一权威：`.codist/agents.json`）

| 角色 | 首选（priority 1） | 次选（priority 2） |
|---|---|---|
| 全部施工 worker（requirements/arch/management/code） | `custom-cli` / Codex `gpt-6.2-sol`（`effort=xhigh`，danger-full-access） | `agy` / `gemini-4-neon-xhigh`（语义为 Neon + xhigh effort） |
| 全部评审 | `codex` / `gpt-6.2-astra`（`effort=xhigh`，只读） | `codex` / `gpt-6.2-sol`（`effort=xhigh`，只读） |
| 独立调查 | 按当次操作员专项指定；未另行指定时沿用当前 worker 梯子并强制只读 | 不静默换道；通道故障须记录并按督导篇降级 |

- 2026-12-11 最新优先级覆盖 2026-12-09 旧梯子。操作员明确 `xhigh`/`extra high` 都是思考强度；agy CLI 将 Neon 的 xhigh 档位编码为 `gemini-4-neon-xhigh`，且拒绝再传冗余 `--effort`。`channel_adapter` 已在模型 slug 已含相同 effort 时省略该参数。
- 2026-12-11 真实探针：配置内 worker p1 返回 `CHANNEL_OK`，worker p2 返回 `CHANNEL_OK`；review p1/p2 在要求标准回执后分别返回 `REVIEW_CHANNEL_OK`。直接模型探针另返回 `CODEX_SOL_XHIGH_OK`、`CODEX_ASTRA_XHIGH_OK`、`AGY_NEON_XHIGH_OK`。
- 任意任务同一问题两轮不收敛，停止原样补丁并转只读独立调查；督导综合全局证据后裁决再派工。T01 历史上已多次触发该规则，后续不得把旧调查结论当命令直接叠补丁。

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

## 3. codex 通道的沙箱：`workspace-write` 跑不了测试套件（2026-12-03 探针纠正）

**旧结论（错）**：以为沙箱拒绝 `os.link`/`os.replace`。**实测不是。**

`.tmp/probe_sandbox.py` 与 `.tmp/probe2.py` 在真实 shell 与沙箱内各跑一遍，结论：

| 操作 | 真实 shell | `-s workspace-write` |
|---|---|---|
| 工作区内写文件 / `os.link` / `os.replace` / `pathlib.rename` | PASS | **PASS** |
| 工作区内 `mkdir` + `rmtree` | PASS | PASS |
| **`tempfile.mkdtemp()` 造出的目录**：写文件 / `os.rmdir` / `os.chmod` / `TemporaryDirectory` 清理 | PASS | **全 FAIL**（`Errno 13`、`WinError 5`） |
| 写 `%USERPROFILE%` | PASS | FAIL（预期边界） |
| `os.symlink` | FAIL（`WinError 1314`，需特权） | FAIL（同因，与沙箱无关） |

后果：**凡用 `TemporaryDirectory` 的测试在沙箱内成片报错**——`test_m6_review` 66 项跑出 **90 errors**、2 秒结束，
看起来像“一堆真失败”，其实一条业务断言都没跑到（R44 因此误报 `blocked`，白丢一轮）。

**处置（施工轮）**：worker 一律 `-s danger-full-access` 跑。同机实测 `test_m6_review` → **66 项 OK**。

```powershell
Get-Content -Raw <prompt.md> | cmd /c codex exec --skip-git-repo-check -m gpt-6.2-sol `
  -c 'model_reasoning_effort="xhigh"' -s danger-full-access -C F:\codist -o <out>.md -
```

- 评审保持 `-s read-only`（只读，不受影响）。
- `TEMP`/`TMP` 指进工作区**不再是必需**（那只挡系统 TEMP 那一层；full-access 下系统 TEMP 可用），保留也无害。
- 代价：worker 可写工作区外。兜底三件套 = 提示词写集白名单 + 督导 `git diff` 复核 + 督导真实 shell 复跑收口判据。
- **不要**再拿沙箱内的套件结果当判据；但仍要防“worker 报绿其实没跑到”——看 `Ran N tests` 的行数与耗时是否合理。
