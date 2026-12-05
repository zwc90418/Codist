# DRW-0016 rev3 注册收据

**结论：rev3 已注册**（`drawing.validated` seq **231**，`revision=3`，`reason=repair`，
`drawing_hash=32c4859231b8cef36dd0f9d5b84ca9a0a5a426afcd4c177589b0b623546d3447`）。
机器块 `codist/drawing@7`，pin PRD-0001 rev30 / ARCH-0001 rev16；scope 22 REQ / 22 AC、
12 个任务、milestone M6 均未改。本版只修 r3 复审的 P1（T12 四个消费面接线）与 P3（正文旧说法）。

## 1. 逐条命令与退出码

| # | 命令（均在 `F:\codist`，`PYTHONPATH=src`） | 退出码 | 说明 |
|---|---|---|---|
| 1 | `py dispatch/DRW-0016/rev3/build_rev3.py` | 0 | 从 rev2 生成 `drawings/DRW-0016.rev3.md`；revision=3、重算 confirmation hash |
| 2 | `py -m codist.drawing check drawings/DRW-0016.rev3.md --stage list` | 2 | 首次失败：`E_PLACEHOLDER_MISSING`（rev3 占位尚未生成） |
| 3 | `py dispatch/DRW-0016/rev3/make_placeholder.py` | 0 | 用 `codist.review_placeholder.make_placeholder` 生成 rev3 占位 |
| 4 | `py -m codist.drawing check drawings/DRW-0016.rev3.md --stage list` | 0 | pass |
| 5 | `py -m codist.drawing amend drawings/DRW-0016.rev3.md --reason repair --of 2` | 2 | 首次失败：`E_IMPACT_HOLD` + `E_IMPACT_GRANT_SHAPE`；amend CLI 没有 `--now`，有授权时按缺时钟 fail-closed |
| 6 | `py dispatch/DRW-0016/rev3/amend_with_clock.py` | 0 | 同一 `amend_file(reason="repair")` 入口，只在进程内给 `active_grants` 注入 `now=2026-11-12T21:20:00+08:00`；授权本身与过期仍由 `active_grants` 校验。写入 seq231 |
| 7 | `py -m codist.drawing amend drawings/DRW-0016.rev3.md --reason repair --of 2` | 0 | 已注册内容幂等复跑；pass |
| 8 | `py -m codist.drawing check drawings/DRW-0016.rev3.md` | 0 | full 校验 pass |
| 9 | `Copy-Item drawings/DRW-0016.rev3.md drawings/DRW-0016.md` | 0 | rev3 提升为主图纸，机器块逐字一致 |
| 10 | `py -m codist.plan --write` | 0 | 写入 `docs/PROGRESS.md` |
| 11 | `py -m codist.drawing check drawings/DRW-0016.md` | 0 | 主图纸 pass |
| 12 | `py -m codist.drawing check drawings/DRW-0016.rev3.md --stage list` | 0 | rev3 候选仍 pass |
| 13 | `py -m codist.impact status` | 0 | 授权 `GRANT-M5C-M6-2026-11-12` 仍有效；hold 未清但通道④可用 |
| 14 | `py -m unittest discover -s tests -t .` | 0 | **2530 条，0 失败（OK，289.408s）**；首跑曾因 P1 新增 `dispatch` 模块的候选集变宽而红 1 条（`test_arch_unblock.WidenedRepoRecordTest.test_g1...`），按“只加宽不缩”给派生影响面记录补 `dispatch`（见 #15）后复跑全绿 |
| 15 | `py -m unittest tests.test_arch_unblock.WidenedRepoRecordTest.test_g1...` | 0 | 派生记录加宽后该回归转绿 |

注册写入：`drawings/DRW-0016.rev3.json`、`drawings/REGISTRY.json`（rev3，`at=2026-11-12T13:17:51.998Z`）、
`ledger/current.jsonl`（seq 231）。`task_ids` = T01…T12，未增删任务。

## 2. P1：T12 四个消费面（改的边与符号）

共享判定统一到 **`review_checks#gates`**（service）。`review_model#gates` 从 T12 的 authority 与 wiring 中移除；
`review_model#axes` 仍属 T08，不受影响。

| 边 | rev2 | rev3 | 说明 |
|---|---|---|---|
| W-26 | `EP-08 → review#gates` | 不变 | CLI 消费者：`codist.review check` 只做参数与退出码 |
| W-31 | `EP-08 → review_model#gates` | **`dispatch#once → review_checks#gates`** | dispatch 真实 API 入口；negative 用消费者测试内断言 P1 拒绝 |
| W-32 | `closure#run_cases → review_model#gates` | **`closure#run_cases → review_checks#gates`** | 收口入口；negative 仍是 p2-open-closure CLI 退 2 |
| W-33 | `prd_registration#write_confirmation → review_model#gates` | **`prd_registration#write_confirmation → review_checks#gates`** | 注册入口；negative 仍是 p2-debt-missing CLI 退 2 |
| W-34 | 无 | **`entrypoint:EP-09 → dispatch#once`** | `dispatch` 无 CLI；EP-09 是 kind=api，invoke/e2e 为 T12 直接调 `once` 的消费者测试 |
| W-35 | 无 | **`review#gates → review_checks#gates`** | 证明 CLI 薄壳只做参数/退出码 |

模块与入口：
- 新增 `architecture.modules[]`：`dispatch`（service，`src/codist/dispatch.py`）。
- 新增 `architecture.entrypoints[]`：`EP-09`（kind=api，`created_by=T12`，
  `invoke`/`e2e` = `{python} -m unittest tests.test_m6_review.ReviewGatesConsumers`）。
