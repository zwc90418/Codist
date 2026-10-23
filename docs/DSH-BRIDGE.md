# DSH 桥：agent 怎么给自己开一个新会话

> 已验证：2026-10-22 23:5x，在 `http://127.0.0.1:55087`（DSH Desktop）上用下面这套方法
> 拿到 `session/list` 200、414 条会话。本文是**规则 + 配方**，不是计划。
> 读者：codist 的主 agent（派工/交接时用）、以及任何要在 DSH 里"开新会话"的 agent。

---

## 1. 为什么需要这条

codist 的链条里，**交接与派工都要开新会话**：把 T01 这种活交给一个干净上下文的会话去做，而不是
把主会话越拖越长。历史上（`F:\dynamic_factor` 的 `construction-dispatch`）这件事是**纯 API 操作**：
`create_session → select_model → send_prompt`。DSH 重启与"开新会话"是两件事，后者不需要重启服务。

主 agent 直接照着本文做即可，**不要**：

- 不要重启/停止 DSH 服务（进程 16988 那棵树下有别的会话在跑）；
- 不要改 `$DSH_HOME/.credentials.yaml`、不要把它读出来打到对话里；
- 不要另起一个 `dsh web` 当替代品（端口、会话存储都会打架）。

## 2. 认证：一张本地签的 cookie，不需要启动 token

DSH 的 `/api` 走两层鉴权：

| 通道 | 用在哪 | agent 能不能用 |
|---|---|---|
| `GET /?token=<launch token>` 换 cookie | `dsh web` 启动时打印在 URL 里 | **不能**：token 每次进程启动随机生成，只在进程内存里（`ctx.connection.authenticatedUrl`），Desktop 更是只经 IPC 交给 Electron，从不落盘 |
| `Cookie: dsh-auth-<...>` 本地签 | DSH Desktop 与 `dsh web` 共用同一套 BrowserAuth | **能**：签名密钥持久化在 `$DSH_HOME/.credentials.yaml` |

**密钥位置**（YAML 里的一条记录，键名 `client-connection/browser-session`）：

```yaml
records:
  client-connection/browser-session:
    kind: grant            # 旧版 DSH 写 client-connection；两种都认
    payload:
      secret: <32 字节，base64url，无填充>
```

**认凭据的判据是记录键，不是 `kind` 的取值。** 当前 Desktop 写 `kind: grant`，旧版写
`kind: client-connection`，两者都指向同一条 `records/client-connection/browser-session` 记录。
`codist.dsh_bridge._read_secret` 先按规范键找，找不到再接受 `records` 数组里的 `@<下标>` 形式；
键名与 `kind` 都认不出来时按凭据缺失报 `E_DSH_AUTH`（不是"连不上"）。

**cookie 的编码**（与 DSH 服务端 `BrowserAuth.encodeCookie` 逐字节一致）：

```
authority = 请求的 host:port            # 例如 127.0.0.1:55087；cookie 绑定它，换个端口就作废
name      = "dsh-auth-" + b64url(sha256(authority))
payload   = {"version":1,"authority":authority,"issuedAt":<ms>,"expiresAt":<ms>}
            # JSON，分隔符必须是 , 与 :（separators=(",",":")），ensure_ascii=False
body      = b64url(payload)
sig       = b64url(HMAC-SHA256(secret, body))
cookie    = name + "=v1." + body + "." + sig
```

约束（服务端会拒）：

- `0 < expiresAt - issuedAt <= 30 天`；给 30 天正好在栅栏上，建议 7 天；
- `authority` 必须与实际请求的 Host 一致；
- base64url 一律**无填充**。

## 3. 调用：`POST /api/<method>`，JSON-RPC 风格

```http
POST http://127.0.0.1:55087/api/session/list
Content-Type: application/json
Cookie: dsh-auth-<...>=v1.<body>.<sig>

{"type":"client-request","rpcId":"<任意唯一串>","method":"session/list","payload":{"args":{"_request":{}}}}
```

响应外面包一层，**注意取值路径**：

```json
{"type":"server-response","rpcId":"...","result":{"ok":true,"value":{"items":[...]}}}
```

即 **`result.value.items`**，不是 `value.items`。会话项的主键是 **`sessionId`**（不是 `id`），
还有 `cwd`、`running`、`blank`、`projections.values.title`。

### 可用的方法

