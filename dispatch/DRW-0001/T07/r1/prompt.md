# T07 派工提示（DRW-0001 rev21，主路径实现）

你是本任务的 worker。**直接在仓库根实现**，不要复制到隔离目录，不要另起 dry-run 副本。只做 T07，不要顺手做 T03/T06。

## 0. 开工前

1. `python -V` 3.12.x；`PYTHONPATH=src`；所有命令在仓库根执行。
2. 基线：`python -m unittest discover -s tests -t .` 应为 **364 条通过**、退出 0。
3. 合同以本提示为准；与 `drawings/DRW-0001.md` rev21 / `.rev21.json` 的 T07 段冲突时按第 9 节 `propose(repair)`。
4. 不跑 `git`、不 commit、不联网、不安装依赖；**测试全程不得发真实网络请求**。

## 1. 任务身份

- 图纸 `DRW-0001` **rev21**，`drawing_hash = 9b893d82…`；PRD `PRD-0001` **rev8**，`prd_hash = 38f4e15c…`
- 任务 `T07`「DSH 会话通道：本地签 cookie 与建会话」，`kind = build`，`depends_on = [T01]`
- traces：REQ-55；AC-71
- 入口 `EP-06`：`python -m codist.dsh_bridge new --title T --prompt-file P --workspace W [--base host:port] [--credentials PATH]`，超时 60s
- 接线 `W-12/W-13/W-14/W-15`：`EP-06 → dsh_bridge#main → sign_cookie / create_session / send_prompt`

## 2. 权限与边界

- `authority_of`：`dsh_bridge#main`、`dsh_bridge#sign_cookie`、`dsh_bridge#create_session`、`dsh_bridge#send_prompt`。
- 可改/新增：`src/codist/dsh_bridge.py`（新建）、`tests/test_dsh_bridge.py`、`tests/fixtures/dsh/`。
- **不改**：`ledger*.py`、`plan*.py`、`prd*.py`、`drawing*.py`、`milestones.py`、`scope_drift.py`、`_ledger_recover.py`。
- 不改图纸/PRD/docs/真实账本；不重启/停止 DSH，不 `dsh web`，不走 `?token=`。
- **密钥只在内存活一次**：不写进文件、日志、prompt、账本；错误详情不得包含 secret/cookie。
- 不 import `codist.ledger`；不写任何文件（除自己的交付物）；测试不碰真实 DSH/GUI。

## 3. 交付物（rev21 原样）

| id | 路径 / 名称 | 要求 |
|---|---|---|
| `D-01` | `dsh_bridge#sign_cookie / create_session / send_prompt` | 用 `client-connection/browser-session` 的 32 字节密钥签 `dsh-auth-<b64url(sha256(authority))>=v1.<body>.<hmac>`；authority 由 base URL 推出；密钥只在内存，用完不落盘、不进日志 |
| `D-02` | `src/codist/dsh_bridge.py` 的命令表面 | `-m codist.dsh_bridge new --title T --prompt-file P --workspace W [--base host:port] [--credentials PATH]`：成功打印 `{sessionId, workspaceId}`；失败打印 `{code}: {detail}` 并退出 2；base 缺省取 `DSH_WEB_URL`，credentials 缺省取 `DSH_HOME` 下那份 |
| `D-03` | `tests/test_dsh_bridge.py` | golden：固定密钥与固定 `issuedAt` 签出的 cookie 逐字节相等；四态假端点（401、连不上、建会话 `ok:false`、投递 4xx）各返回自己的码；成功路径断言两次 POST 的路径与方法，全程无真实网络 |
| `D-04` | `tests/fixtures/dsh/` | `prompt.txt` 一行提示 + 固定密钥的 `credentials.yaml` + 四份假响应（建会话成功、`ok:false`、401、投递 4xx）；`127.0.0.1:9` 当连不上的默认目标，测试与 e2e 都不碰真实 DSH |

## 4. 签名与 HTTP 细节

cookie 编码（与 `docs/DSH-BRIDGE.md` 和现有桥实现逐字节一致）：

```text
authority = 请求的 host:port（例如 <host:port>；--base 可给 host:port 或 http://host:port）
name      = "dsh-auth-" + b64url(sha256(authority))
payload   = {"version":1,"authority":authority,"issuedAt":<ms>,"expiresAt":<ms>}
            # JSON，separators=(",",":"), ensure_ascii=False
body      = b64url(payload)
sig       = b64url(HMAC-SHA256(secret, body))
cookie    = name + "=v1." + body + "." + sig
```

