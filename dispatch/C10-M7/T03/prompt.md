# C10-M7 · DRW-0020/T03：三事件生命周期与三层预算（REQ-146 / AC-171）

## 0. 定位

M7 第三轮。只做 `DRW-0020` T03：

- `dispatch.started` / `dispatch.deferred` 进事件闭集与 payload 形状；`dispatch.ended` 必须有同 id 的 `started`，否则入口拒。
- `dispatch.*` 只允许督导发起；已有 T02 的 operator 拒绝保持。
- 单轮预算锚点是 `started.at → ended.at`，排队与探针不计入；超时落 `outcome=timeout` 并耗尽该轮；三轮各自独立；历史两事件（requested→ended）只回放、不补写 started。
- `dispatch.once` 真实 production 路径：runner 前写 started，runner 后写 ended；假 runner + 注入时钟证明 runner 执行时 started 已落账、三事件同 id、耗时 = started→ended。

先读 `drawings/DRW-0020.md` §3 T03、§4、§5.2 第 2/4 行；PRD REQ-146 / AC-171；T01/T02 代码。

## 1. 允许改的文件

| 文件 | 内容 |
|---|---|
| `src/codist/worker_runtime.py` | `dispatch_events`、`round_budget`、历史两事件回放；T02 三轴函数保持 |
| `src/codist/ledger_core.py` | 事件闭集/能力表/入口规则：started/deferred、ended 必须有 started |
| `src/codist/ledger_shapes.py` | started/deferred payload 必填/类型；ended 可选 review/receipt 引用；requested 字段保持 |
| `src/codist/dispatch.py` | `once` 三事件接线、单轮预算、超时；不改 T02 的 axis/initiator 语义 |
| `tests/test_worker_contract.py` | **只追加** `Events` / `Budget`；不改已有类 |
| `tests/worker_runtime/round_budget/probe.py` | C-01 红探针 |
| `tests/fixtures/worker/budget/` | 三事件完整/缺 started/超时/三轮重试/历史两事件夹具 |
| `dispatch/C10-M7/T03/` | prompt、receipt、run、blocked |

禁止：改 `drawings/`、`prd/`、`arch/`、`ledger/`、`reviews/`、`docs/`；写 Git；注册；跑全量或 `arch check`。

## 2. 顺序

1. C-01 红探针 `python -m unittest tests.worker_runtime.round_budget.probe` → 1（`run/01-red.out`）。
2. 事件闭集/形状 + `worker_runtime.dispatch_events` + `once` 三事件接线。
3. `python -m unittest tests.test_worker_contract.Events` → 0（`run/02-events.out`）。
4. `python -m unittest tests.test_worker_contract.Budget` → 0（`run/03-budget.out`）。
5. AC-171/c1..c5 逐条 → 0（`run/04-ac-cases.out`）。
6. 回归 Stage/Types/PromptDocs + `tests.test_dispatch_events` + `tests.test_skills_inventory` + `tests.test_m6_review` → 0（`run/05-regression.out`）。
7. 不跑全量、不跑 `arch check`。

## 3. 口径

- `started` 必须在 runner 前写入；runner 抛错/超时也要写 ended（按 outcome）。
- `deferred` 不写 started/ended，不计 attempts；探针全失败路径由 DRW-0021 消费，但事件形状/闭集在本轮。
- 单轮预算只用事件 `at` 相减，不读墙钟；注入假时钟；每轮独立，不与重试/变更预算抵扣。
- `ended` 缺 started 必须在账本入口拒（不只是服务层），不写预算字段。
- 历史两事件（rev32 之前的 requested→ended）回放兼容，不补 started、不重算耗时。
- `dispatch.started` / `dispatch.deferred` 加入 `_CAPABILITIES`，只 supervisor；事件类型必须进 `EVENT_TYPES` 闭集，`ledger_shapes` 严格。

## 4. 收据

`dispatch/C10-M7/T03/receipt.md`：命令/退出码；每轮 started/ended at 与分钟数；历史两事件回放摘要（0 新增）；`ledger_core.py`/`ledger_shapes.py`/`dispatch.py` 前后 sha256；未证明项。

## 5. 边界

不写 Git/注册/碰图纸账本；不扩大改动。遇到无法在允许文件内解决的，写 `blocked.md`。末尾 `STATUS: done|blocked`。
