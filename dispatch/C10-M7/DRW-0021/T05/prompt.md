# C10-M7 · DRW-0021/T05：里程碑教学门

你是本仓施工 worker。只做本任务，不改图纸/ARCH/注册表，不写 Git。先读文件，再写 red，再做实现，最后写收据。

## 必读

- `AGENTS.md`
- `drawings/DRW-0021.md` §5「教学门（T05）」、§6、§7
- `prd/PRD-0001.md` REQ-152、AC-177
- `src/codist/closure.py`：`_collect`（收口判定入口）、`check` / `confirm`
- `src/codist/review_debt.py`：`valid_due`、P2 债的 owner/due/status 口径（教学债同形状，不要另造一套）
- `src/codist/arch_impact.py`：`verdict_day`（只读）
- `tests/fixtures/review/p2-debt/closed`：M6 收口夹具，证明教学门不追溯
- `tests/test_worker_contract.py` 现有夹具风格

## 契约

### 1. `src/codist/teaching.py`（新）

导出：

- `TeachingError(code, detail)`：码至少 `E_TEACHING_MISSING`、`E_FIELD_MISSING`、`E_FIELD_OUT_OF_RANGE`。
- `require_increment(milestone, materials)`：
  - 只对 `M7` 及以后生效；`M6` 及更早直接返回空问题（边界由测试证明）。
  - `materials` 形状：
    ```json
    {
      "schema": "codist/teaching@1",
      "milestone": "M7",
      "increments": [
        {"doc": "docs/WORKER.md", "lines": "12-18", "changed_lines": "20-22", "note": "..."}
      ],
      "rerun": {"run_id": "RUN10", "wall_hits": 12, "baseline": true},
      "zero_hits": false,
      "debt": [
        {"id": "T-01", "owner": "supervisor", "due": "2026-12-31", "status": "open"}
      ]
    }
    ```
  - `increments` 非空；每条 `doc` 必须真实存在（相对仓库根），`lines` 必须是该文档内真实存在的行范围（`a` 或 `a-b`，1 ≤ a ≤ b ≤ 行数），`changed_lines` 同样必须落在文档内；`note` 非空。
  - `zero_hits=true` 时允许 `increments=[]`，但必须有 `reviewed_lines`（数组，元素形如 `{"doc":"docs/WORKER.md","lines":"1-5"}`）且每项可核；`zero_hits=false` 时 `increments` 不得为空。
  - `rerun`：`run_id` 非空；`wall_hits` 为非负整数；`baseline=true` 时允许没有 `previous_run`/`previous_hits`（首次里程碑 M7 用冷启动基线）；`baseline=false` 时缺 `previous_run` 或 `previous_hits` 即拒，且 `previous_hits` 必须是非负整数。
  - `debt` 每条必须有 `id`、`owner`、`due`（`review_debt.valid_due`）、`status`；`status` 只允许 `open`/`debt`/`argued`/`closed`/`waived`；收口时只允许 `closed`/`waived`，其余拒绝。owner 不得为空，due 不得为空。
  - 返回问题列表（`list[dict]`，每项含 `code`、`path`、`message`），不直接写账本。
- `load_materials(root, milestone)`：读 `docs/teaching/<milestone>.json`；缺失/不可读/非对象 → 抛 `TeachingError("E_TEACHING_MISSING", ...)`。
- `closure_gaps(root, milestone)`：M6 及更早返回 `[]`；M7+ 读材料并调用 `require_increment`，把问题转成收口 gap：
  ```json
  {"level": "L1", "subject": "teaching:<milestone>", "detail": "<problem message>", "gap": true, "code": "<problem code>"}
  ```
  每条问题一个 gap；没有问题时返回 `[]`。

### 2. `src/codist/closure.py`

- `_collect` 在排序前追加 `teaching.closure_gaps(root, milestone)`；M6 及更早不受影响。
- 不改 `check`/`confirm` 的入口、证据摘要或既有 gap 口径；教学 gap 只进 `findings`/`gaps`，不进 `entries`/digest。
- 不把教学门套到 `M6` 夹具上。

### 3. 测试：`tests/test_worker_contract.py`

追加 `Teaching` 类，`test_c1`…`test_c4` 对应 AC-177/c1…c4：

- c1 缺教学增量 → `require_increment` 返回 `E_TEACHING_MISSING`/`E_FIELD_MISSING`，`closure_gaps` 有 gap；
- c2 踩坑条目的 `doc` 不存在或 `lines` 超出文档行数 → 拒；
- c3 有复跑证据与撞墙计数（baseline=true 首次，或 baseline=false 带上轮对比）→ 通过；
- c4 教学债缺 owner/due 或收口时仍有 open 债 → 拒；全清后通过。

类内另补两条接缝：
1. 首次 `baseline=true` 无 `previous_*` 通过；
2. 后续 `baseline=false` 缺 `previous_*` 拒绝。

再加一条集成测试：在临时根写 `docs/teaching/M7.json`，`closure._collect`（或 `closure.check --json`）的 gaps 包含/不包含教学 gap；用 `tests/fixtures/review/p2-debt/closed` 跑 M6 命令确认不追溯：
```
py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed
```
退出 0。

夹具放 `tests/fixtures/worker/teaching/`；测试用临时根，不写仓库根 `docs/teaching`。断言退出码/问题码 + 文件/账本副作用，不用 `skipTest`、不空断言。

### 4. 收据与证据

- `dispatch/DRW-0021/T05/receipt.md`：逐条命令与退出码、4 条 case 与 M6 夹具的对照、教学债条目与清零记录、M7 冷启动基线（baseline=true）的引用。
- `dispatch/DRW-0021/T05/run/`：C-01 red、C-02 green、C-03 M6 夹具、AC-177/c1…c4、指定回归。日志首行写完整命令。

## 验证

```
py -m unittest tests.test_worker_contract.Teaching
py -m unittest tests.test_worker_contract.Teaching.test_c1   # … c4
py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed
```

指定回归（必须全绿）：

```
py -m unittest tests.test_worker_contract.Types tests.test_worker_contract.PromptDocs tests.test_worker_contract.Stage tests.test_worker_contract.Events tests.test_worker_contract.Budget tests.test_worker_contract.Receipt tests.test_worker_contract.Authority tests.test_worker_contract.SelfReview tests.test_worker_contract.Docs tests.test_worker_contract.Channels tests.test_worker_contract.Lifecycle tests.test_worker_contract.Submit tests.test_worker_contract.Activation tests.test_worker_contract.DryRun tests.test_dispatch_events tests.test_skills_inventory tests.test_m6_review
```

不跑全量、不跑 `arch check`、不写 Git。

## 硬约束

- 教学门只对 M7 及以后生效，M6 及更早口径不变。
- 不得只收「教学已更新」的声明；必须点名文档与真实行，首次 baseline=true，后续必须带上轮撞墙计数。
- 教学债与 P2 债同形状：owner + due，收口前清零，不得自动降级。
- worker 不判定教学是否合格；判定在 `teaching`，材料由督导提交。
- 不改图纸、ARCH、根账本、`reviews/P2-DEBT.json`。
- 只暂存实际改的文件，不 `git add -A`。

最后一行只写 `STATUS: done` 或 `STATUS: blocked`。
