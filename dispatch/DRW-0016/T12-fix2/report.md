STATUS: done

# DRW-0016/T12-fix2 报告

## 结论

把 `closure._needs_isolation` 从“看 `--root` 是不是夹具”改成“看这条命令会不会写账本/
工作树”，并堵上 r1/r2 评审发现的旁路：

- `DRW-0016/T02/C-04`（`prd confirm --resign`，无 `--root`）现在**一律隔离**；
- 统一入口 `{python} -m codist prd confirm …` 按 `__main__.FORWARD` 归一化后与模块
  入口同键，不再绕过白名单；
- `sources --root . init`、`milestones --root . confirm` 这类“选项在位置参数之前”的
  合法写法能识别子命令；
- argparse 的无歧义缩写（`--w`/`--che`/`--sta`/`--ro`）按实际解析语义判；
- `drawing check` 缺省/full 的隐藏写盘在执行入口隔离（`--stage list` 仍只读）；
- M6 证据里另外两个写入口 `review run`（C-07）与 `review tick`（C-08）一并隔离。

端到端在 `%TEMP%` 整仓副本上跑 M6：**缺口 0**，副本账本 `prd.resigned`
**10 → 10（+0）**，C-04/C-07/C-08 证据条目均 `isolated=true`；开发期红对照（清空
白名单）同一副本为 **10 → 11（+1）** 且夹具 PRD 被改写，证明断言不是空跑。
真实仓库账本全程未被写：仍是 **240 事件 / 10 条 `prd.resigned`**。

最终全量 **2884 tests / OK**（基线 2859 + 新增 25）；9 条证据全部 exit 0；评审
**r1 0/3/1 → r2 0/2/0 → r3 0/0/0**。

## 白名单（写 / 只读）

| 写命令（隔离） | 只读命令（不隔离） |
|---|---|
| `codist init`、`codist.__main__ init` | `prd check`、`arch check`、`milestones check`、`closure check` |
| `prd confirm`、`prd register` | `drawing check --stage list`（`--sta list` 同）、`drawing audit` |
| `arch register`、`arch rebuild`（无 `--dry-run`） | `drawing registry rebuild --check`、`arch rebuild --dry-run` |
| `milestones confirm` | `claims check`、`claims init`（无 `--write`） |
| `closure confirm`（异根；同根由自指判据跳过） | `impact status/diff/check`、`plan --check/--stdout` |
| `sources init` | `review check/status`、`review_debt list/check` |
| `ledger recover`、`ledger rotate`（无 `--root`，保留原判据） | `ledger verify`、`findings`、`rules check` |
| `drawing registry rebuild`（无 `--check`） | `sources check/index/baseline`（无 `--write`） |
| `drawing amend/close/reopen`（**保留原夹具根判据**，见边界） | `prd_revision scan`、`portability check`、`flow check` |
| `review run/request/tick/argue/waive` | `review_placeholder show/check`、`doctor`、`unittest …` |
| `flow dispatch/note`、`review_placeholder wake` | `next`、`scaffold propose`、`evaluate` |
| `claims init --write`、`plan` 裸跑/`--root`（无 `--check/--stdout`） | `--help`（argparse 直接退出） |
| 任何带 `--write` 的命令 | |

白名单只在一处：`closure._WRITE_COMMANDS`，另有 `_WRITE_ONLY_WITH_FLAGS`
（`claims init` 只有 `--write` 才写）、`_WRITE_UNLESS_FLAGS`（裸 `plan` 写，
`--check/--stdout` 只读）、`_READ_ONLY_FORMS`（两个 rebuild 的 `--check/--dry-run`）。
`_needs_isolation` 只查这四张表 + 保留的 `--write` / 无根 `ledger rotate` 两条特例。

## 端到端实际数字

测试 `tests/test_t12fix2_write_isolation.py::MilestoneCheckOnCopyTest`（单跑约 87s）：

- 只在 `%TEMP%` 整仓副本上跑 `closure check --milestone M6 --root <副本>`，**未对真实
  仓库根跑收口**；副本里删除本测试文件，避免将来证据含 `unittest discover` 时递归。
- `actual_exit=0`、`gaps=[]`；
  counts `30 REQ / 35 AC / 71 任务证据 / 35 AC 证据`。
- 副本账本 `prd.resigned`：**before 10 / after 10 / delta 0**。
- 副本里的 `tests/fixtures/audit/resign/PRD-0001.md` 字节不变。
- C-04 条目 `isolated=true`、`actual_exit=0`；C-07（review run）、C-08（review tick）
  也 `isolated=true`。
- 红对照（开发期、在 r1 代码上清空 `_WRITE_COMMANDS` 重跑同一副本）：**10 → 11
  （+1）**，夹具 PRD 被改写——去掉白名单这项断言必红。

## 证据（`dispatch/DRW-0016/T12-fix2/run/`）

