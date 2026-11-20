# DRW-0021/T02 施工收据

AC-167 的 7 项、AC-168 的 11 项、3 项接口接缝和 239 项指定回归全部通过。注册采用进程内状态转换，正式注册仍由既有注册器负责。P2 接收由督导在 `reviews/P2-DEBT.json` 落账，并用账本 `note.closed` 关联 worker 的 `note.recorded` 移交。

## 命令与退出码

从仓库根执行。Windows `py` 未发现已安装解释器，实跑使用 Python 3.12.9。下表每个 `-m unittest` 参数均可接在此命令前缀后执行。日志首行含完整命令，traceback 的工作区路径已转为相对路径。

```powershell
$env:PYTHONUTF8='1'; $env:PYTHONPATH='src'
& "$env:LOCALAPPDATA/Programs/Python/Python312/python.exe" -m unittest <测试名>
```

| 证据 | 测试名 | 退出码 |
|---|---|---:|
| `run/C-01.out` | `tests.test_worker_contract.Lifecycle` | 1，7 个 `AssertionError` |
| `run/C-02.out` | `tests.test_worker_contract.Lifecycle` | 0，7 项 |
| `run/C-03.out` | `tests.test_worker_contract.Submit` | 1，16 个 `AssertionError`，含 c10 的子用例 |
| `run/C-04.out` | `tests.test_worker_contract.Submit` | 0，14 项 |
| `run/seams.out` | `tests.test_worker_contract.Submit.test_review_type_mismatch` `tests.test_worker_contract.Submit.test_missing_receipt` `tests.test_worker_contract.Submit.test_requested_config_mismatch` | 0，3 项 |
| `run/regression.out` | 下列指定回归 | 0，239 项 |

```powershell
& "$env:LOCALAPPDATA/Programs/Python/Python312/python.exe" -m unittest tests.test_worker_contract.Types tests.test_worker_contract.PromptDocs tests.test_worker_contract.Stage tests.test_worker_contract.Events tests.test_worker_contract.Budget tests.test_worker_contract.Receipt tests.test_worker_contract.Authority tests.test_worker_contract.SelfReview tests.test_worker_contract.Docs tests.test_dispatch_events tests.test_skills_inventory tests.test_m6_review
```

架构接缝修复后单独执行 `tests.test_worker_contract.Authority`，退出 0，9 项。指定回归再次覆盖 monkeypatch 后由 doctor 读到 `worker_runtime.worker_events` 并保留该 finding 路径。

## AC-167 阶段与生命周期

| 判据 | 单条测试名 | 退出码与观察结果 |
|---|---|---|
| c1 | `tests.test_worker_contract.Lifecycle.test_c1` | 0，讨论无报告提交，`review=not_applicable` |
| c2 | `tests.test_worker_contract.Lifecycle.test_c2` | 0，PRD 缺报告得 `E_SUBMIT_NO_REVIEW` |
| c3 | `tests.test_worker_contract.Lifecycle.test_c3` | 0，跳讨论得 `E_STAGE_SKIP`，管理两阶段各可独立通过 |
| c4 | `tests.test_worker_contract.Lifecycle.test_c4` | 0，提交后改字节得 `E_REVIEW_RECORD_STALE` |
| c5 | `tests.test_worker_contract.Lifecycle.test_c5` | 0，提交、签署、转换到注册态。提前签署或注册均得 `E_STAGE_SKIP` |
| c6 | `tests.test_worker_contract.Lifecycle.test_c6` | 0，签署只变更 `confirmation`，原对象及文件快照保持一致 |
| c7 | `tests.test_worker_contract.Lifecycle.test_c7` | 0，`completed` → `reviewing` → `accepted`。缺报告得 `E_SUBMIT_NO_REVIEW`，尝试越级得 `E_STAGE_SKIP` |

单条日志对应 `run/AC-167-c1.out` 至 `run/AC-167-c7.out`。`run/AC-167-c4.out` 记录实际字节的 SHA-256。

- 评审及首次提交绑定 `c134c55b7de22faa747662761cffa0dfac7728cbd5ea58972a2198055e97f842`。
- 修改后的文件为 `fd827cdffb2f08fa5593658237d65748211f5e9d5bab8a6c0355b55ec0179ff2`。

## AC-168 提交门

