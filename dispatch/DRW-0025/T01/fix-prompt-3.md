<!-- preflight: task=DRW-0025/T01 drawing=DRW-0025 stage=build write=src/codist/supervisor.py,src/codist/codes.py,docs/DRAWING-CODES.md,tests/test_supervisor_budget.py -->

# 裁定 R3：授权 `fix-only`，修 `codex-r7` 的两条 P2 后收口

你上一轮按规矩停手是对的：独立评审 `codex-r7` 给 `P0=0 / P1=0 / P2=2`，你没有自裁、没有补 `report.md`。
督导**接受这两条 P2**，现在就按 `PROPOSE: fix-only` 授权你修，修完出 `codex-r8` 再落 `report.md`。

## 只许改这四个文件

`src/codist/supervisor.py`、`src/codist/codes.py`、`docs/DRAWING-CODES.md`、`tests/test_supervisor_budget.py`。
其余一切（含 `agents_config.py` 的行数、能力基线、`tests/test_gate_decoupling.py`）**一行都不许动**。

## P2-1：`_Parser` 关掉长选项缩写

- `src/codist/supervisor.py` 顶层 `_Parser(...)` 增加 `allow_abbrev=False`。
- `tests/test_supervisor_budget.py` 增加负例：`check-config --he` 必须 **退 2**、stdout 为空、stderr 含
  `E_FIELD_OUT_OF_RANGE`；同时保留 `--help` 正常退 0、以及 `run` 未实现子命令的拒绝用例。
- 注意：`--he` 是**未登记**参数，不是 `--help` 的别名；不许为了让负例通过而把 `--help` 也一起拒掉。

## P2-2：`E_SUPERVISOR_BUDGET_ACTION` 的 fix 文案与图纸相反

`drawings/DRW-0025.md`（T06 步骤，约 L1731）的合同是：**人工 `--action kill` 即刻回收进程树**；
失联宽限 + `timeout_s` 只约束**无人响应时的自动回收**。当前文案写成「kill 不得绕过失联宽限与 timeout_s 兜底」，
方向反了。请把 `src/codist/codes.py` 里该码的 `fix` 与 `docs/DRAWING-CODES.md` §9.9 的同一句改成：

> 人工 `--action kill` 立即回收进程树；`--action extend` 必须带正整数 `--extra-seconds`；
> 只有无人响应时的自动回收才须同时满足失联宽限与 `timeout_s`。

只改这一段文案，码表其它条目与顺序一律不动（`tests/fixtures/emitted-codes.json` 的 `EDIT_CANDIDATE` 语义也不许改）。

## 验收（落盘到 `run/14-*`、`run/15-*`）

1. T01 的五条 `steps[].run.cmd` 逐字复跑，全部 `exit=0`；
2. `py -X utf8 -m unittest tests.test_supervisor_budget tests.test_agents_config tests.test_gate_decoupling tests.test_drawing_codes_have_fix tests.test_codes_have_fix` → 0；
3. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → 0 且**没有** `W_ARCH_PLANNED_MATERIALIZED`；
4. 独立复审 `codex-r8.md` + `codex-r8.json`，**必须 `verdict=pass` 且 `P0=P1=P2=0`**；若仍非零，继续修到你确认修不动为止，然后 `blocked.md`。
5. **最后**写 `report.md`（`STATUS: done`），逐份引用 `codex-r7.md`、`codex-r8.md`、`run/12-*`、`run/13-*`、`run/14-*`、`run/15-*`，
   并在「已知残留」保留督导指定的那三条（图纸 T06 共享测试文件的 9 条 `E_CREATED_COVERAGE`、
   `test_agents_config` 的宿主隔离修复、全量套件与 12 道门由督导跑）。