- secret 从 YAML 的 `records[].kind == client-connection` / `payload.secret`（base64url 无填充，32 字节）取；不要打印。
- `sign_cookie` 应可注入 `issued_at`/`expires_at`（golden 测试固定时间）；默认有效期 7 天。
- HTTP：`POST {base}/api/session/create` 与 `POST {base}/api/session/prompt`；JSON-RPC 风格：
  - create `{"type":"client-request","rpcId":...,"method":"session/create","payload":{"args":{"request":{"workspaceId": W, "agentPreset":"standard"}}}}`
  - prompt `{"type":"client-request","rpcId":...,"method":"session/prompt","payload":{"args":{"request":{"requestId":..., "sessionId":..., "mode":"queue","content":[{"type":"text","text":...}]}}}}`
  - 响应 `result.value.sessionId`（create）或 `result.ok`；`result.ok=false` 视为业务拒绝。
- 失败码映射（四态，退出 2）：
  - HTTP 401 → `E_DSH_AUTH`
  - 连接失败/超时 → `E_DSH_UNREACHABLE`
  - create `result.ok=false` 或 HTTP 4xx → `E_DSH_CREATE_REJECTED`
  - prompt HTTP 4xx/`result.ok=false` → `E_DSH_PROMPT_REJECTED`
- 输入/参数错误（缺 `--workspace`/`--prompt-file`、文件不可读）→ 退出 3，不打 Traceback；不要用 `E_USAGE` 以外的码（或纯错误文案）。

## 5. 步骤

| n | id | 动作 | 命令 | 期望退出 |
|---|---|---|---|---|
| 1 | `C-01` | 先写 golden cookie 与四态假端点的测试（先红） | `python -m unittest tests.test_dsh_bridge` | 1 |
| 2 | `C-02` | 实现签名与两次 POST，再拿不可达端口验失败码 | `python -m codist.dsh_bridge new --title t --prompt-file tests/fixtures/dsh/prompt.txt --workspace W --credentials tests/fixtures/dsh/credentials.yaml --base 127.0.0.1:9` | 2 |
| 3 | `C-03` | 复跑第 1 步那份测试，必须转绿 | `python -m unittest tests.test_dsh_bridge` | 0 |
| 4 | `C-04` | 全量回归 | `python -m unittest discover -s tests -t .` | 0 |

补充：
- `C-01` 红必须来自 `codist.dsh_bridge` 不存在/未实现，不是测试语法错。
- `C-02` 的 stderr 首行必须是 `E_DSH_UNREACHABLE:`，不能是 Traceback；端口 9 禁止真实连接。
- 成功路径用假端点断言两次 POST 的 **路径、方法、body 形状**；不得真实请求 `$DSH_WEB_URL`。

## 6. 测试要求

- `tests/test_dsh_bridge.py` 至少：
  - 固定密钥 + 固定 `issuedAt`，golden cookie 逐字节相等（name/value 都断言）；有效期 7 天；authority 变更 cookie 变。
  - 401 → `E_DSH_AUTH`；连接失败 → `E_DSH_UNREACHABLE`；create `ok:false` → `E_DSH_CREATE_REJECTED`；prompt 4xx → `E_DSH_PROMPT_REJECTED`。
  - 成功：两次 POST 路径 `/api/session/create`、`/api/session/prompt`；body 的 `workspaceId`、`sessionId`、`content` 正确；输出 `sessionId`/`workspaceId`。
  - 密钥不落盘/不进 stdout/stderr：断言输出/临时文件不含 secret；不写任何文件。
  - CLI 缺参数/文件不可读 → 3，无 Traceback。
- 用 `unittest.mock` 假 `urlopen` 或本地 `http.server`；测试不得访问真实 DSH 端口。
- 夹具固定密钥可用公开测试值（不是真实凭据）；`credentials.yaml` 里只放这个测试密钥。

## 7. 收尾

1. 清除临时文件/`.lock`。
2. 跑并记录：
   - `python -m unittest discover -s tests -t .`（0，条数）
   - `python -m unittest tests.test_dsh_bridge`（0）
   - 上面 C-02 命令（2，首行 `E_DSH_UNREACHABLE`）
   - 成功假端点测试（0）
3. 回执写到执行器 `-o` 文件：结论、步骤表、D-01..D-04、X-01、改动清单、测试条数、风险；最后一行 `T07 回执结束。`

## 8. 出现下列情况即任务未完成

- `C-01` 红的原因是导入失败，而不是还没实现（模块不存在/符号不存在可接受；“测试自身语法错”不可）。
- `C-02` 退出 2 但 stderr 没有 `E_DSH_UNREACHABLE`。
- 测试里出现真实网络请求，或密钥被写进任何文件/日志/输出。
- `sign_cookie` 与 `docs/DSH-BRIDGE.md`/现有桥的编码不一致（golden 会抓）。
- 把实现写成一次性探针而不是 `src/codist/dsh_bridge.py`。

## 9. 纪律

遇合同缺口/歧义：只写 `propose(repair | fix-only | continue)` + 证据，然后停；不要改图纸/PRD 绕过。完成后不要自评 accepted。