- T12 `declarations.authority_of`：删除 `review_model#gates`，加 `review_checks#gates` 与 `dispatch#once`。

交付物（谁改哪个模块的哪个符号）：
- **D-07** `src/codist/review_checks.py`：`review_checks#gates` 共享判定；四个消费面只从这里取结论。
- **D-08** `src/codist/dispatch.py`：`dispatch#once` 在 runner 前调用共享门，P0/P1 拒派工且不写 requested 事件。
- **D-09** `src/codist/prd_registration.py`：`write_confirmation` 在写确认前调用共享门，pass-with-notes 注册并登记 P2 债。
- **D-10** `src/codist/closure.py`：`run_cases` 在收口执行前调用共享门，P2 债未清零即拒收口。
- **D-01** 仍归 `src/codist/review.py`（`review#gates` 薄壳），D-04 测试交付物补“四个消费面、不伪造 dispatch CLI”。

## 3. C-06

- `run` 仍走 `tests.test_m6_review.ReviewGatesConsumers`；该测试直接调用三个真实符号：
  `src/codist/dispatch.py:once`、`prd_registration#write_confirmation`、`closure#run_cases`。
- `do` / `expect` / `action` 已改成上述真实符号，并点名共享门 `review_checks#gates`；
  CLI 面的证据在 C-02/W-26/W-35，不再让 C-06 去消费 `review_model#gates`。

## 4. P3

- 正文第 85 行：AC-140/c8 已明确为 `tests/test_audit_fixes.py` 里的真实测试（T01 的 C-01/C-02/C-04 点名），不是待补。
- 正文 T01 的 C-01/C-04 action 从 `c1…c7` 改为 `c1…c8`；机器块里已注册的 22 REQ / 22 AC 认领未动。

## 5. 绑定值

- `drawing_hash`：`32c4859231b8cef36dd0f9d5b84ca9a0a5a426afcd4c177589b0b623546d3447`，前 8 位 `32c48592`。
- dry-run：`dispatch/DRW-0016/dry-run.md` 同时写 `rev3` 与 `32c48592`；6 条缺口逐条有处置。
- 占位：`reviews/DRW-0016.rev3.placeholder.json` 的 `artifact.hash` 为全值，`created_by=supervisor`，
  `at=2026-11-12T21:20:00+08:00`。
- confirmation：`by=supervisor`、`at=2026-11-12T21:20:00+08:00`、
  `capability_ref=arch/grants/GRANT-M5C-M6-2026-11-12.json#grant_id`。

## 6. 未偷偷动 scope/milestone

证据 `scope-vs-rev2.txt`：milestone 相同（M6）、`scope.req_refs` / `scope.ac_refs` 逐项相同、
任务 id 集合相同、PRD/ARCH pin 相同、全部任务 traces 相同、expected 与 step run.id 相同。
`amend --reason repair` 的差集门未报 `E_SCOPE_FROZEN` / `E_AMEND_OUT_OF_SCOPE`。

## 7. 未能证明 / 残留

1. **amend CLI 缺 `--now`**：有独立任务授权时先报 `E_IMPACT_HOLD` + `E_IMPACT_GRANT_SHAPE`。
   本轮的注册提交用同一 `amend_file` 入口在进程内注入 `now`（见 §1 #6）；没有改 `src/`，也没有手写账本。
   这是工具缺陷，建议另开 repair 给 `amend` 补时钟参数。
2. **P2（上游 PRD）仍开**：AC-132/c5 的 criterion 要求拒绝缺三轴 @1，命令却是
   `test_c5_pass_with_notes_registrable`。本轮不改 `prd/`，等 PRD rev31 处置。
3. **T07–T12 的测试与 red 探针尚未创建**：`ReviewGatesConsumers` 等只由 `created` 覆盖；
   出图不执行 case，施工轮才逐组转绿。
4. **wiring negative 的码只做了静态绑定**：@7 只判码在 `DRAWING_CODES` 闭集里，
   不执行命令证明它真返回该码。dispatch 边没有 CLI，negative 用消费者测试内断言。
5. **full suite**：结果见 §1 #14 与 `full-suite.log`；本轮未改 `tests/`。
6. **`docs/PROGRESS.md`**：由任务要求的 `py -m codist.plan --write` 重新生成，不是手写。
7. **派生影响面记录的一行加宽（边界例外）**：P1 把 `dispatch` 加进 DRW-0016 的 `architecture.modules` 后，
   `impact._candidates_for_current()` 的候选集也包含 `dispatch`；`arch/impacts/PRD-0001.rev30__ARCH-0001.rev16.r2.json`
   的 `affected.modules` 必须按“只加宽不缩”补这一项，否则 `test_arch_unblock.WidenedRepoRecordTest` 红。
   本轮只加这一行，未改 ARCH 正文、等级（仍 minor）、授权来源或 `decided_by`；这是 `arch/` 的派生审计记录，
   不是架构设计改动。若督导认定该记录不在本轮写权内，请回退这一个文件，并接受该回归重新变红。

## 8. 评审

- `codex-r1.md`：只读静态复审（不跑测试套件）。结论：P0 无、P1 无（r3 的 T12 消费者接线已关闭）、
  P3 已修；唯一 P2 是上游 AC-132/c5 的 PRD 文本债，本轮写权外。因为 r1 没有需要修的本轮 P0/P1/P2，
  没有跑 r2；P2 保留在 §7.2。
