# C10-D4：D-C8-NAIVE-CLOCK-STR 修复（closure 公共边界强制带时区）

## 0. 任务与边界

仓库根 `F:\codist`。本轮修 `docs/TODO.md` 里登记的债
`D-C8-NAIVE-CLOCK-STR`：**直接调用 `closure.check`/`closure.confirm` 时，无时区的 `--now`
被 `datetime.fromisoformat(now).astimezone().date()` 当成本地时间**。CLI 已经拒绝该输入
（`--now` 的 `type=arch_impact.clock_arg`），缺口只在库边界。

**已定的修法（不要再选型）**：在 `closure.check`/`closure.confirm` 的公共入口统一校验时钟，
naive（`utcoffset() is None`）一律拒绝（抛 `ValueError`，文案写清“必须带时区”），
日期统一由 `arch_impact.verdict_day(now, None)` 归一化（它已经做了 `clock_arg` + 本地日换算）。
不要改成“按 UTC 猜”。

硬规矩：
- 不写 Git；不碰 `ledger/` `prd/` `arch/` `drawings/` `reviews/` `milestones/` `docs/`。
- 不跑整仓 `unittest discover`；只跑下面指定的测试模块。
- 不嵌套 `codex exec`（沙箱会 `Access denied (os error 5)`；被拒就写 `blocked.md` 并停，最多重试 2 次）。
- `confirm` 只许在 `tempfile.TemporaryDirectory()` + `tests.test_milestone_close.build_root()` 的临时根上跑。

## 1. 已复核的事实（直接引用）

- `src/codist/closure.py:1002` `check(... *, now: str)`，`:1007`
  `data = _collect(..., today=datetime.fromisoformat(now).astimezone().date())`。
- `src/codist/closure.py:1090` `confirm(... *, now: str)`，`:1106` 同款日期换算。
- `src/codist/arch_impact.py:81` `verdict_day(now, today)`：字符串走 `clock_arg`（`:74`，要求
  `is_iso_at`，即 `tzinfo is not None`），返回 `instant.astimezone().date()`；naive 会抛
  `ValueError`。`closure.py` 已经 import 了 `arch_impact`（见 `:1154`），直接用。
- CLI 现状（实测）：`{python} -m codist.closure check --milestone M7 --now "2026-11-18T20:00:00"`
  退 3；同值在库边界 `closure.confirm` 会退 0 并落一条事件（临时根复现）。
- 现有测试没有锁 closure 的 naive 行为：`tests/test_audit_impact_grant_gate.py` 的 naive 用例
  走的是 `milestones.main`（不是 closure），不受本轮影响。**不要改它**。

## 2. 要做的改动

1. 在 `closure.py` 增加一个私有小函数（或直接在两个入口顶部调用）：
   ```python
   def _verdict_day(now: str) -> date:
       """closure 的判定日：now 必须带时区，naive 一律拒（不按本地时间猜）。"""
       if not isinstance(now, str) or not now.strip():
           raise ValueError("closure 的 now 必须是非空、带时区的 ISO-8601 字符串")
       try:
           return arch_impact.verdict_day(now, None)
       except ValueError as exc:
           raise ValueError(f"closure 的 now 必须带时区的 ISO-8601（{exc}）") from exc
   ```
   - `check`：**在 `_review_debt_gate` 之前**校验（任何路径都不许拿 naive 继续）；
     用返回值替换 `:1007` 的 `datetime.fromisoformat(...)`。
   - `confirm`：同样在 `_review_debt_gate` 之前校验，替换 `:1106`。
   - 同步改两个函数的 docstring（写明 naive 会 `ValueError`）与 `main()` 里 `--now` 的 help
     （现有 help 已写“带时区 ISO-8601”，补一句“无时区直接拒绝，不会按本地时间猜”）。
   - 若 `datetime` 因此不再被使用，处理 import（不要留死 import）。
2. 新增测试 `tests/test_closure_clock.py`（用 `tests.test_milestone_close.build_root` 造临时根）：
   - `check(..., now="2026-11-18T20:00:00")` 抛 `ValueError`，消息含“时区”，且不追加事件；
   - `confirm(..., now="2026-11-18T20:00:00")` 抛 `ValueError`，账本事件数不变（**先记 before**）；
   - `check(..., now="2026-11-18T20:00:00+08:00")` 退 0；
   - `confirm(..., now="2026-11-18T20:00:00+08:00")` 退 0 且事件 +1；
   - `check(..., now="2026-11-18T12:00:00Z")` 可用（`Z` 形式）；
   - `check(..., now="不是时间")` 抛 `ValueError`；
   - 可选：同一时刻 `+08:00` 与 `Z` 的判定日一致（用 `verdict_day` 直接断言，证明没有本地日漂移）。
3. 不改 `run_cases`（它只把 `now` 传给 gates，不做日期换算）；在 report 里写一句“未动 run_cases 的理由”。

## 3. 允许 / 禁止改动的文件

- 允许：`src/codist/closure.py`、`tests/test_closure_clock.py`（新建）。
- 允许改（仅在测试必须随语义更新时）：`tests/test_closure*.py`。
- 禁止：其它任何文件（尤其 `tests/test_audit_impact_grant_gate.py`、`docs/`、账本、图纸、ARCH、PRD）。

## 4. 证据落盘（`dispatch/C10-D4/run/NN-*.out`）

每条含命令、退出码、关键输出：
1. `01-baseline-tests.out`：改动前
   `{python} -m unittest tests.test_closure_idempotent tests.test_closure_isolation tests.test_milestone_close -v`
2. `02-closure-clock-tests.out`：改动后新增测试模块（`-v`）
3. `03-targeted-after.out`：改动后同一组基线模块（证明没回归）
4. `04-cli-naive.out`：`{python} -m codist.closure check --milestone M7 --now "2026-11-18T20:00:00"`（期望退 3）
5. `05-cli-aware.out`：同命令 `--now "2026-11-18T20:00:00+08:00"`（M7 有 gap，记录退出码与原因）
6. `06-lib-repro.out`：临时根上 naive `check`/`confirm` 抛 `ValueError`、事件数不变的实测
7. `07-git-diff.out`：`git diff --stat` 与 `git diff`（只读，不要提交）

## 5. 交付

- `dispatch/C10-D4/report.md` 格式照 `dispatch/C9-A/report.md`：标题、根因与改动、证据表、
  `git diff --stat`、未决项、`STATUS: done|blocked`。
- 自评审：写 `dispatch/C10-D4/review-task-r1.md`，尝试
  `Get-Content -Raw dispatch\C10-D4\review-task-r1.md | codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/C10-D4\codex-r1.md -`
  → 预期 `os error 5`，写 `blocked.md` 后停；**评审由督导在外层发**，不要反复重试。
- `report.md` 只能在自评审尝试落盘后写；`report.md` 末尾写明 `STATUS` 与卡点。
