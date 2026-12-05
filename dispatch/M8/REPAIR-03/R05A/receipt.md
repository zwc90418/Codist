# R05-A 施工收据（T02 + T03）

- 任务：`dispatch/M8/REPAIR-03/R05A`（`order.json` 授权写集，未做 Git 提交）
- 最终状态：`STATUS: blocked`（写集内实现、预算与自评审均达标；全量套件剩余 7 条失败全部落在授权写集之外的 3 处同步项，按硬规矩 #1 严禁越权写入）

## 1. 行数水位对照表

复核命令：
```powershell
py -X utf8 -c "from pathlib import Path; [print(f'{p}: {len(Path(p).read_text(encoding=chr(117)+chr(116)+chr(102)+chr(45)+chr(56)).splitlines())}') for p in ['src/codist/drawing_schema.py','src/codist/slice_digest.py','src/codist/drawing_codes.py','src/codist/worker.py','src/codist/drawing_relations.py','src/codist/drawing_arch_pin.py']]"
```
退出码：`0`

| 文件 | 改前 | 改后 | 净增 | 预算/上限 | 结论 |
|---|---:|---:|---:|---:|---|
| `src/codist/drawing_schema.py` | 1011 | 1011 | +0 | +0（1011 冻结） | 合规 |
| `src/codist/slice_digest.py` | 350 | 362 | +12 | ≤ +12（上限 400） | 合规 |
| `src/codist/drawing_codes.py` | 746 | 746 | +0 | +0（746 冻结） | 合规 |
| `src/codist/worker.py` | 400 | 400 | +0 | ≤ +0（上限 400） | 合规 |
| `src/codist/drawing_relations.py` | 341 | 356 | +15 | ≤ +15（上限 400） | 合规 |
| `src/codist/drawing_arch_pin.py` | 713 | 713 | +0 | 冻结禁改 | 未触碰 |

## 2. 证据命令与结果

### 2.1 目标四套测试（r1 修复后终态复跑）
```powershell
$env:PYTHONPATH="F:\codist\src"
py -X utf8 -m unittest tests.test_slice_digest tests.test_drawing_relations tests.test_worker_entry tests.test_adr_id_format -q
```
- 退出码：`0`
- 关键输出：`Ran 87 tests in 16.659s` → `OK`

### 2.2 全量测试套件（`discover`）
```powershell
$env:PYTHONPATH="F:\codist\src"
py -X utf8 -m unittest discover -s tests -t . -q
```
- 退出码：`1`（r1 阶段实跑：`Ran 3639 tests in 1625.938s`，`FAILED (failures=7, errors=1, skipped=3)`）
- 说明：其中 1 个 error（`tests/test_adr_id_format.py` 调用不存在的 `arch_support.sample_arch()`）已修复并在 2.1 中 87/87 通过；其余 **7 个 failures** 经 2.5 复核全部来自以下 3 处授权写集之外的文件（零其余失败）：
  1. `tests.test_drawing_codes_have_fix.DrawingCodesHaveFixTest.test_document_is_a_projection_of_the_constants (code='E_ARCH_STALE')`（1 fail）：`docs/DRAWING-CODES.md:71` 仍为旧文案，`docs/**` 在 `no_write`。
  2. `tests.test_artifact_closure.FullStageCliTest`（4 fails：`test_01_missing_producer_full_stage`、`test_03_unused_deliverable_full_stage`、`test_exemption_is_a_warning_and_still_registers`、`test_unreachable_ac_non_json_is_coded`）：`tests/test_artifact_closure.py:512-515` 内联 `dry-run.md` 缺 `at:` 行，该文件不在 `order.json["write"]`。
  3. `tests.test_change_dependency_e2e.EntryE2ETest`（2 fails：`test_amend_repair_e2e`、`test_amend_scope_e2e`）：静态夹具 `tests/fixtures/amend-cycle/dispatch/DRW-9002/dry-run.md` 与 `tests/fixtures/scope-change/dispatch/DRW-9004/dry-run.md` 仅含 8 位 `drawing_hash` 前缀且缺 `at:` 行，`tests/fixtures/**` 不在 `order.json["write"]`。

### 2.3 图纸只读检查（`DRW-0024`）
```powershell
$env:PYTHONPATH="F:\codist\src"
py -X utf8 -m codist.drawing check drawings/DRW-0024.md --stage list
```
- 退出码：`0`
- 关键输出：仅既有 2 条 warning（`W_ARTIFACT_UNUSED_EXEMPT`、`W_ORDER_DECLARED_ONLY`），0 block。

### 2.4 环境自检（`codist.doctor`）
```powershell
$env:PYTHONPATH="F:\codist\src"
py -X utf8 -m codist.doctor
```
- 退出码：`0`
- 关键输出：`interpreter: ok (3.12.9)`、`package: ok (0.1.0)`、`repository: ok`、`credentials: set`、`host: ok (credentials: set)`。

### 2.5 写集外 3 个失败模块复核（r2 终态后）
```powershell
$env:PYTHONPATH="F:\codist\src"
py -X utf8 -m unittest tests.test_drawing_codes_have_fix tests.test_artifact_closure tests.test_change_dependency_e2e -q
```
- 退出码：`1`
- 关键输出：`Ran 60 tests in 3.669s` → `FAILED (failures=7)`，7 处断言失败与 2.2 逐条完全一致。

### 2.6 自评审（Codex `gpt-6.2-astra` `high` `read-only`）
- **r1**：
  ```powershell
  Get-Content -Raw -Encoding UTF8 F:\codist\dispatch\M8\REPAIR-03\R05A\review-task-r1.md | codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o F:\codist\dispatch\M8\REPAIR-03\R05A\codex-r1.md -
  ```
  - 退出码：`0`
  - 结论：`P0=0, P1=1, P2=6, P3=1`（其中 P1 为 `worker.py:177` 仓内目录链接绕过受保护子树；3 项 P2 与 1 项 P3 在写集内；3 项 P2 为上述写集外同步项）。
- **r2（修完 r1 P1 及写集内 3 项 P2、1 项 P3 后复审）**：
  ```powershell
  Get-Content -Raw -Encoding UTF8 F:\codist\dispatch\M8\REPAIR-03\R05A\review-task-r2.md | codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o F:\codist\dispatch\M8\REPAIR-03\R05A\codex-r2.md -
  ```
  - 退出码：`0`
  - 结论：写集内 **P0=0, P1=0, P2=0, P3=0**；计入写集外待授权同步项总计 **P0=0, P1=0, P2=3, P3=0**。

### 2.7 变更范围核验（`git diff --stat`）
- 退出码：`0`
- 已修改已跟踪文件（9 个，全部在 `order.json["write"]`）：`src/codist/{drawing_codes.py,drawing_relations.py,drawing_schema.py,slice_digest.py,worker.py}`、`tests/{change_support.py,test_drawing_relations.py,test_slice_digest.py,test_worker_entry.py}`（`200 insertions(+), 20 deletions(-)`）。
- 新增文件：`tests/test_adr_id_format.py`、`dispatch/M8/REPAIR-03/R05A/{review-task-r1.md,codex-r1.md,review-task-r2.md,codex-r2.md,receipt.md,report.md}`。
- `no_write` 路径零修改；未执行任何 Git 提交/重置。
