STATUS: done

# FIX-PRDFIRST：PRD 首图评审门（`prd_revision.review_gate`）认 `codist/review@2`

## 结论

`@2` 报告现在走机器可核的等价判据：`review_checks.gates` 判结论/字节绑定/P0–P3，
`coverage.req_refs` / `coverage.ac_refs` 逐项覆盖**已注册** PRD 机器块的全部 REQ/AC。
legacy 记录原路径原判定。自评审 r1 `0/1/5` → r2 `0/0/3` → r3 **pass `0/0/0`**。

真实仓库 `reviews/PRD-0001.rev33.review.json` 直接喂给新的 `@2` 分支：**0 findings**
（证据 `dispatch/FIX-PRDFIRST/run/04-real-rev33-gate.log`）。没有跑
`drawing check drawings/DRW-0020.md` / `DRW-0021.md`。

## 改了什么（file:line）

只改两个文件。

`src/codist/prd_revision.py`

| 位置 | 内容 |
|---|---|
| `:809` | `_review_fix_hint`：该门的两条 fix（补 @2 覆盖 / 补 legacy 记录） |
| `:823` | `_registration_fault_hint`：注册表/账本/快照损坏的恢复路径 |
| `:833` | `_registration_missing_hint`：PRD 版本未注册时先 `prd register` |
| `:842` | `_body_fault_hint`：`prd/<id>.md` 字节读不到时先恢复字节 |
| `:850` | `_registered_prd_machine`：只读 `prd/<id>.rev<n>.json` 的 `machine`；核同文件 `prd_hash`，再与 `review_store.registered_content_hash` 交叉核对（快照自洽但与注册事实不同也拒） |
| `:899` | `_machine_refs`：从已注册机器块取全部 REQ/AC id |
| `:907` | `_coverage_gap_findings`：逐项核 `coverage.req_refs` / `coverage.ac_refs`，缺项报 `E_DECISION_INCOMPLETE`（既有码） |
| `:950` | `_is_gate_coverage_duplicate`：只去重 gate 的“没有被 coverage 覆盖”同事实项，类型/格式错误仍透出 |
| `:966` | `_review2_gate_findings`：`@2` 唯一入口；注册事实读取失败/未注册/快照损坏分别给出可执行的 block |
| `:1107` | `review_gate`：`@2` 分支（`:1177`–`:1180`）；legacy 分支不变 |
| `:1153` | 缺记录 `E_DECISION_MISSING` 只追加两条 fix，保留原文“没有独立评审记录” |

`tests/test_prd_first_picture_gate.py`

- `:248` 测试类；t1 `:266`、t2 `:279`、t3 `:309`、t4 `:323`、t5a `:335`、t5b `:348`、t6 `:669`。
- 额外回归：t1b `:367`（工作稿改小、仍按注册快照范围核）、t2b `:392`（少 AC）、
  t2c `:421`（artifact id/rev）、t2d `:442`（bytes_len）、t2e `:458`（coverage 坏类型）、
  t2f `:481`（gates 抛异常）、t2g `:501`（gates 坏返回）、t2h `:522`（失败项全被归并仍 block）、
  t2i `:543`（快照损坏≠未注册）、t2j `:572`（未注册）、t2k `:591`（注册表坏=读失败）、
  t2l `:605`（`coverage.req_refs/ac_refs=1`）、t2m `:635`（注册内容二次读取 OSError）、
  t2n `:654`（注册版本集合读取 RuntimeError）。
- 共 21 个用例，全部在临时根里现造 PRD 正文/快照、假 registry/ledger、reviews；
  不碰真实 `ledger/`、`prd/`、`reviews/`、`drawings/`。

## t1–t6 结果（真跑）

| 用例 | 结果 |
|---|---|
| t1 `@2` pass + coverage 覆盖全部 REQ/AC → 放行，`gates` 恰好调用 1 次 | pass |
| t2 coverage 少一条 REQ → 拒绝，码仅 `E_DECISION_INCOMPLETE` 家族 | pass |
| t3 `conclusion=fail` → 拒绝 | pass |
| t4 `input.artifact.sha256` 与 PRD 字节不符 → 拒绝（`E_REVIEW_RECORD_STALE`） | pass |
| t5a legacy 记录 → 放行；t5b legacy 缺 `blind_extraction` → 拒绝 | pass |
| t6 已有已注册图钉住该 PRD 版本 → 整段跳过（无记录也不报） | pass |

