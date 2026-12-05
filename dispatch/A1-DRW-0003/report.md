# DRW-0003 rev17 施工报告（A①-6）

**STATUS: done**（图纸、评审记录、@7 迁移、注册门验证均完成；全量套件仍有外部/测试基线缺口，见 §6）

## 1. 结论

- `drawings/DRW-0003.md` 已是 **`codist/drawing@7` / rev17**，`drawing_hash=3f0cdfaf…`，
  `confirmation.at=2026-11-17T20:27:29+08:00`；页首只声称 `REQ-56` / `AC-72`。
- 8 条补审 findings（F-01…F-08）逐条真修；@7 的 112 条初始缺口清零。
- `reviews/DRW-0003.rev17.review.json`：`codist/review@2`、`mode=delta`、`stage=已出图未开工`、
  `pass-with-notes`、**0 findings**；`review check` 与 `drawing check --stage list` 均 pass。
- 督导已在真账本注册 rev17（**seq261**，`drawing_hash=3f0cdfaf…`）；本 worker **没有注册、没有 Git、没有写账本**。

## 2. 8 条 findings 处置

| # | 处置 | 证据 |
|---|---|---|
| F-01 | W-07 改指 `tests.test_ledger_core_closure.MilestoneClosedContractTest.test_worker_is_refused_and_the_denial_is_recorded`；worker 被拒、`E_CAPABILITY`、`capability.denied` 留痕 | `tests/test_ledger_core_closure.py:109` |
| F-02 | T03 C-01 的 `discover -p "test_closure_*.py"` 真跑六种情形（缺口/冻结/未知里程碑/输入缺失/证据退出码/重复收口），并断言 malformed 拒绝的 stderr 首行 `E_REVIEW_DEBT_SHAPE:` + `fix:`；C-03 保留码表/文档一致性 | `dispatch/A1-DRW-0003/tools/test_closure_*.py` |
| F-03 | T07 C-04 改 `{python} -m unittest discover -s tests -t .` | `run/full/05`、`run/03` |
| F-04 | T07 C-05 用 `test_ledger_unchanged.py` 在 e2e 前后比较事件条数/HEAD 内容/文件哈希，并跑 `verify --full` | `run/full/07-c05.out` |
| F-05 | 页首与 scope 一致：只收 `REQ-56` / `AC-72`，`REQ-73`/`AC-92` 归 DRW-0004 | `drawings/DRW-0003.md:3-5` |
| F-06 | T01 `must_not` 收窄为“不得为新事件另造类型名/别名与自由文本枚举”，不再禁止机器块出现 `milestone.closed` 字面量 | 机器块 `tasks[0].must_not[2]` |
| F-07 | W-05 负例换成 `test_confirm_refuses_gaps_without_writing`：缺 manual 记录 → confirm 退 2、`E_MILESTONE_NOT_READY`、账本无事件 | `run/dryrun2/T07-C-05` 同命令 |
| F-08 | `closure=service`、`drawing=cli`、`checklist=domain`、`prd_revision=service`；补真实注册入口 EP-04（full），W-09 EP-04→`drawing#frozen_guard`；冻结实现直接扫事件，删除 W-15 假边；W-11 接 `prd_revision#check_milestone`、W-13 接 `declarations#check` | 机器块；`tests.test_milestone_frozen` |

## 3. @7 迁移与结构

| 项 | 数量 | 说明 |
|---|---:|---|
| 步骤 | 26 | 23 个既有 + C-03（六种行为/码面）/C-05（账本比较）/C-08（EP-04 full 复跑）；全部 `do/intent/expect`，green |
| 交付物 | 24 | 全部 `infrastructure{owner,reason}`；新增 `test_milestone_close`/`test_contract_closure_e2e` 的共同创建顺序、4 个既有回归测试、`test_ledger_recover` |
| wiring | 13 | 负例全部带 `error_code`；无复用警告 |
| 入口 | 3 | EP-01 / EP-02 / EP-04（EP-03 纯外部消费，@7 无法表达外部符号归属，已移除） |
| pin | PRD rev33 `133accf1…` / ARCH rev19 `9377c816…` | 与账本 seq244/245 一致 |