| # | 命令 | exit | 输出 | sha256（前 12） |
|---|---|---|---|---|
| 01 | `py -m unittest tests.test_review_closure -v` | 0 | `01-review-closure.out` | `e62775c98aa9` |
| 02 | `py -m unittest tests.test_t12fix_resign_gate -v` | 0 | `02-resign-gate.out` | `4a32d1e5a603` |
| 90 | `py -m unittest discover -s tests -t .` | 0 | `90-unittest-all.out` | `b6b5a8507844` |
| 91 | `py -m codist.plan --check` | 0 | `91-plan.out` | `07c32765d121` |
| 92 | `py -m codist.claims check` | 0 | `92-claims.out` | `e3b0c44298fc` |
| 93 | `py -m codist.drawing registry rebuild --check` | 0 | `93-registry.out` | `9c429deb0465` |
| 94 | `py -m codist.prd check prd/PRD-0001.md` | 0 | `94-prd.out` | `4441c76c521d` |
| 95 | `py -m codist.review_debt check` | 0 | `95-review-debt.out` | `baf70a299bfa` |
| 96 | `py -m codist.doctor --skills` | 0 | `96-doctor.out` | `a3f9d5582505` |

`run/gates.log` 9 行，全部 `exit == expect`，每个 `.out` 的 SHA256 与记录一致；
无手写时刻。`90-unittest-all.out` 记录 **Ran 2884 tests / OK（469.965s）**。
历史轮次保留 `run/gates-r1.log`（r1 代码）、`run/gates-r2.log`（r2 代码）。

## 评审计数

| 轮次 | P0 / P1 / P2 | 处置 |
|---|---|---|
| r1 | 0 / 3 / 1 | P1：统一入口绕过白名单；`drawing check` full 写盘；`sources init`/`flow`/`review_placeholder` 等写入口漏表。P2：`claims init` 预览被误判为写。全部修。 |
| r2 | 0 / 2 / 0 | P1：`sources --root . init` 等“选项在前”写法漏；argparse 缩写（`--sta`/`--w`）漏。全部修（并补 `--ro` 重映射、`ledger rotate` 缩写边界）。 |
| r3 | **0 / 0 / 0** | `codex-r3.md`：可以收口。 |

评审者只读、未跑测试套件；`codex-r1.md`/`codex-r2.md`/`codex-r3.md` 为原始结论。

## 改动文件

- `src/codist/closure.py`：白名单四表、`_command_key`/`_positional_command`、
  `_flag_match`/`_flag_present`/`_option_value`、`_root_argument`、
  `_needs_isolation`、`_drawing_check_writes`、`_needs_isolation_for_execution`、
  `_remap_isolated_argv`、`_run_command` 调用点。
- `tests/test_t12fix2_write_isolation.py`（新建，25 条用例，全部只读）。
- `dispatch/DRW-0016/T12-fix2/`：`run_gates.py`、`review-task-r1/r2/r3.md`、
  `codex-r1/r2/r3.md`、`run/` 证据。

**没有动**：`prd/`、`arch/`、`drawings/`、`ledger/`（真实账本）、`reviews/`、`skills/`、
`src/codist/` 其它模块、既有测试、既有夹具、图纸。

## 已知边界（事实，不粉饰）

1. **`drawing amend|close|reopen` 保留原有夹具根判据**：任务书写的是“原有夹具判定
   保留，但不再必要”，且既有 `tests/test_closure_isolation.py` 的负向用例锁定了
   fixture 之外不隔离（硬规矩不许改既有测试）。M6 证据里没有 drawing 写命令（只有
   `drawing check --stage list`），不影响本次真实收口。**残留风险**：若将来某条证据
   对真实根跑无 `--root` 的 `drawing close/amend`，仍会写真实账本；要彻底收口需允许
   改那批既有负向用例。
2. **`closure confirm` 不带 `--root`**：`_run_command` 在隔离之前先判同根自指
   （`self_skipped=true`、`actual_exit=null`），不会执行也不会写盘；
   `_needs_isolation` 返回 False 是既有测试锁定的兼容行为。
3. **`drawing check` 的 full 形态**：单元谓词 `_needs_isolation` 仍返回 False（既有
   `test_closure_isolation.py` 锁定“check 只读”），但 `_run_command` 用
   `_needs_isolation_for_execution` 把缺省/full 形态隔离；`--stage list` 不隔离。
   真实证据如果跑 full，写的是副本。
4. **`claims init` 预览不隔离**（r2 P2 要求）：只有 `--write` 形态隔离；预览读真实根。
5. **`codist.drawing register` 不存在**：drawing CLI 只有
   `check/audit/close/reopen/amend/registry`，没有为不存在的子命令造白名单项。
6. **非统一入口的实验模块**：`dsh_bridge new` 写的是 DSH 会话配置（不在仓库工作树）；
   `scaffold propose` 只打印；`note` 模块没有 CLI。这些未纳入写命令白名单。
7. **真实仓库根没有跑过** `closure check|confirm`、`prd confirm|register`、
   `arch register`、`milestones confirm`（任务书禁止）；本轮证明的是隔离机制与副本
   行为，不等于 M6 已经收口。
8. **`dispatch/DRW-0016/T12-fix2/codex-r3.md` 的 “另一个未跟踪测试”** 指上一轮
   `tests/test_t12fix_self_closure.py`，不是本轮新增；本轮只新增
   `tests/test_t12fix2_write_isolation.py`。
