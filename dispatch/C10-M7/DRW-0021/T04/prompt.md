# C10-M7 · DRW-0021/T04：干跑只读执行

你是本仓施工 worker。只做本任务，不改图纸/ARCH/注册表，不写 Git。先读文件，再写 red，再做实现，最后写收据。

## 必读

- `AGENTS.md`
- `drawings/DRW-0021.md` §5「干跑（T04）」、§6、§7
- `prd/PRD-0001.md` REQ-144、AC-169
- `src/codist/dispatch.py`：`DispatchSpec`、`Runner`、`parse_spec`、`check_axes`、`once`（T02/T03 后已有三轴、drawing_id/revision、激活门）
- `src/codist/activation.py`（T03 后）：`require_active(..., mode="dry_run")`
- `src/codist/drawing.py` / `drawing_parse.py` / `drawing_task.py`：图纸机器块与任务/AC 读取
- `src/codist/ledger_store.py`：`Ledger.verified_events`
- `tests/test_worker_contract.py` 的 `Stage` / `Activation` 夹具风格

## 契约

### 1. `src/codist/dispatch.py` 的最小改动

- `Runner` 增加 `readonly: bool = False`；`parse_spec` 的 runner 字段允许 `readonly`，缺省 False。
- `check_axes(..., enforce_write=True)`；`once(..., dry_run=False)`。
  - `dry_run=True` 时跳过 `worker_config.write_authority`（干跑不写制品，`code` + `drawing` 是只读目标），并跳过 `activation.require_active`。
  - 非干跑路径保持 T02/T03 的严格判定，不得放宽。
- 不改提交门、激活事件、`dispatch.started/ended` 形状。

### 2. `src/codist/dry_run.py`（新）

导出：

- `DryRunError(code, detail)`：至少 `E_FIELD_OUT_OF_RANGE`、`E_DRY_RUN_WROTE_REPO`、`E_DRY_RUN_LATE`、`E_FIELD_MISSING`。
- `run(root, spec, *, at, runner=None) -> dict`：
  1. 只接受 `spec.worker_type == "code"`、`spec.artifact_kind == "drawing"`、`spec.stage == "drawing"`（图纸的「已出图未开工」阶段）；否则 `E_FIELD_OUT_OF_RANGE`。
  2. `spec.runner.readonly` 必须为 True；带写权 runner 直接拒。
  3. 调 `dispatch.once(..., dry_run=True)`，让 runner 只读执行；runner 返回的文本按 JSON 解析，拿 `{task_boundaries, criteria_map, gaps}`；也允许从图纸机器块补齐缺省字段（但缺口必须来自实际检查，不得写死空数组）。
  4. 记录落 `dispatch/<drawing_id>/dry-run.md`：
     - 头部写入 `drawing_id`、`revision`、`drawing_hash`（图纸文件或机器块内容哈希）、`at`、`review: not_applicable`；
     - 正文含任务边界、判据映射、缺口逐条；
     - 若 `drawing.validated` 已存在同 `(id,rev)` 事件，则 `at` 必须严格早于该事件 `at`，否则 `E_DRY_RUN_LATE`；未注册图纸允许（完整成功路径）。
  5. **不得写仓库**：执行前后对 `src/`、`tests/`、`prd/`、`arch/`、`drawings/` 做内容快照（只读 hash）；有变化 → `E_DRY_RUN_WROTE_REPO`。`dispatch/<drawing_id>/dry-run.md` 与临时账本不算仓库改动。
  6. 不提交、不进提交门、不写 `review` 报告；返回 `{"status":"dry_run","record":"dispatch/<id>/dry-run.md","review":"not_applicable"}`。
- `record_path(root, drawing_id)` 供测试与后续复用。

### 3. 测试：`tests/test_worker_contract.py`

追加 `DryRun` 类，`test_c1`…`test_c5` 对应 AC-169/c1…c5：

- c1 未激活图纸可干跑（豁免激活与 current）；
- c2 runner 带写权 → 拒；
- c3 干跑记录晚于注册 → 拒；
- c4 干跑尝试写仓库 → 拒（runner 写 `src/` 或 `prd/` 下文件）；
- c5 未注册图纸从派发、只读执行到回报被接收走完整成功路径；断言 `dispatch/<id>/dry-run.md` 存在、头部 `drawing_hash` 与 `at` 绑定、`review: not_applicable`。

夹具放 `tests/fixtures/worker/dry-run/`；用临时根与真实 `Ledger`，不要写仓库根账本。每条断言退出码/错误码与文件/账本副作用，不用 `skipTest`、不空断言。

### 4. 收据与证据

- `dispatch/DRW-0021/T04/receipt.md`：逐条命令与退出码、dry-run.md 的图纸内容哈希与 at、缺口逐条处置、「未写仓库」的 changed 差值（前后快照）。
- `dispatch/DRW-0021/T04/run/`：C-01 red、C-02 green、AC-169/c1…c5 逐条、指定回归。日志首行写完整命令。

## 验证

```
py -m unittest tests.test_worker_contract.DryRun
py -m unittest tests.test_worker_contract.DryRun.test_c1   # … c5
```

指定回归（必须全绿）：

```
py -m unittest tests.test_worker_contract.Types tests.test_worker_contract.PromptDocs tests.test_worker_contract.Stage tests.test_worker_contract.Events tests.test_worker_contract.Budget tests.test_worker_contract.Receipt tests.test_worker_contract.Authority tests.test_worker_contract.SelfReview tests.test_worker_contract.Docs tests.test_worker_contract.Channels tests.test_worker_contract.Lifecycle tests.test_worker_contract.Submit tests.test_worker_contract.Activation tests.test_dispatch_events tests.test_skills_inventory tests.test_m6_review
```

不跑全量、不跑 `arch check`、不写 Git。

## 硬约束

- 干跑不写仓库、不提交、不进提交门、不要求评审报告；`review=not_applicable`。
- 干跑豁免「必须已激活」，但不是「先激活再干跑」；不得补激活事件。
- 记录只落 `dispatch/<图>/dry-run.md`，不进图纸机器块或 confirmation。
- runner 只读是合同的一部分，不是配置项。
- 只暂存实际改的文件，不 `git add -A`。

最后一行只写 `STATUS: done` 或 `STATUS: blocked`。
