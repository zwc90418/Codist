# G1 只读评审（第 1 轮）

你是只读评审者。仓库 `F:\codist`，HEAD `a432d47`，工作树里有本轮改动（未提交）。
**不要运行任何测试套件**（会挂死）；只读代码、diff、记录与测试。

## 本轮目标

让 REQ-98 通道④（operator 独立任务授权）在真实命令里可用，并把
`arch/impacts/PRD-0001.rev30__ARCH-0001.rev16.json` 的 `affected` 按 PRD 候选集加宽。

主要改动：
- `src/codist/arch_impact.py`：新增 `now_iso()` / `clock_arg()`；被 hold 时把授权不可用的
  findings（过期/坏形状/缺时钟）一并报出。
- `src/codist/closure.py`：`check`/`confirm` 增加 `--now`，缺省系统时钟；`check` 也报告
  `E_IMPACT_HOLD`；`_impact_hold_findings` 注入 `now`。
- `src/codist/drawing.py`、`src/codist/drawing_checks.py`：`drawing check --now` 沿
  `check_file → validate_machine → run_checks → check_impact_gate → check_hold` 传递。
- `src/codist/impact.py`：`status`/`check` 缺省系统时钟；非法 `--now` 退 3。
- `docs/capability-baseline.json` + 两个测试：新增两条 `--now` 能力（claimed_by AC-119）。
- `tests/test_arch_unblock.py`：新增 8 条测试（闭包 CLI、图纸路径、非法时钟）。
- 新记录 `arch/impacts/PRD-0001.rev30__ARCH-0001.rev16.r2.json`（revision 2，level minor）。

## 请逐条回答（这是评审题目）

1. 加时钟后有没有把 fail-closed 改成 fail-open？过期授权、坏形状授权、没有
   `arch/grants/` 三种情况必须仍然挡住。请指出具体判据与测试是否覆盖。
2. `--now` 有没有在 CLI 与 domain 之间形成第二套时间源？domain 层是否还有读系统时钟
   的路径？`None` 时钟的 fail-closed 语义是否保留？
3. 记录加宽是否**只加宽**（现有集合 ∪ PRD 候选集，没有缩项）？`level` 是否仍由工具
   保持为 `minor`（不是手改等级）？`revision/at/decided_by/capability_ref/evidence`
   是否满足任务要求？
4. 新增测试是否真的能在回退后变红？请针对关键接线（closure 传 now、drawing 传 now、
   hold 报错、记录加宽）判断哪一条测试会在回退时失败；指出没有回归保护的缺口。

## 输出格式

先给结论（P0/P1/P2/P3 计数与一句话），再按严重度列问题。每条包含：
- 严重度（P0 阻断 / P1 应修 / P2 建议修 / P3 记录）
- 文件:行
- 问题与可执行修法
- 是否已在测试里有回归保护

不要修改任何文件，不要 `git commit`。