| 判据 | 单条测试名 | 退出码与观察结果 |
|---|---|---|
| c1 | `tests.test_worker_contract.Submit.test_c1` | 0，缺报告得 `E_SUBMIT_NO_REVIEW` |
| c2 | `tests.test_worker_contract.Submit.test_c2` | 0，P1 未清得 `E_SUBMIT_OPEN_FINDING` |
| c3 | `tests.test_worker_contract.Submit.test_c3` | 0，讨论持收据豁免评审 |
| c4 | `tests.test_worker_contract.Submit.test_c4` | 0，账本中未裁决的 `finding.disputed` 得 `E_SUBMIT_DISPUTED` |
| c5 | `tests.test_worker_contract.Submit.test_c5` | 0，worker 豁免得 `E_CAPABILITY`，恰追加一条 `capability.denied`。督导豁免仅作用于指定 finding 且受有效期限制 |
| c6 | `tests.test_worker_contract.Submit.test_c6` | 0，报告哈希与文件不同得 `E_REVIEW_RECORD_STALE` |
| c7 | `tests.test_worker_contract.Submit.test_c7` | 0，外部 findings 携带未清 P0 得 `E_SUBMIT_OPEN_FINDING` |
| c8 | `tests.test_worker_contract.Submit.test_c8` | 0，直接落入表的匹配 P2 缺督导接收，得 `E_SUBMIT_OPEN_FINDING` |
| c9 | `tests.test_worker_contract.Submit.test_c9` | 0，督导接收后放行。重放不会增加事件或改写表 |
| c10 | `tests.test_worker_contract.Submit.test_c10` | 0，漏请求、owner 或 due 得 `E_FIELD_MISSING`，未知 finding 得 `E_FIELD_OUT_OF_RANGE` |
| c11 | `tests.test_worker_contract.Submit.test_c11` | 0，已移交但督导未接收得 `E_SUBMIT_OPEN_FINDING`，worker 尝试接收得 `E_CAPABILITY` |

单条日志对应 `run/AC-168-c1.out` 至 `run/AC-168-c11.out`。测试逐条检查临时制品、真实 `Ledger` 事件和债表副作用。

`run/AC-168-c9.out` 记录同一临时账本的两条证据。

- 移交事件 `ledger/current.jsonl` seq 4 为 worker 的 `note.recorded`，当时 `reviews/P2-DEBT.json` 的 `items=[]`，SHA-256 为 `f4ac6d5096f9417e8346cbdddc3c528e934ee7b8ee7132c43a85c1640fe87957`。
- 接收事件 `ledger/current.jsonl` seq 5 为 supervisor 的 `note.closed`，`cause_seq=4`。落账后的 `reviews/P2-DEBT.json` 含 `P2-submit-fixture`、`fixture-maintainer`、`2026-12-15`，SHA-256 为 `2e11dee30af3594a14bca3802b1c1a6edf9ebca04527e808987f98bb2b5a8af2`。

三条接缝各自断言拒绝码及快照一致。报告类型错配得 `E_WORKER_KIND_MISMATCH`，缺收据得 `E_FIELD_MISSING`，收据摘要与请求配置不一致得 `E_RECEIPT_CONFIG_MISMATCH`。

只读独立评审执行 `run/review-attempt.out` 所列命令，退出 1。沙箱拒绝 Codex app-server 初始化（Windows error 5），评审结论待具备该权限的施工会话生成。

## r2 修复

