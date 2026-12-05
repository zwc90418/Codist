# DRW-0003 / T03 施工收据：码面判定（收口拒绝面不新增码）

> 合同：`drawings/DRW-0003.md` 机器块 `tasks[2]`（T03，只读）。任务书：`dispatch/DRW-0003/T03/prompt.md`。
> 施工日期：2026-11-02。结论：**T03 完成，C-01 退出 0；本图不新增错误码，`drawing_codes.py` 与
> `docs/DRAWING-CODES.md` 一个字未改；未提交 Git。**

## 1. 交付文件

| 文件 | 动作 | 说明 |
|---|---|---|
| `dispatch/DRW-0003/codes.md` | 新建 | D-01：六种拒绝情形的码/message/触发命令；结论“本图不新增错误码”；理由与代价；码面自检表 |
| `dispatch/DRW-0003/T03/receipt.md` | 新建 | 本文件 |
| `tests/test_drawing_codes_have_fix.py` | **未改** | D-02：只复跑，作为“码表 ↔ 文档仍互相投影”的收据 |

未动：`src/codist/**`（含 `drawing_codes.py`、`closure.py`、`closure_model.py`）、`docs/**`、
`tests/**`、`drawings/**`、`prd/**`、`ledger/**`。未新增/删除任何错误码，未提交 Git。

## 2. 六种情形判定（码 / message / 触发命令）

| # | 情形 | 既有码 | 出口 | message 区分 | 触发命令 |
|---|---|---|---|---|---|
| 1 | 未收口就 `confirm` | `E_MILESTONE_NOT_READY` | 2 | `缺口 N：` + `- E_MILESTONE_NOT_READY [L0/L1] <subject>: <detail>`；无“已收口（冻结）” | `py -3.12 -m unittest tests.test_milestone_close` |
| 2 | 已收口（冻结）后证据再变 | `E_MILESTONE_NOT_READY`（冻结门，T04 后） | 2（`drawing check` 的 finding） | 冻结门 message：“该里程碑已收口（冻结），要改先 operator.override 并重新收口”；`confirm` **判据全绿时**退 0 幂等，证据失败时先退 2 | `py -3.12 -m unittest tests.test_milestone_frozen`（T04 后）+ `tests.test_closure_idempotent`（收口器幂等面） |
| 3 | 里程碑不存在 | `E_MILESTONE_UNKNOWN` | 3 | `E_MILESTONE_UNKNOWN: 里程碑 M9 不在 docs/plan.milestones.json 的已确认划分里` + fix | `py -3.12 -m codist.closure check --milestone M9` |
| 4 | 输入缺失（plan/PRD/账本读不到） | `E_BLOCK_MISSING`、`E_BLOCK_NOT_JSON`、`E_TYPE_MISMATCH`、`E_REGISTRY_MISMATCH`、`E_SEGMENT_TAMPERED`、`E_HEAD_MISMATCH` | 3 | 逐文件/逐原因不同码与 detail；无账本目录按零事件（不报错） | 空 root：`py -3.12 -m codist.closure check --milestone M1 --root <空目录>`；账本：仓库副本删 `ledger/current.jsonl` |
| 5 | 证据复跑失败（退出码不符/命令失败） | `E_MILESTONE_NOT_READY` | 2 | `[L1] <图/任务/证据>: 实际退出 X，期望 Y` 或“未执行或执行失败（无退出码）” | `py -3.12 -m unittest tests.test_milestone_close tests.test_closure_idempotent` |
| 6 | 重复收口（已收口 + 判据全绿） | **无码**（幂等成功，不是错误） | 0 | `已收口（未追加事件）`；JSON `appended:false, idempotent:true`；事件数不变；有缺口时先退 2 | `py -3.12 -m unittest tests.test_closure_idempotent` |

完整判词、message 原文与“为什么不新增码”见 `dispatch/DRW-0003/codes.md` §2–§4。

## 3. 码面自检（D-02 的停止条件没有触发）

对 `closure.py` / `closure_model.py` 做 `E_*` 字面量检索，共 9 个，全部有登记：

- `DRAWING_CODES`（`docs/DRAWING-CODES.md` 投影）：`E_BLOCK_MISSING`、`E_BLOCK_NOT_JSON`、
  `E_TYPE_MISMATCH`、`E_REGISTRY_MISMATCH`、`E_MILESTONE_UNKNOWN`、`E_MILESTONE_NOT_READY`；
- `LEDGER_CODES`（`src/codist/ledger_codes.py`）：`E_LEDGER_MISSING`、`E_SEGMENT_TAMPERED`、
  `E_HEAD_MISMATCH`；
