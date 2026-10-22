# T07 实现记录（DRW-0001 rev21）

> 结论：**T07 已实现并通过独立复审判定“能收”**。392 条测试全绿（T05 364 + T07 28）；r1 的 1 条 p1（W-13）已在 r2 修复；无剩余 p0/p1。

## 1. 身份与参数

| 项 | 值 |
|---|---|
| 图纸 | `DRW-0001` **rev21**，`drawing_hash = 9b893d82…` |
| PRD | `PRD-0001` **rev8**，`prd_hash = 38f4e15c…` |
| 任务 | `T07`「DSH 会话通道：本地签 cookie 与建会话」，4 步 |
| worker | codex `gpt-6.1-sol` / `xhigh`，主路径；r2 为 W-13 repair |
| 评审 | DSH 新会话 `deepseek-flash` / `high`；r1 判不能收（1 p1），r2 判能收 |
| 测试 | 364（T05）→ 389（r1）→ **392**（r2） |

## 2. 实现内容

- 新增 `src/codist/dsh_bridge.py`（274 行）：`sign_cookie`、`create_session`、`send_prompt`、CLI `new`；标准库 only；不 import `codist.ledger`；不写文件/日志；cookie 编码与 `docs/DSH-BRIDGE.md` 逐字节一致。
- 新增 `tests/test_dsh_bridge.py`（28 条）：golden cookie、authority/expiry、四态、成功路径双 POST、CLI 参数/输入、W-13 凭据缺失、无网络/无写盘/无泄密、deadline、重定向策略。
- 新增 `tests/fixtures/dsh/`：`prompt.txt`、公开测试密钥 `credentials.yaml`、四份假响应（create-ok/create-rejected/auth-401/prompt-4xx）。

## 3. 评审与修复

| 轮 | 结论 | 关键项 |
|---|---|---|
| r1 | **不能收**（1 p1） | W-13：`--credentials missing.yaml` 应 2 + `E_DSH_AUTH`，实际 3 + `E_USAGE`；缺 W-13 测试 |
| r2 | **能收** | 凭据读取/解析失败统一 `BridgeError(AUTH)` → 2；prompt 缺失仍 3 `E_USAGE`；补 W-13 与凭据非法负例；golden/四态/成功路径/无网络/无泄密无回归 |

## 4. 独立复核

| 项 | 结果 |
|---|---|
| C-02 | fixture 凭据 + `--base 127.0.0.1:9` → 2，首行 `E_DSH_UNREACHABLE:` |
| W-13 | `--credentials missing.yaml` → 2，首行 `E_DSH_AUTH: DSH credentials unavailable`，无 HTTP |
| prompt 缺失 | → 3，`E_USAGE:`，与 AUTH 区分 |
| 四态 | 401（两阶段）→ AUTH；连不上 → UNREACHABLE；create ok:false → CREATE_REJECTED；prompt 4xx → PROMPT_REJECTED |
| 成功路径 | 两次 POST `/api/session/create`、`/api/session/prompt`，方法/POST、Cookie、body 形状断言齐全 |
| golden | 固定 key + `issuedAt=1700000000000` → cookie 逐字节；7 天有效期 |
| 无网络 | 测试 patch socket/urlopen；C-02 只连 `127.0.0.1:9`；未碰 55087 |
| 无泄密 | 输出/测试临时文件无 secret、无 `dsh-auth-`、无 Traceback |
| 边界 | 无 `codist.ledger`；不写盘；274 行 ≤400 |

## 5. 未解债务（p2/p3，不阻断）

| id | 内容 | 归属 |
|---|---|---|
| T07 p2-1 | `--title` 只解析，不进入 create 请求/stdout | 下一轮决定传 title 或删 required |
| T07 p2-2 | `result.ok=false` 的 detail 固定为 `DSH operation rejected`，未带服务端 message | 下一轮脱敏带出 |
| T07 p3-1 | `--base ""` 仍按缺省 → 2 `E_DSH_UNREACHABLE` | 保留当前口径并写明 |
| T07 p3-2 | 测试名含 ambiguous，但无“两条 client-connection 记录”用例（0 候选已覆盖） | 补证据 |
| T07 p3-3 | 缺环境变量两个子例仍只断 `E_DSH_` 前缀 | 改精确断码 |
| T07 p3-4 | 裸跑 `python -m codist.dsh_bridge` 需 `PYTHONPATH=src`（REQ-49 未交付） | 环境注记 |

## 6. 记录

- 合同：`dispatch/DRW-0001/T07/r1/prompt.md`、`r2/prompt.md`
- worker：`dispatch/DRW-0001/T07/r1/worker.md`、`r2/worker.md`
- 评审：`dispatch/DRW-0001/T07/r1/review.md`、`r2/review.md`
- 本轮未 push、未改图纸/PRD/真实账本。