| 评审项 | 修复与验收证据 |
| --- | --- |
| P1-1 | 报告 findings 与 worker 自述分开处理。自述已清需要匹配的账本处置。全量 P2 都要移交，有效督导豁免只排除对应 id。新增 `test_closed_external_p2_still_requires_request_and_acceptance`、`test_reviewer_resolution_authenticates_external_closure`、`test_p2_waiver_exempts_only_matching_id_until_expiry`。 |
| P1-2 | 移交键包含磁盘报告和每条规范化 finding 的摘要。申请核对 id、severity、artifact、summary 及可选摘要。同一 id 的不同 finding 拒绝。新增 `test_p2_acceptance_binds_report_and_finding`、`test_p2_rejects_mismatched_request_and_ambiguous_id`，`Submit.c9` 核对移交键实值。 |
| P1-3 | 督导指定并校验债表行，提交门核对 finding 身份与未清状态。`Submit.c9` 证明改派 owner/due 后放行，`Submit.c10` 证明申请缺任一字段时拒绝。 |
| P1-4 | `Submit.c11` 用 worker actor 调 `accept_p2`，债表与账本快照完全一致。新增 `test_worker_cannot_append_p2_acceptance`，直接追加 `note.closed` 被拒绝，债表不变，账本唯一新增事件为既有规则要求的 `capability.denied`。 |
| P1-5 | 通过成功的 `dispatch.ended` 及对应请求推导阶段，`Lifecycle.c3` 先证实自报前序无效，再在写入讨论派发流水后提交 PRD。代码验收核对同 dispatch 的督导 reviewing note，`Lifecycle.c7` 证实缺 note 或只有 worker note 都被拒绝。正路径被账本能力规则阻塞。 |
| P1-6 | 从 `reviews/` 读取及校验 JSON，以原始字节摘要匹配收据，并核对实际制品。新增 `test_report_path_binds_raw_bytes_and_ignores_inline_report`，覆盖新字节、路径越界、缺路径和内联替换。代码最终验收也要求完整评审收据。 |
| P1-7 | 签署绑定制品路径与摘要、已提交报告摘要，注册重算并重过提交门。`Lifecycle.c6` 禁止签署阶段读文件并校验仅改 confirmation。新增报告替换和讨论仅绑定制品两条测试。 |
| P2-1 | `worker_receipt.require_receipt_for_submit` 统一判缺收据及配置不符，含 request/start 计划摘要检查。新增 `test_receipt_refusal_is_delegated`，用注入的 `ReceiptError` 证明复用及错误转换。 |
| P2-2 | 新增 `test_release_matrix`，验证 drawing、arch、milestones 提交成功。讨论成功路径由 `Lifecycle.c1/c3` 与 `Submit.c3` 覆盖。 |

`run/r2-re-red.out` 在未改的 r1 实现上运行 9 个用例，退出 1。日志复现自报关闭、旧 P2 接收复用、自报阶段、reviewing 状态自报和签署移植绕过，也复现督导改派误拒、依赖内联报告和缺收据被提前拒绝。

`run/r2-acceptance.out` 记录两组及 c1–c7 / c1–c11 逐项运行。`Submit` 23 项全过，`Lifecycle` 9 项中 8 项通过，唯一失败为 `Lifecycle.c7`。`run/r2-regression.out` 记录 r1 指定回归 239 项通过。此环境的 `py` 没有发现解释器，验证用已安装的 Python 3.12.9 运行同一模块。

`Lifecycle.c7` 卡在 `src/codist/ledger_core.py:127` 的 `_CAPABILITIES["note.recorded"]`，它只允许 worker。`begin_code_review` 使用真实 supervisor actor，被账本拒绝并返回 `E_CAPABILITY`。收口需要授权扩展账本能力，使督导可产生指定的 reviewing note，再复跑 `Lifecycle.c7` 和 `Lifecycle`。

### P2 移交键与债表

- 对同一 r2 测试输入，旧移交键为 `14206e2b575d6be0d877ffcd5078f7d59b7feb4a92f980ea8fad3d34c6c6969b`，r2 移交键为 `b40b73b0a6e11b6dfc61d354c9aa85acd5cdc5ed00b946735c30dd6cb7185850`。
- 新键绑定 `report_sha256=c5600adc8d3136ea8bc756c2a03468f38263136e7ba406de64814c3068488042` 与 `finding_sha256=4ca78ca6be11684c8f47f7c37efa32734577f7ffc44ac81af8803f4cfa71e889`。移交事件 seq 4，接收事件 seq 5 且 `cause_seq=4`。
- 接收前债表 `items=[]`，摘要 `f4ac6d5096f9417e8346cbdddc3c528e934ee7b8ee7132c43a85c1640fe87957`。worker 为 `P2-submit-fixture` 申请 `fixture-maintainer`、`2026-12-15`。
- 接收后债表摘要 `374e445709acb980f8cc231165b31c6043b3e2fe5d4c4c11bd4243392f3906ff`，写入以下督导行。

```json
{"id":"P2-submit-fixture","severity":"p2","artifact":"draft.txt","summary":"Follow up on fixture documentation","owner":"other-owner","due":"2026-12-22","status":"open"}
```

## r3 reviewing 事件

r2 的 `begin_code_review` 以督导身份写入仅允许 worker 写入的 `note.recorded`，账本依能力表拒绝，`Lifecycle.c7` 收到 `E_CAPABILITY`。r3 复用督导已获授权的 `review.requested`，能力表保持原样。