- 六种之外的拒绝入口也都有既有码：`E_USAGE`（CLI 约定）、`E_LEDGER_BUSY`（`ledger_codes.py`）。

`E_LEDGER_MISSING` 虽在 `InputError.ALLOWED` 里，当前读面 `Ledger.verified_events()` 对“账本目录
不存在”返回零事件，不产生它；可达的账本拒绝是 `E_SEGMENT_TAMPERED`（段缺失/损坏/断链）与
`E_HEAD_MISMATCH`（`HEAD.segment` 非规范段名）。这是实现事实，已写进 `codes.md` §3.4/§5。

## 4. 证据

执行环境：`{python}` = `py -3.12`，`cwd` = 仓库根，`$env:PYTHONPATH="<仓库根>/src"`。

| # | 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| C-01 | `py -3.12 -m unittest tests.test_drawing_codes_have_fix` | **0** | `Ran 7 tests in 0.007s` / `OK` |
| 补 | `py -3.12 -m codist.closure check --milestone M9` | **3** | `E_MILESTONE_UNKNOWN: 里程碑 M9 不在 docs/plan.milestones.json 的已确认划分里` + fix |
| 补 | `py -3.12 -m codist.closure check --milestone M1 --root <空临时目录>` | **3** | `E_BLOCK_MISSING: 读不到 docs/plan.milestones.json`；fix 行仍是图纸块文案（见 §5.2） |

临时夹具探针（一次性、不入库；等价路径已由 `tests.test_milestone_close` /
`tests.test_closure_idempotent` 覆盖）：

| 探针 | 退出码 | 观察 |
|---|---|---|
| 临时 root 摘一条 REQ 覆盖后 `check` | 2 | `缺口 2：` + 两条 `E_MILESTONE_NOT_READY [L0]/[L1]`（`codes.md` §3.1 引原文） |
| 同一 root `confirm` | 2 | 同样列缺口；事件数 0（不写） |
| 临时 root `confirm` 两次 | 0 / 0 | 第一次“已写入 milestone.closed”，第二次“已收口（未追加事件）”，事件数 1 |
| 账本目录存在但删掉 `current.jsonl` 后 `check` | 3 | `E_SEGMENT_TAMPERED: current.jsonl seq=1: 当前段缺失` |

C-01 只证明“码表 ↔ 文档仍互相投影、每码有 fix”；六种情形的判定来自逐路径阅读与上表的只读/临时 root
复跑，不是 C-01 的覆盖范围。

## 5. 残留风险与代价（督导/评审需要看见）

### 5.1 一码两义

`E_MILESTONE_NOT_READY` 同时承担“未收口（判据缺口）”与“已收口（冻结）”两种语义，只能靠 message
（“缺口 N/[L0]/[L1]” vs “该里程碑已收口（冻结）…”）与入口（`closure` vs `drawing` 注册面）区分。
这是 T03 判定“不新增码”的直接代价：机器消费者不能只凭码分支。若后续消费者必须用码区分两态，
应在新图（DRW-0004/0005）里一次性加码并升版码表，而不是在本图偷偷加。

### 5.2 fix 文案面已收敛（T03 fix-only，2026-11-02）

codex 第一轮把“拒绝缺 fix”判为 P1，已按 W-12 收紧：

- `closure._print_fix(code, detail)` 按上下文给对症文案：plan/PRD 的 `E_BLOCK_MISSING` /
  `E_BLOCK_NOT_JSON` / `E_TYPE_MISMATCH` 各给对应 fix；账本码查 `ledger_codes.LEDGER_CODES`；
  `E_USAGE` 也打印 fix 行；`confirm` 的 `E_LEDGER_BUSY` 同样带 fix。
- 代码改动在 `src/codist/closure.py`（T02 属主文件，督导授权的 fix-only）；行数变化已随
  `DRW-0003` rev7 的 `ratchet_exceptions` 更新。

### 5.3 冻结门尚未落地

`codes.md` §3.2 的 `(b)` 是 T04 的交付点（`drawing.py` 注册前置 + `tests/test_milestone_frozen.py`）。
T03 施工时该门尚不存在，本收据只判码面与 message 口径；若 T04 改用别的码，本判定需回来重判。

## 6. 提议

**propose(continue)**：T03 的交付面已完成且 C-01 全绿，没有未登记码，不申请 `fix-only`。
§5.2 的 fix 文案贯通如督导认为必须按 `W-12` 收紧，再另开 fix-only（改 `closure.main`，不动码表）。
