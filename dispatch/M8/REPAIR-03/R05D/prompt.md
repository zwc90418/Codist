# R05-D 派工：零行为抽模块（`process_tree` / `worker_prompt` / `worker_budget`）+ 注册时归档（T04b）

你是施工 worker。工作区 `F:\codist`。本轮是**纯搬移 + 两处小新增**，行为必须零变化。

## 背景

`REQ-27` 规定单文件 400 行、到 360 行不得再加；`worker.py` 与 `channel_adapter.py` 都已顶在 400。M9 要在 worker 侧加软预算、预览、静默判定，没有地方落。本轮先把两块搬出去、再补两个 M9 要用的纯函数模块与一个归档助手。

## 任务

### D1 `src/codist/process_tree.py`（新，从 `channel_adapter.py` 搬）

搬走：`ProcessResult`、`_ProcessNotStarted`、`_before_spawn`、`_windows_process`、`_LINUX_OWNER`、`run_process`、以及它们专用的导入（`ctypes`/`signal` 相关在函数内的保持原样）。
在 `channel_adapter.py` 用 `from .process_tree import ProcessResult, run_process` 重新导出（**`channel_adapter.ProcessResult` 必须仍然可用**，`tests/test_channel_adapter.py` 与 `tests/test_worker_entry.py` 直接引用它）。不许改任何一行逻辑、参数、超时与进程树语义。

### D2 `src/codist/worker_prompt.py`（新，从 `worker.py` 搬）

搬走：`_read_block`、`_registered_prd`、`_registered_arch`、`_summary`、`_requirements`、`_linked`、`_code_context`、`_drawing_context`、`_context`。
`worker.py` 里 `from .worker_prompt import _context`（其余若被别处引用也一并 re-export）。**`_protected`、`_snapshot`、`_fingerprint`、`_verify`、`_execute`、`_run` 全部留在 `worker.py` 不动**（`tests/test_worker_entry.py:344` 会 `patch.object(worker, "_snapshot")`）。

### D3 `src/codist/worker_budget.py`（新，纯函数，M9 用）

```python
def budget_exceeded(started_at: str, limit_s: int, *, now: datetime) -> bool
def stall_exceeded(last_activity: str, stall_timeout_s: int, *, now: datetime) -> bool
```
规则：ISO-8601 解析；`now` 必须带时区，`started_at` / `last_activity` 必须带时区，否则 `ValueError`（fail-closed）；`limit_s` / `stall_timeout_s` 必须是非负整数（`bool` 不算整数）；边界取 `>=`（正好到点即算到点）。除这两个函数外**不要**预造别的抽象。

### D4 `src/codist/drawing_archive.py`（新）+ `drawing.py` 一处调用（T04b）

```python
def archive_snapshot(root: str | Path, drawing_id: str, revision: int, source: bytes) -> Path | None
```
规则：目标 `drawings/archive/<id>.rev<rev>.md` 已存在 → 返回 `None` 不重写；不存在 → 同目录临时文件 + `os.replace` 原子写入，内容**逐字节等于** `source`；返回写入路径。
在 `drawing.py` 里 `full`（含 `amend`）成功写入 `drawing.validated` 之后的落盘点，加**一行**调用（`source` 用注册时读到的原始 md 字节）。`drawing.py` 现 **1519 行**，改后必须 **≤1519**：允许合并一处空行/注释来抵消你新增的行。`--stage list` 不许产生任何归档文件。

## 硬规矩

1. **写集**：`src/codist/process_tree.py`、`src/codist/worker_prompt.py`、`src/codist/worker_budget.py`、`src/codist/drawing_archive.py`（四个新文件）、`src/codist/channel_adapter.py`、`src/codist/worker.py`、`src/codist/drawing.py`、`tests/`（新增 `tests/test_worker_budget.py`、`tests/test_drawing_archive.py`，其余测试**只许不改**）、`dispatch/M8/REPAIR-03/R05D/{report.md,receipt.md}`。
   **禁写**：`arch/**`、`docs/**`、`prd/**`、`ledger/**`、`drawings/**`、`dispatch/M8/OPS-LOG.md`、`tests/fixtures/**`。
2. **不许**改 `arch/ratchet.json`、`docs/capability-baseline.json`、`arch/ARCH-0001.md`——新模块登记与能力基线重冻由督导在合并后做。
3. 行为零变化：既有的 `tests/test_channel_adapter.py`、`tests/test_worker_entry.py`、`tests/test_worker_status.py`、`tests/test_drawing*.py`、`tests/test_artifact_closure.py` **一行都不许改**，必须原样通过。
4. 行数目标：`channel_adapter.py` ≤275、`worker.py` ≤310、`drawing.py` ≤1519、三个新模块各自 <400。写完用 `py -X utf8 -c "import pathlib;print(len(pathlib.Path(p).read_text(encoding='utf-8').splitlines()))"` 逐个核对并贴进 receipt。
5. **预期红项**（照实报，不许"修"）：
   - `tests.test_code_capability_trace`：能力基线 459 条 vs 盘上清单新增 3 个文件（督导重冻）；
   - `sources`/`claims` 相关 7 条：工作区未提交的 `reqdiscuss/codist/2026-11-24-m9-supervisor.md` 锚点未判定所致。
   除这两组外，全量必须 **0 failures / 0 errors**。
6. 自评审：**不调用 codex/astra**（操作员 2026-11-24 决定：M9 前暂停逐轮评审，收束后一次性复核）。改为自查清单写进 report：定向与全量测试的真实条数与结论、是否改过既有测试（必须为"否"）、四个文件行数对照、re-export 清单、有没有为了省行删掉注释（若删必须逐条列出并说明为什么不能保留）。
7. 不做 Git 提交、不 `git reset/checkout/clean`。
8. 证据命令：
   ```powershell
   $env:PYTHONPATH="F:\codist\src"
   py -X utf8 -m unittest tests.test_channel_adapter tests.test_worker_entry tests.test_worker_status -q
   py -X utf8 -m unittest tests.test_drawing_archive tests.test_worker_budget -q
   py -X utf8 -m unittest tests.test_artifact_closure -q
   py -X utf8 -m unittest discover -s tests -t . -q
   ```
9. 完工写 `report.md`（首行 `STATUS: done|blocked`，≤1 屏）+ `receipt.md`（逐条命令 + 退出码 + 关键输出 + 行数表）。
