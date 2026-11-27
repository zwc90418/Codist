# C10-M7 · DRW-0020/T02：三轴派发与 stage 来源

## 0. 定位

M7 第二轮。只做 `DRW-0020` 的 **T02**（REQ-141 / AC-166）：

- 三轴独立：`worker_type` / `artifact_kind` / `stage`；stage 只能由工具（`codist.next` 或派发命令必填参数）给，worker 只校验不判断。
- 不符 → `BLOCK_ROUTE_MISMATCH`，且**不写 `dispatch.started`、不启动 runner、不耗预算**（`dispatch.requested` 可以留）。
- 缺 stage → `E_DISPATCH_NO_STAGE`；一次派发两个制品 → `E_DISPATCH_MULTI_ARTIFACT`。
- `dispatch.parse_spec` 接受三轴并原样写进 `dispatch.requested`；operator 直接发起被拒并写 `capability.denied`。
- 三事件生命周期、预算接线归 T03，不在本轮。

先读 `drawings/DRW-0020.md` §3 T02、§4、§5.2 第 3 行；PRD `REQ-141` / `AC-166`；T01 已落地的 `worker_config.py`、`dispatch.py`、`ledger_shapes.py`。

## 1. 允许改的文件

| 文件 | 内容 |
|---|---|
| `src/codist/worker_runtime.py` | 新建：`check_axes` / `require_stage` / `single_artifact` / `require_initiator`（按 T02 shape） |
| `src/codist/dispatch.py` | `parse_spec` 接受三轴；`requested_payload` 写三轴；operator 直接发起的拒绝/`capability.denied`；不改 T01 的 `fields` 白名单语义 |
| `tests/test_worker_contract.py` | **只追加** `Stage` 类与形状负例；不改已有 `ReviewEntry`/`Types`/`PromptDocs` |
| `tests/worker_runtime/check_axes/probe.py` | 新建：C-01 红探针 |
| `tests/fixtures/worker/dispatch/` | 新建：合法三轴、缺 stage、两制品、stage 与 next 不符、operator 拒绝夹具 |
| `dispatch/C10-M7/T02/` | `prompt.md`、`receipt.md`、`run/`、`blocked.md` |

禁止：改 `drawings/`、`prd/`、`arch/`、`ledger/`、`reviews/`、`docs/`；写 Git；注册；跑全量 `discover`；跑 `arch check`（模块登记由督导后续处理）。

## 2. 必做顺序

1. C-01 红探针 `python -m unittest tests.worker_runtime.check_axes.probe` 预期 exit 1，存 `run/01-red.out`。
2. 实现 `worker_runtime` 三轴判定 + `dispatch.parse_spec` 三轴 + `requested_payload` 写入 + operator 拒绝。
3. `python -m unittest tests.test_worker_contract.Stage` → 0，存 `run/02-stage.out`。
4. 逐条 `Stage.test_c1..c4` → 0，存 `run/03-ac-cases.out`。
5. 回归 `tests.test_worker_contract.Types`、`PromptDocs`、`tests.test_skills_inventory`、`tests.test_m6_review` → 0，存 `run/04-regression.out`。
6. 不跑全量；不跑 `arch check`。

## 3. 实现口径

- `check_axes(worker_type, artifact_kind, stage, expected_stage)`：三轴各自非空、互不推导；`stage` 与 `expected_stage`（来自 `codist.next` 或调用方）逐字比对；不符 `DispatchError("conflict", "BLOCK_ROUTE_MISMATCH...")` 或约定码，且**调用方在写 started 前**拒绝。
- `require_stage`：缺/空 stage → `E_DISPATCH_NO_STAGE`。
- `single_artifact`：一次派发只能一个 `artifact_kind`/制品；两个即 `E_DISPATCH_MULTI_ARTIFACT`。
- `require_initiator`：`dispatch.*` 只允许 supervisor；operator 直接 CLI 被拒，并写 `capability.denied`（按 `ledger_core` 现有形状/能力表，不新增事件类型）。
- `dispatch.parse_spec` 新增可选的 `worker_type` / `artifact_kind` / `stage` 键；旧 spec 不写三轴仍按旧行为；`requested_payload` 在有值时才写可选键（不要写 `null` 三轴，除非 drawing 要求；以测试为准）。
- 现有 `dispatch.request` 的 `fields` 白名单只允许五个键；三轴来自 spec 时由 `requested_payload` 写入，不要绕过白名单。

## 4. 收据

`dispatch/C10-M7/T02/receipt.md`：命令/退出码；四种 stage 来源对照；被挡时 `dispatch.started` 前后计数（应为 0）；`dispatch.py` 改前/改后 sha256；operator 拒绝的 `capability.denied` 事件证据；未证明项。

## 5. 边界

不写 Git/注册/碰图纸账本；不扩大改动。遇到无法在允许文件内解决的，写 `blocked.md`。末尾 `STATUS: done|blocked`。