- 督导持无报告的 `completed` 提交发起评审。事件的 `object` 为 `{"kind":"review","id":"code:<dispatch_id>"}`，`payload` 为 `{"review_id":"code:<dispatch_id>","dispatch_id":"<dispatch_id>","package":{"artifact":submission["artifact"]},"channels":[],"rubric":"codist/review-rubric@1","checklist":{}}`。
- `accept_code` 从已验证账本查找督导写入的上述事件，核对对象类型和 ID，以及 payload 的 `review_id` 与 `dispatch_id`。缺匹配事件返回 `E_STAGE_SKIP`。通过评审门还须提供 `type=code` 报告，制品摘要与内容匹配，报告原始字节摘要与收据匹配。`c7` 在没有提交状态字段的情况下完成验收，并验证伪报状态、旧 worker note、错误事件键和错误报告摘要均被拒绝。
- `c7` 两次调用 `begin_code_review` 都返回 `reviewing` 和 `code:D-submit-build`。第一次只追加一条事件，序号为 7。第二次返回相同摘要，且已验证的账本快照逐条相同。日志记录 `first_seq=7 retry_seq=7 ledger_delta=1`。worker 重试仍得 `E_CAPABILITY`。
- `run/r3-acceptance.out` 记录 `Lifecycle` 9 项、`Submit` 23 项及指定的 18 项逐项运行，全部退出 0。`run/r3-regression.out` 记录同 r1 的指定回归 239 项全过。`py` 未发现已安装的解释器，验证使用本机 Python 3.12.9 执行相同的 unittest 入口。

## r4 修复

- **P1-A 制品绑定**。`begin_code_review` 和 `accept_code` 以当前制品重算的路径和摘要匹配督导请求的 `package.artifact`。`Lifecycle.test_code_review_request_binds_artifact` 覆盖只换路径、只换摘要、两项都换。`seq=4` 的原请求绑定 `draft.txt` / `c134c55b7de22faa747662761cffa0dfac7728cbd5ea58972a2198055e97f842`，原样重试的事件增量为 0。替换制品 `replacement.txt` / `fd827cdffb2f08fa5593658237d65748211f5e9d5bab8a6c0355b55ec0179ff2` 的报告与收据均匹配替换后的制品。旧实现复用 `seq=4` 并接受替换制品，修复后发起评审和最终验收均报 `E_STAGE_SKIP`。
- **P1-B 处置范围**。`_gate_findings` 从当前账本快照按 `payload.review_id == report_path` 匹配争议和裁决。报表内的 `closed`/`waived` 保留评审事实，外部自报关闭按 `open`。`Submit.test_external_closures_stay_open_after_other_review_resolution` 和 `Submit.test_argued_finding_requires_current_report_closing_adjudication` 使用同一 `fid=p1-submit-fixture`。对 `reviews/arch.json` 的 `argued` finding，`reviews/other.json` 的 `finding.resolved` 或 `finding.adjudicated(verdict=resolved)` 及当前报告的 `verdict=upheld` 均得 `E_SUBMIT_DISPUTED`。当前报告的 `verdict=accepted` 由旧实现的 `E_SUBMIT_OPEN_FINDING` 变为 `submitted`。旧实现还会用其他报告的 `finding.resolved` 放行外部自报关闭。`Submit.test_c4` 的争议事件显式标明当前报告。
- **P1-C 派发结果**。`_receipt` 在生命周期齐全后要求 `outcome=returned` 且 `exit_code=0`。`Lifecycle.test_failed_code_dispatch_cannot_advance` 验证超时和非零退出均无法进入 `completed`、`reviewing` 或 `accepted`。`Lifecycle.test_failed_requirements_dispatch_cannot_submit_or_unlock_prd` 验证失败讨论无法提交或解锁 PRD，成功讨论后仍拒绝自身失败的 PRD。
- **P2-A 半落账恢复**。`accept_p2` 每次先核对债表，补缺行后复用已有 `note.closed`，或者在行齐而接收事件缺失时补事件。`Submit.test_p2_acceptance_repairs_either_half_write` 覆盖先有行后补事件，以及接收后删除债表行再重试。后者在重试后恢复原行，账本事件增量为 0，提交门恢复通过。
- **P2-B 生效豁免**。必交 P2 集合扣除报告中的有效豁免及债表中同 ID、制品和摘要描述均匹配的有效豁免。`Submit.test_p2_report_waiver_exempts_handoff_until_expiry` 与 `Submit.test_p2_debt_waiver_exempts_only_matching_finding_until_expiry` 验证两种来源有效时均无需 `p2_requests`，到期后恢复要求。债表豁免也不能覆盖同 ID、描述已变化的 finding。