| 方法（`method` 字段） | URL | `args` 形状 | 用途 |
|---|---|---|---|
| `session/list` | `/api/session/list` | `{"_request": {}}` 或 `{"_request": {"workspaceId": "..."}}` | 枚举会话 |
| `session/create` | `/api/session/create` | `{"request": {"workspaceId": "...", "agentPreset": "standard"}}`（或用 `cwd`） | 建会话 |
| `session/selectModel` | `/api/session/selectModel` | `{"request": {"sessionId","provider","model","reasoningEffort"?}}` | 钉模型 |
| `session/prompt` | `/api/session/prompt` | `{"request": {"requestId","sessionId","mode":"queue","content":[{"type":"text","text":"..."}]}}` | 投递提示 |
| `session/cancel` | `/api/session/cancel` | `{"request": {"sessionId"}}` | 中止 |
| `session/page` | `/api/session/page` | 读游标（`throughSeq`） | 读历史 |

注意 `session/list` 的参数名是 `_request`，其它是 `request`——这是服务端 descriptor 决定的，
不要"统一"成一种。

### workspaceId 从哪来

GUI 的会话树按工作区分组，`session/create` 传 `workspaceId` 才会挂进对应项目（只传 `cwd`
也能跑，但在树里是散的）。工作区表在：

```
$DSH_HOME/storages/workspace.json
  → tables.workspaces.<workspaceId> = {path, title, sessionIds, ...}
```

按 `path` 找到目标工作区（例如 `F:\codist` → `ebac8a27-758b-47e5-b321-9ecd5d362d7e`）。

## 4. 一次完整的派工动作

```
1) 解析 DSH_HOME（env 优先）与 base（默认 http://127.0.0.1:55087，取自 $env:DSH_WEB_URL）
2) 读密钥 → 签 cookie（只放内存）
3) session/list 验一次真（200 才算通；401 = 密钥轮换过，别重试，直接报）
4) 由 workspace.json 找到目标 workspaceId
5) session/create {"workspaceId","agentPreset":"standard"}
6) session/prompt {"requestId":"...-<sid 后 8 位>","sessionId","mode":"queue","content":[...]}
7) session/list 再列一次，确认新会话 running 且 title 对
```

参考实现：`F:\dynamic_factor\.agents\skills\construction-dispatch\scripts\dispatch_construction.py`
的 `configure_web_auth / verify_web_auth / create_session / send_prompt`（生产验证过）。
codist 侧已经**入册**（PRD rev8 的 REQ-55 / AC-71，图纸 DRW-0001 rev20 的 T07），但实现还没施工：
在那之前派工仍用一次性探针脚本，且必须在派工记录里写清"用的是外部脚本，不是 codist 自己的入口"。

## 5. 失败怎么判（fail-closed）

| 现象 | 含义 | 处置 |
|---|---|---|
| `401` | cookie 被拒：密钥轮换过，或 authority 不对（换了端口/host） | 不重试；报 `E_DSH_AUTH` |
| `200` 但 `result.ok=false` | 业务拒绝（preset 不存在、workspaceId 不存在） | 报 `E_DSH_CREATE_REJECTED`，detail 里带服务端 message（≤200 字符、控制字符换空格、长 base64url 串打码），别猜 |
| 投递提示的 POST 被拒 | 会话建成了但提示没进去 | 报 `E_DSH_PROMPT_REJECTED`；不许重发，提示不许投进一个没建成的会话 |
| 连不上 | 服务没起 / 端口变了 | 报 `E_DSH_UNREACHABLE`；别自己 `dsh web` |

**取到密钥之后永远不要**：写进文件、写进日志、写进 prompt、写进账本。它等于"DSH 的万能登录"。

## 6. 入册情况（rev8 / rev20 之后）

| 项 | 状态 |
|---|---|
| PRD 需求 | ✅ REQ-55 + AC-71（rev8）：四类失败码、密钥只在内存、cookie 绑 authority、不许重启服务 |
| 图纸任务 | ✅ DRW-0001 T07（rev20）：`src/codist/dsh_bridge.py` + `tests/test_dsh_bridge.py` + `tests/fixtures/dsh/` |
| 形状 | `-m codist.dsh_bridge new --title T --prompt-file P --workspace W [--base host:port] [--credentials PATH]`；成功打 `{sessionId, workspaceId}`，失败打 `{code}: {detail}` 并退出 2 |
| 四种拒绝码 | `E_DSH_AUTH` / `E_DSH_UNREACHABLE` / `E_DSH_CREATE_REJECTED` / `E_DSH_PROMPT_REJECTED` |
| 离线证据 | golden cookie（固定密钥 + 固定 `issuedAt` 逐字节相等）+ 四态假端点；`--credentials` 指向夹具，测试与 e2e 都不碰真实 DSH |
| 实现 | ⏳ 未施工（T07 还没派工） |

在那之前，**派工用一次性脚本 + 人工复核**是允许的，但要在派工记录里写清"用的是外部脚本，
不是 codist 自己的入口"。