## 验收命令

| 命令 | 结果 |
|---|---|
| `py -m unittest tests.test_prd_first_picture_gate` | **exit 0 / 21 tests OK**（`run/01-newtests.log`） |
| `py -m unittest tests.test_drawing_check tests.test_drawing_relations tests.test_drawing_arch_pin` | **exit 1**：`ModuleNotFoundError: tests.test_drawing_check`；仓库只有 `tests/test_drawing_checks.py`（复数），没有单数文件。这是命令/文件名不匹配，不是代码失败（`run/02-targeted-exact.log`） |
| 同上但用实际存在的 `tests.test_drawing_checks` | **exit 0 / 71 tests OK**（`run/02b-targeted-existing.log`） |
| `py -m unittest discover -s tests -t .` | **2940 tests, 17 failures**（`run/full-suite.log`），逐条归因见下 |
| `py -m unittest tests.test_review_record tests.test_prd_review_waiver tests.test_req_atomicity tests.test_blind_extraction tests.test_hidden_requirements tests.test_req_architecture_fit` | **exit 0 / 75 tests OK**（`run/05-legacy-tests.log`） |
| `py -m codist.doctor --skills` | **exit 0**；32 条 `{python} -m codist.*` 引用全部被工具支持（`run/03-doctor.log`） |

## 全量 17 条失败逐条归因（与本改动无关）

全量日志中没有出现本门新增文案（`fix（二选一）` / `注册事实不可核` / `coverage 只能对` / `REQ-81`），
17 条都是真实仓库状态或他人改动造成：

| # | 失败用例 | 归因 |
|---|---|---|
| 1 | `test_artifact_review...test_every_registered_artifact_has_review_evidence` | 该 helper 只认 legacy 顶层 `artifact`；rev33 是 `@2`，DRW-0016/0019 rev4 也没有 legacy 证据。真实状态/旧判据，非本门 |
| 2 | `test_artifact_review...test_every_prd_revision_is_confirmed_by_the_operator` | rev32 的 `confirmed_by=agent` 没有像 rev29 那样登记历史例外 |
| 3 | `test_audit_fixes...test_c6_pass_with_notes_registrable` | 它自带的 `@2` 夹具仍是旧字段（`artifact`/`review_id`/`round`/`issues`，`stage=S3`），过不了当前 `review_schema`；在 `review_gate` 之前就拒 |
| 4 | `test_cli_exit...test_clean_copy_commands_succeed`（`codist.plan --check`） | `E_PROGRESS_STALE`：`docs/PROGRESS.md` 与当前 plan/PRD 不一致 |
| 5–6 | `test_contract_e2e...test_each_entrypoint_exits_expected`（EP-02/EP-04） | EP-02：历史图仍钉 rev17/22/31，`prd_revision scan` 报 `E_PRD_HASH_MISMATCH`；EP-04：历史 review 记录里有绝对盘符路径 `E_PORT_PATH` |
| 7 | `test_contract_e2e...test_first_line_matches_entrypoint` | 同 EP-02 的 `E_PRD_HASH_MISMATCH` 首行 |
| 8 | `test_contract_e2e...test_plan_check_is_green` | `E_PROGRESS_STALE` |
| 9 | `test_drawing_codes_have_fix...test_document_is_a_projection_of_the_constants`（`E_DRY_RUN_OPEN`） | `docs/` 里的 fix 文案与 `drawing_codes` 常量漂移 |
| 10 | `test_install_clean_env...test_editable_install_then_plan_write_and_check` | 生成文档按 152 REQ，仓库生成物是 139 REQ（rev33 升版后未重生成） |
| 11 | `test_install_clean_env...test_plan_check_is_green` | `E_PROGRESS_STALE` |
| 12 | `test_m5_gates...test_plan_check` | `E_PROGRESS_STALE` |
| 13 | `test_m5_progress...test_write_then_check_matches_real_progress` | 同 #10，152 REQ vs 139 REQ |
| 14 | `test_next_stage...test_real_root_starts_the_m6_drawing_after_m5c_closed` | 真实根当前是 M7，测试期望 M6 |
| 15 | `test_owner_handover...test_six_shared_modules_follow_the_handover_chain`（`ledger_core`） | DRW-0021 已声明 `ledger_core` 属主；测试仍期望 DRW-0016/T03（DRW-0021 不是本 worker 写的） |
| 16 | `test_portability...test_all_is_clean_and_frozen_count_is_not_zero` | 历史 review 记录（含 rev33/DRW-0021）里有绝对盘符路径 |
| 17 | `test_t12fix2_write_isolation...test_m6_check_adds_no_prd_resigned_to_copy_ledger` | 在真实根副本上跑 M6 收口 exit 2：当前真实状态是 M7/rev33，收口前置不满足；不是本门 |