`run/r4-re-red.out` 记录八个回归测试在旧实现上退出 1，其中 21 个断言失败、3 个错误，含制品 A/B 的路径与 SHA-256 以及裁决事件的报告范围和 verdict。`run/r4-acceptance.out` 从 `Final r4 verification` 起记录最终实现的 `Lifecycle` 12 项、`Submit` 27 项及原 c1–c7 / c1–c11 共 18 项逐测，全部退出 0。`run/r4-regression.out` 记录同 r1 的指定回归 239 项全部通过。`py` 无法定位解释器，实跑使用已安装的 Python 3.12.9。

## r5 修复

- **P1-1 豁免授权**。`_valid_waiver` 复用 `review_debt.WAIVER_AUTHORIZATION` 和有效期判定。仅填未来的 `expires_at=2026-12-31T00:00:00+00:00` 时，r4 会放行报告 P1 并免除 P2 移交。r5 下缺授权、授权格式错误、到期时间无时区或已到期时，报告 P0/P1 报 `E_SUBMIT_OPEN_FINDING`，P2 报 `E_FIELD_MISSING`。在 `2026-11-20T02:00:00+00:00` 增加合法的 `authorization=operator@fixture:approve` 可放行，到期时重新阻塞或要求移交。债表豁免须匹配 finding 并通过同一校验。债表授权缺失或畸形时，既有债表形状门拒绝提交。证据见 `Submit.test_report_waiver_requires_authorization_and_expiry` 和扩展的债表豁免测试。
- **P1-2 报告版本与路径**。`reviews/./arch.json` 与 `reviews/arch.json` 都解析为 `reviews/arch.json`。同 scope 的关闭裁决还须满足 `event.at >= report.at`，比较的是带时区时点。旧裁决 `2026-11-20T02:00:00+00:00` 可关闭同时间的旧报告 finding。报告换版为 `2026-11-20T03:30:00+01:00` 后，两种路径都报 `E_SUBMIT_DISPUTED`。补入裁决 `2026-11-20T01:45:00-01:00` 后，两种路径均通过。缺失、畸形或 `unspecified` 的 `at` 均无法放行。`Submit.test_adjudication_is_bound_to_report_version` 重新绑定了新报告摘要，`Submit.test_dispute_scope_is_normalized` 验证两种路径都能命中未决争议。原始时间与摘要见 `run/r5-acceptance.out:272`。
- **P2-1 接收 rows**。`seq=5` 的 `note.closed.payload.reason` 由 `reviews/P2-DEBT.json` 变为督导 rows A 的稳定 JSON，`disposition` 仍为 `submit.p2_accepted`。A 为 `fixture-supervisor` / `2026-12-20`，B 为 `other-owner` / `2026-12-22`。债表变为 `items=[]` 或同 ID 行缺 `owner`、`due` 后，B 重试报 `E_FIELD_OUT_OF_RANGE` 且无写入，A 重试恢复原值并复用 `seq=5`。两边齐全时重试的账本增量为 0。模拟追加事件失败后，重试从已落表的行补上事件。仅存路径的旧事件缺少完整 rows，现有债表行仍可用于提交验收，但无法用旧事件恢复缺行。证据见 `Submit.test_p2_acceptance_recovers_only_original_rows`、`Submit.test_legacy_p2_acceptance_cannot_recover_missing_rows` 和扩展的 `Submit.test_p2_acceptance_repairs_either_half_write`。前后值见 `run/r5-re-red.out:4` 与 `run/r5-acceptance.out:281`。

`run/r5-re-red.out` 记录实现在修改前运行的 5 项聚焦测试，退出 1，含 10 个断言失败和 3 个错误。`run/r5-acceptance.out:257` 起记录最终的 `Lifecycle` 12 项、`Submit` 32 项以及 18 项逐项验收，均退出 0。`run/r5-regression.out:8` 起记录同 r1 的指定回归 239 项，退出 0。`py` 无法定位已安装解释器，测试用 Python 3.12.9 执行相同的 unittest 入口。

## r6 修复

