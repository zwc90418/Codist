# DRW-0011 rev2 施工报告

STATUS: done

## 结论

DRW-0011 已从 rev1 / `codist/drawing@6` 重出为 **rev2 / `codist/drawing@7`**：rev1 补审的
5 条 findings（P1×2 + P2×3）逐条真修，`@7` 首次注册门槛的 83 条探针 finding 分 4 批清零；
`check --stage list` exit 0（0 finding），隔离副本 `check --stage full` exit 0（0 finding），
评审记录 pass / 0 finding。**本 worker 没有注册、没有写账本、没有 Git 写操作**；督导已在
真账本上完成注册（`drawing.validated` seq268，`drawing_hash` 与本稿一致）。

| 项 | 值 |
|---|---|
| `drawing_hash` | `1d8be3febe3028f1c5b5bad4a078db2379a11117cd9716470ca3c7f3d9cc2972` |
| md 字节 sha256 / 长度 | `41d794626245ca659cd4fdc0dd0912ed2ccfc16f39188d2a7c7459e3d545170f` / `48542` |
| 上游 pin | PRD rev33 `133accf1…c29a5`；ARCH rev19 `9377c816…cef2d` |
| 评审记录 | `reviews/DRW-0011.rev2.review.json`：`codist/review@2`、delta、`已出图未开工`、pass、0 findings |
| 注册（督导执行） | `drawing.validated` seq268，`at=2026-11-18T03:33:06+08:00`，`prd=rev33`，`revision=2` |
| 自评审 | r1 pass-with-notes（P0/P1/P2=0，2 条 P3）→ r2 **pass**（P0/P1/P2/P3=0） |
| 检查 | list exit 0；review check exit 0；隔离副本 full exit 0 / 0 findings |
| 干跑 | 17/17 步实跑一致；13/13 条 wiring 负例实跑一致；G-1…G-8 全部处置 |
| 全量套件 | 3038 tests：**1 条持久失败（已在本轮修复）+ 2 条并发写账本锁瞬态**（见下与「注册后基线」） |

## 5 条 findings

| # | 级别 | 修法 |
|---|---|---|
| F-01 | P1 | 13 条 wiring 逐条绑 `negative.error_code` + `negative_case`；入口边用参数负例，内部边改行为负例（死路/闭集外码/已收口再派工/重复 note/闭集外 max_bytes），W-08/09 标 `shared-by-design` 并给理由 |
| F-02 | P1 | T02 新增 C-03：坏阶梯表走真实 CLI 入口，断言退出 2 且 `issues[0].code=E_BLOCK_CODE_INVALID`；同步进 X-03 与 `done_when.evidence` |
| F-03 | P2 | T04 `must_not` 拆两条（worker post 不进督导本轮 poll 队列 / 督导 poll 5 秒内独立接手），AC-15 人工断言同口径 |
| F-04 | P2 | `service.may_depend_on=["domain"]`、`must_not_depend_on=["cli","io"]`，与 ARCH rev19 机器块一致；13 条边无 service→io；ARCH 未改 |
| F-05 | P2 | `原子 rename` 全部改成实现一致的 `os.link`（D-01/D-03/X-01/concurrency/module） |

## `@7` 迁移清零

| 批 | findings | 主要组成 |
|---|---|---|
| 0（督导探针） | 83 | `E_STEP_INTENT` 48、`E_WIRING_NO_NEGATIVE_CODE` 13、`E_DELIVERABLE_INDEX` 8、`E_CREATED_COVERAGE` 6、`W_WIRING_NEGATIVE_REUSED` 5、`E_PRD_HASH_MISMATCH` 1、`E_ARCH_STALE` 1、`E_PLACEHOLDER_MISSING` 1 |
| 1（rev2 一次写入） | 13 | `E_PRD_HASH_MISMATCH` 5（traces.prd）、`E_STEP_CONSUMES_BEFORE_PRODUCE` 4、`E_TYPE_MISMATCH` 2、`E_DRY_RUN_OPEN` 1、`E_PLACEHOLDER_MISSING` 1 |
| 2（traces/索引/kind 修正） | 2 | `E_DRY_RUN_OPEN` 1、`E_PLACEHOLDER_MISSING` 1 |
| 3（rev2 干跑落盘） | 1 | `E_PLACEHOLDER_MISSING` 1 |
| 4（评审记录落盘） | **0** | list `pass` / exit 0 |

## 全量套件

最终一次（注册后、`run/03-unittest-all.out`）：**3038 tests，2 failures + 1 error**。

| 失败 | 性质 | 归因 |
|---|---|---|
| `test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings` | 持久（**已在「注册后基线」修复**） | 该测试用「PRD rev17 世界」过滤当前工作树，rev2 钉 rev33 被过滤掉，`codist.dispatch/flow_model/note` 在 rev17 世界里没有生产者；按督导指示补 rev1 归档快照 + 在测试里复原 rev17 世界后转绿（`run/08-review-record.out`） |
| `test_contract_e2e.RealRepoE2ETest.test_two_drawings_pass` | 瞬态 | `drawing check DRW-0002 exit=4` / `E_LEDGER_BUSY`：并行会话正持账本锁；单独重跑通过 |
| `test_m5_gates.GatesTest.test_plan_check` | 瞬态 | `E_LEDGER_BUSY: 另一个写者正持有账本锁`；单独重跑通过 |

