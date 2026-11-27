# C10-M7 · DRW-0021/T03：图纸激活与幂等

你是本仓施工 worker。只做本任务，不改图纸/ARCH/注册表，不写 Git。先读文件，再写 red，再做实现，最后写收据。

## 必读

- `AGENTS.md`
- `drawings/DRW-0021.md` §5「激活（T03）」、§6、§7
- `prd/PRD-0001.md` REQ-150、AC-175（用 `py -3` 解 `codist-prd` 块）
- `src/codist/ledger_core.py`：`EVENT_TYPES`、`_CAPABILITIES`、`allowed_roles`、`validate_payload` / 深校验入口
- `src/codist/ledger_shapes.py`：`SHAPES`、`_requires`、`Shape`
- `src/codist/ledger_store.py`：`Ledger.append` / `verified_events` / 写锁
- `src/codist/dispatch.py`：`DispatchSpec`、`parse_spec`、`once`（T02 已加三轴与 `check_axes`）
- `src/codist/worker_runtime.py`：`DispatchError`、`require_initiator`
- `src/codist/activation.py`（新）
- `tests/test_worker_contract.py` 现有 `Events` / `Stage` 类的夹具风格

## 契约

### 1. `src/codist/activation.py`（新）

导出：

- `ActivationError(code, detail)`：码至少 `E_DRAWING_NOT_ACTIVE`、`E_CAPABILITY`、`E_FIELD_MISSING`、`E_FIELD_OUT_OF_RANGE`。
- `activate(root, drawing_id, revision, *, actor, at, ledger=None) -> dict`：
  - 校验 `drawing_id` 形如 `DRW-\d+`、`revision` 为正整数；
  - 只有 `actor["role"] == "supervisor"` 可写，否则 `E_CAPABILITY`；
  - 写 `drawing.activated`，对象 `{"kind":"drawing","id":drawing_id}`，payload `{"drawing":{"id":drawing_id,"rev":revision}}`；
  - 幂等键 `(drawing_id, revision)`：已有同键事件时**返回既有事件、不追加**；重复调用账本条数不变；
  - 使用注入的 `at`，不读墙钟；账本写锁由 `Ledger` 负责。
- `require_active(root, drawing_id, revision, *, mode="dispatch") -> dict | None`：
  - `mode == "dry_run"` 直接放行（返回 `None`）；
  - 否则必须存在同 `(drawing_id, revision)` 的 `drawing.activated`，缺则 `E_DRAWING_NOT_ACTIVE`；
  - 旧版本激活不算新版本已激活；
  - 只读：不追加事件。
- `activation_events(root)` / `is_active(...)` 供 dispatch 与测试复用，不复制判定。

### 2. `src/codist/ledger_core.py` + `src/codist/ledger_shapes.py`

- `EVENT_TYPES` 增加 `drawing.activated`；`_CAPABILITIES` **只允许 `supervisor`**；`allowed_roles` 自动覆盖。
- 形状表增加 `drawing.activated`：必填 `drawing: dict`，深校验 `{id: DRW-xxxx, rev: 正整数}`；缺字段/错类型按 `E_LEDGER_SCHEMA` 拒绝（沿用现有 `Shape` / 深校验机制，不要另造一套）。
- 不改 `dispatch.requested` / `started` / `deferred` / `ended` 的既有归属。

### 3. `src/codist/dispatch.py`

- 给 `DispatchSpec` 增加可选 `drawing_id: str | None`、`drawing_revision: int | None`（`parse_spec` 允许这两个键，且只允许它们与本任务既有键；旧 spec 不受影响）。
- `once` 在 `dispatch.requested` 之后、`dispatch.started` 之前，若 `artifact_kind == "code"`，调用 `activation.require_active(root, spec.drawing_id, spec.drawing_revision)`；缺字段或未激活一律 `E_DRAWING_NOT_ACTIVE`，runner 不调用、不写 started。`artifact_kind != "code"` 不判激活（干跑由 T04 另接）。
- 增加 `main(argv)`：`python -m codist.dispatch activate --drawing-id DRW-xxxx --revision N --at <ISO-8601 with tz> [--root R]`。命令只做参数解析与调用 `activation.activate`，判定不写在命令里；退出码 0/2，错误码打到 stderr。`main` 不写 Git、不登记注册表。
- M8 tick 的接缝：`activate` 的共享函数就是 `activation.activate`；测试用「手工命令」与「直接调用同一函数（模拟 tick）」两次，事件除 `at` 外逐字相同。

### 4. 测试：`tests/test_worker_contract.py`

追加 `Activation` 类，`test_c1`…`test_c5` 对应 AC-175/c1…c5：

- c1 未激活图纸派代码 worker → `E_DRAWING_NOT_ACTIVE`，runner 0 次、无 `started`；
- c2 同图同版本重复激活 → 只有一条有效事件（逐字节比较账本段或事件数）；
- c3 先激活 rev1，再派 rev2 → 拒；rev1 已激活不能放行 rev2；
- c4 非督导发起 → 拒；
- c5 手工命令与直接调用（tick 模拟）写出同一形状事件（除 `at` 外逐字相同）。

测试用临时目录 + 真实 `Ledger`，不要写仓库根账本；夹具放 `tests/fixtures/worker/activation/`。断言退出码/错误码 + 账本副作用，不用 `skipTest`、不空断言。

### 5. 收据与证据

- `dispatch/DRW-0021/T03/receipt.md`：逐条命令与退出码、两次激活的账本事件对照、旧版/新版判定、两种触发器的事件 diff、`drawing.activated` 闭集与能力表的前后差异。
- `dispatch/DRW-0021/T03/run/`：C-01 red、C-02 green、AC-175/c1…c5 逐条、指定回归。日志首行写完整命令。

## 验证

从仓库根运行，`PYTHONPATH=src`，Python 3.12+：

```
py -m unittest tests.test_worker_contract.Activation
py -m unittest tests.test_worker_contract.Activation.test_c1   # … c5 逐条
```

指定回归（必须全绿）：

```
py -m unittest tests.test_worker_contract.Types tests.test_worker_contract.PromptDocs tests.test_worker_contract.Stage tests.test_worker_contract.Events tests.test_worker_contract.Budget tests.test_worker_contract.Receipt tests.test_worker_contract.Authority tests.test_worker_contract.SelfReview tests.test_worker_contract.Docs tests.test_worker_contract.Channels tests.test_worker_contract.Lifecycle tests.test_worker_contract.Submit tests.test_dispatch_events tests.test_skills_inventory tests.test_m6_review
```

不要跑全量，不要跑 `arch check`，不要写 Git。

## 硬约束

- 幂等键必须含 revision，不能只含 drawing id。
- 非督导不得写 `drawing.activated`；能力表只允许 supervisor。
- 激活判定不写在手工命令里；命令与 tick 只调用同一函数。
- 干跑不补激活事件（T04 处理）。
- 不改图纸、ARCH、`drawings/REGISTRY.json`、根账本。
- 只暂存实际改的文件，不 `git add -A`。

最后一行只写 `STATUS: done` 或 `STATUS: blocked`。