- **P1-1 报告内容绑定**。`finding.adjudicated` 新增可选字符串 `report_sha256`。提交门将其与报告原始字节的 SHA-256 比对，并检查裁决是否在 `resolved`、`closed`、`accepted`、`dismissed` 中。`Submit.test_adjudication_is_bound_to_report_version` 保留路径、`fid` 和 `at`，只改 finding 内容并重绑收据。旧裁决触发 `E_SUBMIT_DISPUTED`，新摘要裁决后通过。`Submit.test_argued_finding_requires_current_report_closing_adjudication` 还覆盖缺摘要、其他报告和非关闭 verdict。
- **P1-2 正式争议**。提交门接受 `reviews/arch.json`、`arch.json`、`arch` 三种 `review_id`。`Submit.test_argue_filename_blocks_p3_until_later_bound_adjudication` 由 `review.argue` 用文件名写入 P3 争议。较早裁决及错误摘要均无法放行，同 scope 的 stem 裁决在争议之后落账且绑定当前报告时通过。
- **P1-3 4 KiB 边界**。`note.closed.payload.reason` 只保存稳定紧凑的 `path` 与 `rows_sha256`，摘要取决于按 ID 排序的完整 rows。`Submit.test_p2_acceptance_commits_large_rows_in_a_small_event` 的三行中文长摘要在 JSON 中占 7443 字节，完整接收事件从旧实现的 8028 字节降至 662 字节，账本包络验证通过。`Submit.test_p2_oversized_acceptance_event_writes_neither_table_nor_event` 验证完整事件超过 4096 字节时返回 `E_PAYLOAD_TOO_LARGE`，债表与事件流均保持原状。
- **P2-1 债表核对**。提交门核对必交 P2 的 `id`、`artifact`、`summary`，并检查接受范围内债表行的摘要。`Submit.test_p2_submit_rejects_changed_accepted_owner_and_due` 在 A→B 时得到 `E_SUBMIT_OPEN_FINDING`，恢复 A 后通过。有接收事件时，重试要求请求中的 rows 与现有债表行均匹配承诺。缺行、部分行、改值和缺摘要的历史接收不能通过重试补写。债表已写而事件追加失败时，原值重试仍可补上事件。

`run/r6-re-red.out:1` 记录新夹具在旧提交门上的 6 项测试，退出 1，含 7 个断言失败和 1 个错误。`run/r6-acceptance.out:69` 起记录最终验收，`Lifecycle` 12 项、`Submit` 36 项及 c1–c7 / c1–c11 共 18 项逐测均退出 0。`run/r6-regression.out:1` 记录同 r1 的 239 项指定回归，退出 0。`py` 未识别已安装解释器，实跑由 Python 3.12.9 执行相同的 `unittest` 入口。

## r7 修复

- **P1-1 争议 scope**。提交门对报告路径、文件名、stem 和事件的 `review_id` 都用 `casefold()`。`Submit.test_argue_scope_casefold_matches_current_report` 经正式 `review.argue` 验证 `ARCH.JSON`、`arch.json`、`ARCH` 上的未决争议都以 `E_SUBMIT_DISPUTED` 阻塞 `reviews/arch.json`。后续小写 `arch` 裁决匹配报告摘要后放行。
- **P1-2 外部 finding**。提交门只对报告内 finding 应用裁决。`Submit.test_report_adjudication_does_not_close_external_finding` 验证，报告内 `argued` P1 经绑定当前报告的合法裁决后可以提交。同 fid 的外部 P1 在 `argued`、`closed` 和 `open` 三种状态下仍触发 `E_SUBMIT_OPEN_FINDING`，其中 `argued` 由提交门归为 `open` 后交给 `review_checks.gates`。
- **re-red**。修正初次夹具重复启动同一派工的问题后，在修改 `submit.py` 前重跑两项新测试，复现 `ARCH.JSON`、`ARCH` 和外部 `argued` 三个子用例错误放行，退出 1。见 `run/r7-re-red.out:73`。
- **验证**。新测试 2 项、`Lifecycle` 12 项、`Submit` 38 项、`Lifecycle` c1–c7 与 `Submit` c1–c11 逐项验收全部通过。见 `run/r7-acceptance.out:1`。同 r1 的指定回归 239 项全通过，见 `run/r7-regression.out:1`。`py` 未识别已安装解释器，实跑使用 Python 3.12.9。

STATUS: done