更早的两次全量运行（`03-unittest-all.early.out` 注册前 10 条、`03-unittest-all.mid.out`
注册瞬间 3 条）的失败都在 `run/06-current-attribution.out`、`run/07-post-register-attribution.out`
里逐条归因：rev2 未注册期间的 registry/派生面不一致随 seq268 注册与并行测试更新转绿；
`docs/PROGRESS.md` 的 `E_PROGRESS_STALE` 随重派生转绿；`test_drawing_arch_pin` 的失败对象
是 DRW-0004（并行 A① 会话），与本图无关。**没有任何一条是 rev2 代码/图纸回归。**

> 本环境有多个并行 worker 同时写账本，全量套件里有 2 条 `E_LEDGER_BUSY` 属并发瞬态，
> 单写者状态下重跑通过。全量套件由督导跑；本 worker 只跑下面两个过滤文件。

## 登记项（不是 finding）

`E_FLOW_DEAD_END`/`E_BLOCK_CODE_INVALID` 是 `flow_model` 的真实拒绝码，但不在
`code_registry.KNOWN_REJECT_CODES`；`note.py` 没有 E_* 码表。6 条相关负例用行为命令证明边，
`error_code` 取已登记同义码，真码写在 `negative_case` 与 T01/T02 的 expected。把 flow/note
码表并入 `code_registry` 需改 `src/codist/*`，不在本轮写权内。

## 边界

- 真仓库只跑 `--stage list`；`--stage full` 只在 `%TEMP%\codist-drw11-full` 副本里跑
  （`run/04-full-copy.out`，注册前后各一次，均 exit 0 / 0 findings；留档为注册后那次）。
- 本 worker 未注册、未写 `drawings/REGISTRY.json`、未写 `ledger/`；注册（seq268）由督导在
  真账本上完成。`docs/PROGRESS.md`、`tests/test_contract_e2e.py`、`tests/test_drawing_arch_pin.py`
  的改动来自督导/并行会话，不是本 worker。
- 按督导 03:33 后的指示，本 worker 额外只写了两处事实更新：
  `drawings/archive/DRW-0011.rev1.md`（rev1 逐字节归档快照）与
  `tests/test_review_record.py`（rev17 世界里复原 rev1 的那三行，断言未改）。
- 未写 `prd/`、`arch/`、`drawings/DRW-0011.md`（已注册内容）、其它图纸、债务 JSON、
  `docs/PROGRESS.md`；`gates.log` 未手工写入。
- 未 Git 写命令；评审记录落盘后 `drawings/DRW-0011.md` 与 `dispatch/DRW-0011/dry-run.md`
  未再改动一个字节。

逐条处置见 `dispatch/A1-DRW-0011/receipt.md`。

## 注册后基线（督导 2026-11-18 03:33 之后，seq268）

注册事实让两条硬编码 rev1 世界的测试基线过期；只做事实更新，不放宽断言：

1. **`test_contract_e2e.py` 的 historical 名单**：`historical: 2 张已收口图` → `1 张`，
   `for drawing_id in ("DRW-0011", "DRW-0015")` → `("DRW-0015",)`，并在注释里写明
   「DRW-0011 升 rev2 钉 rev33 后退出名单，从 2 张降到 1 张」。这两处在督导 03:33 那次
   编辑里已在工作树生效（`git diff -- tests/test_contract_e2e.py` 可复核，
   `tests/test_contract_e2e.py:288-293`），本轮逐行核对后复跑。
   **这是注册事实带来的基线更新，不是放宽断言**：名单从两张变成一张是 rev2 钉了 rev33 的
   直接后果（DRW-0011 已不在「仍钉旧 PRD 的已收口图」里）。
   `py -m unittest discover -s tests -p "test_contract_e2e.py" -t .` →
   **exit 0，Ran 14 tests，OK**（`run/07-contract-e2e.out`）。
2. **PRD rev17 世界（本 worker 补）**：
   - 新增 `drawings/archive/DRW-0011.rev1.md`：`git show HEAD:drawings/DRW-0011.md` 的逐字节
     快照（`35848` 字节，sha256 `3be0224e30bf9c1dbc38e57b96b6d9cf41903bd6fb8fa793e040a1bfc55832bf`），
     解析确认 `revision=1` / `codist/drawing@6` / `prd.rev=17` / `arch.rev=3`（沿用
     `drawings/archive/DRW-0001.rev25.md`、`DRW-0004.rev5.md` 的惯例）。
   - `tests/test_review_record.py` 的 `test_real_root_with_real_record_has_zero_findings` 在
     拷贝 drawings 后，若归档快照存在就把 `drawings/DRW-0011.md` 复原成 rev1（带一行注释），
     其余断言一字未改。
   - 过滤跑：`py -m unittest discover -s tests -p "test_review_record.py" -t .` →
     **exit 0，Ran 14 tests，OK**（`run/08-review-record.out`）。
   - 全量套件按督导指示不再由本 worker 跑。
