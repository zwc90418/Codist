# T07 第四份裁定（图纸 rev10）：授权 `ledger_view.py`，九条 finding 一并处置

- 时间：2026-11-23T20:30+08:00
- 背景：T07 第 1 轮施工按「只申请不自裁」停在边界外，提出 `propose(repair)`：
  `codist init` 的空 `ledger/` 骨架被 `build_tier` 当损坏拒绝，需求 worker 在全新仓里派不出去。
- 我的判断：**成立，且归属在投影层**。`next` 已经用 `ledger_store.empty_skeleton` 把空骨架当零事件
  （`next.py:39`），`ledger_view.build_tier` 没有用同一口径——同一份「空账本是什么意思」出现两套解释，
  这正是 REQ-164 投影面该修的地方。不是 worker 的调用姿势问题。

## 1. 图纸升 rev10（已注册，`drawing_hash=915156fa…`）

`drawings/DRW-0023.md` 由 rev9 升到 **rev10**（`amend --reason repair --of 9`，账本 `drawing.validated` 已落），
T07 的授权修改集**唯一变化**：`src/codist/ledger_view.py` 进 `declarations.modified`。

- 授权范围：只允许为「合法空骨架 = 零事件」这一条改动 `ledger_view.build_tier`（及它自己的测试）。
- **不得**放宽损坏账本：有 `HEAD.json`、有归档段、有非 JSON 行、链断裂，一律照旧拒绝；
  只认 `ledger_store.empty_skeleton` 判定的那种骨架。
- **不得**顺手改 `ledger_store.py`（它已经提供了判据）；要改先 `propose`。
- 其余九个文件的授权不变；再加别的文件即越权。

## 2. 九条 finding 的处置口径（全部要求在回执里逐条写）

| # | 级别 | 处置 |
|---|---|---|
| 1 | P1 | 按 `empty_skeleton` 修 `build_tier`；补一条 `worker.main` 用例：**真实初始化的空 `ledger/`** 走 requirements 路由并把 prompt 投到 fake 通道；并断言该场景下内联 L1 与 `next` 的空账本口径一致 |
| 2 | P1 | L1 必须是 `build_tier(root, 1, now=stamp)` 的**原样字节**，不许传 `stage=` 覆盖；测试用独立、无覆盖的投影做逐字节比对（不要复用被测代码的同一调用） |
| 3 | P1 | drawing 路由按 plan 的 PRD/ARCH **pin** 读取；pin 与最新注册不一致时拒绝（报明确错误），不许把新内容贴旧 pin；补「新注册但 id 相同、内容不同」的用例 |
| 4 | P1 | `next` 的 code 目标取 revision-scoped 的 `current_task`，不要「第一个依赖就绪」；建议任务与可执行任务分开；补「第二个 ready 任务被激活」的用例 |
| 5 | P1 | 受保护对象在收尾时不可读/不可解码：落成**带路径的审计失败**，照常写 `denylist.json`、交 failed 信封，不许抛通用 context 错 |
| 6 | P1 | 受保护路径是符号链接、或链接祖先无法审计：派发前 fail-closed；补一条「不可验证的受保护对象不得 ready_to_accept」的回归 |
| 7 | P2 | 受保护确认绑定到 `(artifact id, rev)` 而不是裸文件名；补「已注册 rev 的 canonical md 旁边有未注册草稿」的用例：改草稿放行、改已注册确认拒绝 |
| 8 | P2 | 模块归属读 `declarations.retires` / `authority_of`，不要用文件名 basename 猜 ARCH 模块；补「被退役模块 ≠ 新建模块」与「同名文件不同包」两条用例 |
| 9 | P2 | channel 的 `project` 解析到别处时：要么显式拒绝（不支持的配置），要么按解析后的根做审计；不许静默跳过导致 `no_available_channel` |

拒收任何一条都要写理由与依据；P0/P1/P2 清零才算 pass。

## 3. 交付与门槛

- 自评审跑 `scripts/review.py` 到 `pass`（P0/P1/P2=0），回执里给轮次与 `review-rN.json` 路径。
- 回执必须列：改了哪些文件、每条 case 的命令+退出码、**L1 内联字节数**、禁止写集三类核查证据、
  九条 finding 的逐条处置、新增用例名。
- 真实 DSH 通道仍然只验「不谎报成功」（`channel_deferred` + `terminal_state_unverifiable`）；
  AC-187 用 fake 通道验三类变化。
- 不许写 Git。