补充：同一仓库上一份全量日志 `.tmp-full-gate-final.log`（00:51）是 **2895 tests / 21 failures**，
失败类别相同（`E_PROGRESS_STALE`、install 生成物、portability、M6 收口）；本轮 2940 tests / 17 failures
没有出现本门相关的新失败。上一轮出现过的 `test_m6_review.test_c4` 本轮未复现（真实根/顺序敏感）。

## 自评审计数

| 轮次 | 结论 | P0/P1/P2 | 落盘 |
|---|---|---|---|
| r1 | fail | 0 / 1 / 5 | `dispatch/FIX-PRDFIRST/codex-r1.md` |
| r2 | fail | 0 / 0 / 3 | `dispatch/FIX-PRDFIRST/codex-r2.md` |
| r3 | **pass** | **0 / 0 / 0** | `dispatch/FIX-PRDFIRST/codex-r3.md` |

- r1 P1：快照自洽不等于注册事实 → 已接 `review_store.registered_content_hash`。
- r1 P2：coverage 坏类型、gates 坏形状/异常、`/coverage*` 过滤过宽、注册读取失败被当未注册、
  测试覆盖不足 → r2 全部修复。
- r2 P2：二次读取异常逃逸、故障恢复提示、`coverage.req_refs=1` 测试缺口 → r3 归零。
- 评审者只读；没有跑测试套件，没有写文件。

## legacy 兼容如何保持

- 分支条件只有 `record.get("schema") == review_schema.SCHEMA`（`:1177`）；
  `codist/prd-review@1`、`codist/review@1` 等继续走原来的
  `artifact` + `atomicity` / `architecture` / `architecture_novice` / `capabilities` /
  `blind_extraction` 判定，一行未改。
- 缺记录 message 只追加 fix 后缀，原文“没有独立评审记录”仍保留（`:1153`），
  `tests.test_review_record` 的旧断言不受影响。
- t5a/t5b 锁定 legacy 放行/拒绝；t6 锁定“已有已注册图钉住该 PRD 版本 → 整段跳过”。
- 全量套件中 legacy 相关既有测试没有因本改动新增失败。

## 边界与观察

- 只写了：`src/codist/prd_revision.py`、`tests/test_prd_first_picture_gate.py`、
  `dispatch/FIX-PRDFIRST/**`。没有写 `ledger/`、`prd/`、`arch/`、`reviews/`、`drawings/`、
  `docs/`、`scripts/`、`.git`。
- **没有 Git 操作**：未 `add` / `commit` / `checkout` / `reset` / `clean`。
- 没有跑 `drawing check drawings/DRW-0020.md` / `DRW-0021.md`；只直接调用
  `_review2_gate_findings` 读真实 rev33 报告做了一次只读验证（0 findings）。
- 全量套件运行期间观察到真实 `ledger/current.jsonl` / `drawings/REGISTRY.json` 有并发写入
  （`seq246/247` DRW-0020/0021 `drawing.validated`、`seq248` plan rev23 `milestones.confirmed`）。
  本 worker 没有执行写账本/注册表的命令（代码与测试都只读或临时根），未回滚、未追加任何事件。
- 验收命令里的 `tests.test_drawing_check` 在仓库中不存在（实际是复数 `test_drawing_checks`）；
  按实际文件跑是 71 tests OK。若要严格按单数命令验收，需要先有 `tests/test_drawing_check.py`，
  不在本 worker 写权内。