初始 `@7` 探针 112 条（69 step intent / 18 deliverable / 13 negative code / 7 created coverage /
1 unreachable / 1 reused / 1 PRD / 1 ARCH / 1 placeholder）已全部清零；清零过程见 `dispatch/A1-DRW-0003/probe/`。

## 4. 评审

六轮 codex（`gpt-6-astra`、`high`、只读、不跑测试）：

| 轮 | 结论 | findings |
|---|---|---:|
| r1 | fail | 6（P1×5 + P2×1） |
| r2 | fail | 4（P1×3 + P2×1） |
| r3 | fail | 4（P1×3 + P2×1） |
| r4 | fail | 3（P1×2 + P2×1） |
| r5 | fail | 1（P1） |
| r6 | **pass-with-notes** | **0** |

记录：`reviews/DRW-0003.rev17.review.json`（4189 B；`artifact.sha256=68238c18…`、`bytes_len=77037`）。
`py -m codist.review check --type drawing --root .` → `records=ok`，exit 0。

## 5. 自检

| 命令 | 结果 |
|---|---|
| `drawing check --stage list drawings/DRW-0003.md` | **pass**，exit 0（`run/01-check-list.out`） |
| `review check --type drawing --root .` | **records=ok**，exit 0（`run/02-review-check.out`） |
| `%TEMP%` 副本 `drawing check --stage full drawings/DRW-0003.md` | **pass**，exit 0；副本 ledger seq261 注册 rev17（`run/full/01-full.out`） |
| 副本再跑 full（C-08 幂等） | **pass**，exit 0（`run/full/02-c08-idempotent.out`） |
| C-05 账本前后比较（真仓 seq262 时点） | **exit 0**（`run/full/07-c05.out`） |
| C-06/C-07（M1 历史命令，副本） | **exit 2**：`ARCH-REV19-P2-02` P2 债未关闭，拒绝收口（`run/full/03/04`）；未写事件 |
| 全量 `unittest discover -s tests -t .` | **未绿**：未注册快照 3018 条 / 14F；已注册副本 3018 条 / 20F（`run/03`、`run/full/05`、`run/full/06`） |

## 6. 缺口（不在本 worker 写边界）

1. **全量套件不绿**：未注册快照 14F。与本轮直接相关的一条是
   `tests/test_drawing_arch_pin.py::test_registered_drawings_stay_clean(drawing='DRW-0003')`
   仍把 DRW-0003 的 schema 期望写成 `codist/drawing@6`，@7 迁移后应为 `@7`；其余为
   DRW-0001/0002 rev 漂移、decision/contract/plan/progress 等外部失败。测试文件不在本轮写边界，
   需由督导在注册轮更新测试基线后复跑。
2. **C-06/C-07** 被 `reviews/P2-DEBT.json` 的 `ARCH-REV19-P2-02`（P2）拦住；需关闭该债或走 override，
   才能验证 M1 历史命令。
3. **并发写者**：施工期间真账本被外部推进到 seq262（DRW-0001 rev29 seq260、DRW-0003 rev17 seq261、DRW-0001 rev30 override seq262）；
   `drawings/DRW-0003.md` 在 19:40:42 曾被回滚成 rev16，已重建。

## 7. 边界声明

- **本 worker 没有注册**；真账本 seq261 是督导按任务书注册的 rev17。
- **没有 Git 写操作**。
- **没有写账本**：本 worker 的 `ledger_unchanged` 在 seq262 时点前后比较通过；真账本的 260/262 是外部事件。
- 新增/修改只在：`drawings/DRW-0003.md`、`dispatch/DRW-0003/dry-run.md`（只追加）、
  `dispatch/A1-DRW-0003/**`、`reviews/DRW-0003.rev17.review.json`；未写 `prd/`、`arch/`、`tests/`、
  其它图纸、债务 JSON。
- 全量套件运行曾在真仓触发 `docs/PROGRESS.md` 的 `--write` 测试（测试隔离缺陷）；最终证据改用 `%TEMP%` 快照，
  未用 Git 回滚该生成物。
