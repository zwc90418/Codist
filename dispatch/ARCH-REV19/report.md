# ARCH-0001 rev19 补审 + 补审记录门消费（HIST-P2-01）

STATUS: done

## 0. 结论先行

- **ARCH-0001 rev19 已有真实 `codist/review@2` 补审记录**：
  `reviews/ARCH-0001.rev19.review.json`，绑定 rev19 注册快照字节、pin=PRD rev33 注册事件值，
  `conclusion=pass`，r5 复核 **P0/P1/P2/P3 = 0/0/0**。
- **补审已按督导 2026-11-17T00:00 裁决改成「证明评审过」而不是「证明通过」**：
  `pass` / `pass-with-notes` / `fail` 三值都消费债务；pin 只要求指向已注册上游且 hash 一致；
  drawing 绑工作稿 `.md` 字节；coverage 仍覆盖注册 scope。
- **12 条历史图纸补审记录已全部消费**：`review_debt check` **exit 0**，
  “25 条，未清 0 条”；`outstanding` 为空；`REVIEW-DEBT` 25 条一条未删。
- **边界外缺口 `ARCH-REV19-P2-01` 已修并 closed**：所有 SHAPE/COVERAGE/UNKNOWN/UNCONSUMED
  都传到 closure；该条 summary 已写清修法与证据。
- **`HIST-P2-01` 未动**（仍 `open`），按督导裁决由督导核销。
- **未改 ARCH/PRD/图纸/账本；未 Git。**

## 1. 裁决后的修订（2026-11-17）

督导推翻了上一版任务书的第 ④ 条与 pins 口径，本轮按新语义改判：

| 旧口径 | 新口径（已实现） |
|---|---|
| `conclusion` 必须是 pass / pass-with-notes；fail 拒 | `pass` / `pass-with-notes` / `fail` **都算已评审**；fail 是真实结论，不阻止消费 |
| pins 必须等于制品自己注册事件的上游 pin | **每个 pin** 指向一个真实注册过的上游版本，且 hash 与该版本注册事件一致；不要求回填历史 pin |
| drawing 绑 `drawings/<id>.rev<n>.json` | drawing 绑注册门实际用的 `drawings/<id>.md`；工作稿机器块 `drawing_hash` 必须与注册事件一致 |
| coverage 覆盖 scope | 保留：drawing = task_ids + 全部 traces 的 REQ/AC；arch = 组件并集（pin-only 空集合法）；prd = 全部 REQ/AC |

**12 条前后状态**：

- 裁决前：`review_debt check` exit 2，12 条 `E_REVIEW_DEBT_UNCONSUMED`（字节绑 `.md` 被判“错”、
  pin 被判“最新”、11 条 fail 被拒）。
- 裁决后：**exit 0，12 条全部消费**；结论分布为 **9 fail / 1 pass-with-notes / 2 pass**
  （r5 独立复算一致）。`outstanding` 从 12 → 0；`REVIEW-DEBT` 仍 25 条。

**`ARCH-REV19-P2-01` 的关闭证据**：

- `retro_debt_problems` / `legacy_debt_problems` 不再按 artifact 形状或 items 是否为空过滤；
  顶层 `/schema`、artifact 缺失/null/非对象、rev 字符串、非空 items 的 COVERAGE 都有
  `review_checks.gates(...)[\"closure\"][\"verdict\"] == \"fail\"` 的测试断言；
- 只保留“裸 `{owner,due}` 占位表”这一既有兼容边界（该形态不是对已注册版本的债务声明）；
- `reviews/P2-DEBT.json` 中该条已 `closed`，summary 记录修法与证据；
- `tests.test_review_debt_retro` **28 tests OK**，定向 **39 tests OK**。

## 2. 评审记录字段与绑定

