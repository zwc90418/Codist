<!-- preflight: task=DRW-0025/T02 drawing=DRW-0025 stage=build write=src/codist/supervisor.py,src/codist/supervisor_loop.py,tests/test_supervisor_loop.py,docs/capability-baseline.json,tests/test_capability_claim_binding.py,tests/test_code_capability_trace.py,tests/test_supervisor_budget.py,dispatch/DRW-0025/T02/ -->

# 裁定 R2（T02）：停止评审轮次，按范围分层收口

你已连跑四轮自评审（r1 `P1=3` → r2 `P1=5` → r3 `P1=2` → r4 `P1=2`），**每轮都长出新的 P1，且都落在图里
没写的加固面上**（目录重建竞态、硬链接/FIFO、junction、根身份在配置读取期间的 TOCTOU、
备份尾部重复、stop 归因覆盖）。这属于**评审范围外扩**，不是本任务没做完。按 K=2 不收敛规则，督导裁定如下。

## 1. 只再修一条：`tests/test_supervisor_loop.py:340`

r4 的 P2「全局 `os.open` 模拟在 POSIX 先拦截取锁时的根目录打开，产生 `E_FIELD_OUT_OF_RANGE`，
没有到达心跳临时文件创建」是**测试自身的 mock 范围缺陷**，属本轮范围，请修好（收窄 mock 到心跳临时文件
创建这一步，别 `patch` 全局 `os.open` 的所有调用；断言不许放松）。

## 2. 其余 r1–r4 findings 一律判「范围外」，但必须逐条留痕

请新建 `dispatch/DRW-0025/T02/known-risks.md`，逐条列出 r1–r4 里**未被采纳**的 findings，每条给四列：

| 列 | 内容 |
|---|---|
| id | `R1-1`、`R2-3` …（轮次 + 该轮序号） |
| 判据 | 引用图里 T02 的 `steps[].expect` / `expected[]` / `must_not[]` 或 PRD `AC-198` 的哪一条，说明**为什么它要求的行为不包含**这条 finding |
| 现状 | 代码现在实际怎么处理（一两句，别辩解） |
| 归属 | `M9b/M10 加固待办`（owner=supervisor，due=2026-12-31） |

已经修掉的 r1–r4 findings **也要列**，在「归属」写 `已修（rN）`。**不许**把范围外写成「不存在」或「无所谓」。

## 3. 然后直接收口

- **不再跑 `codex-r5`**；`report.md` 用 `codex-r1..r4` 四份结论 + `known-risks.md` 作为评审证据，
  `STATUS: done`，并明确写一行：`评审收敛：否（4 轮，范围外 findings 见 known-risks.md；督导裁定 M9b 加固）`。
- 复跑并落盘：`C-01…C-04`、`05-targeted.out`、`06-arch-check.out`（`py -X utf8 -m codist.arch check arch/ARCH-0001.md`，
  要求 0 findings 且无 `W_ARCH_PLANNED_MATERIALIZED`）、`07-five-modules.out`
  （`py -X utf8 -m unittest tests.test_supervisor_loop tests.test_supervisor_budget tests.test_agents_config tests.test_code_capability_trace tests.test_capability_claim_binding`）。
- 不许改 `src/codist/review.py`、`src/codist/review_channel.py`、`tests/test_review_run_path.py`（那是督导另一条线）；
  若 `tests.test_agents_config` 出现调用次数差异，照实记录，不要改它。
