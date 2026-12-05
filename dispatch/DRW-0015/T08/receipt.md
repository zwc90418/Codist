# DRW-0015 T08 收据 — M5 集成验证与计划再生一致性

- 图纸：`DRW-0015` rev2（seq188）；任务 T08（integration，无独占 AC；复跑 AC-126 收口）。
- 执行时间：2026-11-07；`py -3`；`$env:PYTHONPATH=F:\codist\src`。
- 原始命令/退出码：`dispatch/M5/D2/logs/e2e.log`、`tasks-final.log`、`gates.log`；
  全量原始输出：`dispatch/M5/D2/logs/full-suite.log`。

## 1 七个入口 e2e

| step | 命令 | 实际退出码 | 摘要 |
|---|---|---|---|
| C-01 | `py -3 -m codist.next` | **0** | `阶段: dispatch`，唯一动作 `派工 DRW-0015/T01…` |
| C-02 | `py -3 -m codist next --preflight --json` | **0** | JSON `schema=codist/next-preflight@1`，`missing=[]`，`blocked_by` 非空 |
| C-03 | `py -3 -m codist init demo` | **0** | 空临时目录生成 8 个目录 + `OWNERS.json`；`ledger/` 空 |
| C-04 | `py -3 -m codist --help` | **0** | `init/next/prd/claims/impact` 全部出现 |
| C-05 | `py -3 -m codist prd confirm prd/PRD-0001.md` | **0** | 临时副本里 `已确认（未改动）`，字节不变 |
| C-06 | `py -3 -m codist.claims init --write` | **0** | 临时副本 1217 条 `未改动`，字节不变 |
| C-07 | `py -3 -m codist.impact prd-candidates prd/PRD-0001.md` | **0** | `PRD 候选集：requirements=0 acceptance=0` / `两版 PRD 的 REQ/AC 无变化` |

## 2 全量离线测试

- 命令：`py -3 -m unittest discover -s tests -t .`
- 实际退出码 **0**；`Ran 2260 tests in 312.365s` / `OK`；无 skip。
- 基线 2147 条，本轮新增 113 条（新测试文件 + 逐项反例）。
- 原始输出：`dispatch/M5/D2/logs/full-suite.log`。

## 3 全门禁

| 门禁 | 命令 | 退出码 | 摘要 |
|---|---|---|---|
| PRD | `py -3 -m codist.prd check prd/PRD-0001.md` | **0** | 10 条 `E_AC_UNREACHABLE`（warn，M6 范围），无 blocking |
| ARCH | `py -3 -m codist.arch check arch/ARCH-0001.md` | **0** | 无输出 |
| 里程碑 | `py -3 -m codist.milestones check` | **0** | 无输出 |
| 计划 | `py -3 -m codist.plan --check` | **0** | `docs\PROGRESS.md 与派生结果一致` |
| 来源 | `py -3 -m codist.sources check --prd prd/PRD-0001.md` | **0** | `codist：全部章节都有判定` |
| 条款 | `py -3 -m codist.claims check --prd prd/PRD-0001.md` | **0** | 无输出 |
| PRD 升版 | `py -3 -m codist.prd_revision scan` | **0** | `pass` |
| 影响面 | `py -3 -m codist.impact check` | **0** | `记录可用：…rev22__ARCH-0001.rev8.json（等级 none）` |
| 可移植 | `py -3 -m codist.portability check --all` | **0** | `清理 0 处，冻结 69 处` |
| 账本 | `py -3 -m codist.ledger verify --full` | **0** | 无输出 |
| 评审债 | `py -3 -m codist.review_debt check` | **0** | `评审债务清单可用：17 条，未清 17 条` |
| 图纸 list | `py -3 -m codist.drawing check --stage list drawings/DRW-0015.md` | **0** | `pass`（严格门，未加 `--no-strict`） |

## 4 plan --write / --check

- 在 `%TEMP%` 的完整最小副本（prd md + REGISTRY + drawings md + REGISTRY +
  docs/plan.milestones.json + ledger）执行 `plan --write`，退 **0**；再跑 `--check`，
  退 **0** 且 `与派生结果一致`；生成的 `docs/PROGRESS.md` 与真实仓库提交字节相同。
- `tests/test_m5_progress.py` 为此用例；`tests/test_m5_integration.py` 为七入口；
  `tests/test_m5_gates.py` 为五条门禁（各退出 0，`Ran 5 tests`）。

## 5 写盘边界

- `init` / `prd confirm` / `claims --write` / `plan --write` 只在临时副本执行；
  真实仓库只跑只读命令。
- 真实 `reqdiscuss/codist/claims.json`：运行前后 sha256
  `875a35f4569fa0e6b762758e4111e0c92cbe62457e6e6a873f71cba22214b457`；
  `git diff --exit-code -- reqdiscuss/codist/claims.json` 退出 0。
- 未改 `ledger/**`、`prd/**`、`arch/**`、`drawings/**`、`docs/**`、`reviews/**`、
  `reqdiscuss/**`、`arch/impacts/**`。