| 字段 | 值 |
|---|---|
| 记录 | `reviews/ARCH-0001.rev19.review.json` |
| schema / type / mode / stage | `codist/review@2` / `arch` / `delta` / `已完工`（`review_model.axes` 机器值） |
| artifact | `arch/ARCH-0001.rev19.md`，**90022 字节**，sha256 `d1bcb6e4f2e769c083352cb3a9ab00f349748326d96f4f682df2d72f443b4a2f` |
| 上一版 | `arch/ARCH-0001.rev18.md`，89193 字节，sha256 `246fc920e423f828b35f960ff5befc8cb8256fabe146032849de6165d217f1c6` |
| pin | `PRD-0001 rev33`，hash `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5`（= `arch.registered` seq245 的 `payload.prd`） |
| arch_hash | `9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d`（= seq245 `payload.arch_hash`） |
| coverage | `anchors` 15 个 M7 worker 锚点；`req_refs`/`ac_refs`/`tasks` 均为 `[]`（pin-only，合法） |
| findings | `[]`（工具缺口不冒充 ARCH finding） |
| materials | **27 项**，全部 sha256 与盘上一致 |
| conclusion / reviewer | `pass` / `codex-gpt-6-astra-rev19`，`independence_declared=true` |
| at | `2026-11-17T00:25:00+08:00` |
| 记录 sha256 | `c6a84821e55f9efbd4fbfe7ff4c5fbe57a84c870e0600641b55d0ce6ac34d480` |

pin-only 事实：两版机器块除 `prd`/`revision`/`title`/`confirmation` 外逐字相同
（16 组件、97 模块、17 ADR 全同）；PRD rev32→rev33 仅 `revision`/`confirmation` 变，
152 REQ / 178 AC 相同。

## 3. 评审计数（轮次与文件一一对应）

| 轮次 | 文件 | 结论 | 计数 |
|---|---|---|---|
| r1 | `dispatch/ARCH-REV19/codex-r1.md` | fail（仅工具 P2） | P0=0 P1=0 P2=1 P3=0 |
| r2（多轮） | `dispatch/ARCH-REV19/codex-r2.md`（最后一轮） | fail（快照内容哈希缺口） | P0=0 P1=0 P2=1 P3=0 |
| r3 | `dispatch/ARCH-REV19/codex-r3.md` | pass | P0=0 P1=0 P2=0 P3=0 |
| r4 | `dispatch/ARCH-REV19/codex-r4.md` | fail（记录材料/负例 2 P2） | P0=0 P1=0 P2=2 P3=0 |
| r5 | `dispatch/ARCH-REV19/codex-r5.md` | **pass** | **P0=0 P1=0 P2=0 P3=0** |

> **披露**：`codex-r2.md` 在 r2 多轮修复中被同名覆盖多次，历史轮次输出不可恢复；
> 当前 `codex-r2.md` 是 r2 最后一轮。r3 起改用新文件；r4/r5 均各自新文件，未覆盖。

## 4. `review_debt check` 前后差异

| | 会话开始时 | 收尾时 |
|---|---|---|
| exit | 0 | **0** |
| 清单条数 | 25 | **25（未删条目）** |
| `outstanding` | 1（ARCH rev19 placeholder） | **0** |
| findings | 0 | **0**（12 条历史记录已消费） |

12 条历史记录现在满足新补审判据（r5 独立复算）：

- 工作稿 `.md` 字节与 `input.artifact.sha256` 一致；
- 工作稿机器块 `drawing_hash` 与 `drawing.validated` 注册事件一致；
- 每个 pin 的 `(kind,id,rev)` 都有注册事件，hash 与事件一致；
- coverage 覆盖 task_ids 与全部 traces 的 REQ/AC；
- 结论为 9 fail / 1 pass-with-notes / 2 pass，三值都算已评审。

## 5. 被改的 `reviews/REVIEW-DEBT.json` 条目（逐条）

只改了两条的 `reason`/`status`，**一条未删**：

1. **DRW-0017 rev1**：`reason` 的死路径 `reviews/DRW-0017.rev1.review.r1..r9.json` 改为两个真实存在的
   具体路径 `reviews/DRW-0017.rev1.review.r1.json … reviews/DRW-0017.rev1.review.r9.json`。
2. **ARCH-0001 rev19**：`status: placeholder → reviewed`；`reason` 指向
   `reviews/ARCH-0001.rev19.review.json`（pass/0 findings，绑定 90022 字节、pin=PRD rev33）；
   旧 placeholder 保留但不再代表未评审。

其余 23 条未改。`REVIEW-DEBT.json` sha256 = `61ecaccf94f30836d08f84a3ac41d1d122a9fe2a8a66c537c7dd8c541f6b1345`。

## 6. P2 债处置

- `ARCH-REV19-P2-01`：**closed**（本轮唯一获授权关闭的条目），summary 写清修法与证据；
  `P2-DEBT.json` sha256 = `abe2d37be0823b68e203456c8067cf8b21cd82dfafa20f124de9e55f43ff78f9`。
- `HIST-P2-01`：仍 `open`，按督导裁决由督导核销；worker 未动。
- 原有其它七条字段值未改；未删除任何条目。

## 7. 测试与证据

| 命令 | exit | 结果/输出 |
|---|---:|---|
| `py -m codist.review check --type arch --root .` | 0 | `records=ok`（`run/01-review-check.out`） |
| `py -m codist.review_debt check --root .` | 0 | “25 条，未清 0 条”（`run/02-debt-check.out`） |
| `py -m unittest tests.test_review_debt_retro -v` | 0 | **28 tests OK**（`run/03-retro-tests.out`） |
| `py -m unittest tests.test_review_debt tests.test_review_debt_retro -v` | 0 | **39 tests OK**（`run/07-targeted-tests.out`） |
| `py -m codist.arch check arch/ARCH-0001.md` | 0 | 空输出（`run/06-arch-check.out`） |
| `py -m codist.ledger verify --full` | 0 | 空输出（`run/05-ledger.out`；248 事件链） |
| `py -m unittest discover -s tests -t .` | 1 | **2991 tests，1 failure**（`run/04-unittest-all.out`） |

唯一全量失败是 **已知基线红**：
`tests.test_t12fix2_write_isolation.MilestoneCheckOnCopyTest.test_m6_check_adds_no_prd_resigned_to_copy_ledger`
——该测试文件自身注明被全局 P2 债 `HIST-P2-01` 挡住、按验收口径保持红；`HIST-P2-01` 由督导核销，
本轮未改该断言。定向测试与 `review_debt check` 已全绿。

`run/04-unittest-all.out` 已统一为 UTF-8，并把主机绝对路径替换为 `<abs>`（只改路径/编码，
不改退出码与测试结论）；`dispatch/ARCH-REV19/normalize_output.py` 是这次规范化脚本。

## 8. 实现要点（`src/codist/review_debt.py`）

- 独立补审判定：`E_REVIEW_DEBT_UNCONSUMED`（block），入口 `check`/`validate`，默认
  `retro=True`；`review_checks.gates` 的 closure 经 `legacy_debt_problems` 消费
  `retro_debt_problems`。
- 判据：注册快照/工作稿字节、内容哈希（当前与上一版）、每个 pin 的注册事件/hash、
  注册事件 scope、三值结论闭集；无 @2 时 `reason` 证据路径必须真实存在；
  placeholder 合法性与 reviewed 不得只指向占位。
- 失败关闭：账本用 `Ledger.verified_events()`；不可读/不可验证、快照读不出、上一版无注册事件、
  形状错误都转成 `E_REVIEW_DEBT_UNCONSUMED` 或保留为阻塞 SHAPE/COVERAGE 传给 closure。
- `outstanding` 把补审未消费的条目也算未清；现在真实仓库为 0。
- 测试：`tests/test_review_debt_retro.py` 28 条，覆盖 ①–⑥、pin-only、pin 指向已注册上游、
  三值结论、PRD/ARCH/图纸内容哈希、上一版差分基线、账本哈希链损坏、artifact 缺失/null/
  字符串/非对象、空清单/非空清单 COVERAGE、`@1` 回退、placeholder 两条，以及真实仓库
  12 条历史记录已被消费。

## 9. 范围与未触碰

- 写入范围：`dispatch/ARCH-REV19/`、`reviews/ARCH-0001.rev19.review.json`、
  `src/codist/review_debt.py`、`tests/test_review_debt*.py`、`reviews/REVIEW-DEBT.json`
  （仅上述两条）、`reviews/P2-DEBT.json`（追加上一条并关闭 ARCH-REV19-P2-01）。
- **未写**：`arch/`、`prd/`、`drawings/`、`ledger/`、`docs/`、`skills/`。
- **未 Git**：本轮未执行任何 `git` 写命令（不 add/commit/checkout/reset/clean）。
- `arch check` / `ledger verify` 都是只读；`gates.log` 未写，命令输出落 `run/`。

## 10. 下一步

- 督导核销 `HIST-P2-01`；核销后全量 `test_m6_check...` 应转绿（本轮已确认其余全绿）。
- 12 条历史图纸记录已按裁决语义消费；如需重开历史图，仍按 A5 D4 由操作员裁决。
