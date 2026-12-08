# PR #3 Drive Review 实测与处置记录

- 时间：2026-12-07T06:41:24-05:00（America/New_York）
- 报告：[PR3_第1次审查_remediation-v3-drw0065-legalization.md](https://docs.google.com/document/d/1xBF0m0egU9xisir97GXmzN9hhVvFGhCW2XblhDdy5Gk/edit)
- 报告审查 SHA：`7b47672d2716c5dbdc1c7efa8d16d7e01ab04624`
- 修复提交：`33185ca367542303c7bf336ca9ab3718ac680d9d`（已推送 PR #3；后续状态同步提交以 GitHub 最新 head 为准）
- base main：`2246982d25847e6772893d561e75bcba52f85963`
- 授权：`operator@2026-12-07T06:31:14-05:00:m10-pr3-drive-review-verification#<object>`

## 结论

**先修、不合并旧 SHA；修复已完成并复审通过。** 云端报告不是完全准确，但实测确认存在真实文档门禁回退和宿主测试回归。P0-2 已在主工作树修复并复绿；P2-1 已在独立工作树由 agy worker 修复，经督导独立复跑与三轮 Codex 复审，最终 `pass`。当前 PR head 仍是旧 SHA，提交后必须重新触发云端审查，不能把旧报告直接当新 head 的合并放行依据。

## 逐条核验

| 报告项 | 实测判定 | 关键证据 | 处置 |
|---|---|---|---|
| P0-1 未验收 WIP 与在途账本夹带 | **属已授权合法化边界，不是新增缺陷** | V3 执行基线、DRW-0065 注册入口与操作员授权明确允许 PR #3 包含共享账本和既有 DRW-0064 WIP；T01 仍未 accepted | 保留边界，不恢复 DRW-0064/T01；首个 T01 accepted 后按时间戳 PR 精确同步 |
| P0-2 三道核心门禁红 | **确认，已修** | 修前 `milestones check`、`drawing check DRW-0065`、`plan --check` 均非 0；base main 的 milestones/plan 为绿 | draft 同步 plan rev43；canonical drawing 恢复签字 archive 字节；官方 `plan --write`；三项复验 exit 0，随本 PR 提交 |
| P0-3 53 失败 + review_bridge 超时 | **部分成立、部分已过时** | `test_m10_dispatch_wiring` 39 项/49 failures；`test_m10_runtime` 8 项/2 failures；`test_supervisor_bundle` 25/25、`test_review_bridge` 28/28 当前通过 | dispatch/runtime 为已知夹具/时间契约债（B14 与本次只读调查），保留 owner/due；不作为本次 activation 修复已解决的项 |
| P0-4 `.tmp` 入库与 exec | **核心属实，严重度偏高** | HEAD 强制跟踪 29 个 `.tmp/` 文件、4 处动态 exec；`.gitignore` 已含 `.tmp/`；这些脚本仍被 DRW-0065 当批准材料/唯一入口 | 记为 P1 治理债；不能直接删，需迁正式目录或证据包并重绑 |
| P1-1 沙箱与评审备选 | **HEAD 部分成立；工作树已补备选** | HEAD review 仅 agy 单通道；当前工作树 5 个 review 角色均有 2 通道；worker danger-full-access 有 B1/操作员实验背景 | 随修复提交；安全边界与默认沙箱策略留后续正式配置化 |
| P1-2 grant 冲突 | **确认新增 3 组，另有 11 组历史债** | base main 11 组；当前 14 组，新增 ARCH rev75、DRW-0064 rev2/rev3 | 合并前用官方 grant 生命周期复核/清理冗余授权，不手改账本 |
| P1-3 ratchet/分号 | **格式属实，submit 定性不准** | `ratchet.json` 单行；7 文件净增 19 分号；submit main/HEAD 均 720 行，HEAD 只是修正棘轮锚 712→720 | 记为 P2 可读性债，不单独阻断 |
| P1-4 全局门禁债务 | **混合** | `review_debt` 当前 22 错（base 19，新增 DRW-0064/0065 覆盖）；`portability`、`prd_revision`、`test_code_capability_trace` 的失败在 base 已存在 | 既有债保留 owner/due；新增覆盖缺口随 repair 处理 |
| P2-1 超时与 domain I/O | **超时回归成立，升 P1；I/O 为存量 P2** | 修前 `test_worker_contract` 11 failures/2 errors/1 skipped；base 2 failures/1 skipped。新增 9 failures + 2 errors：预算默认值 6 条只需改测试预期/夹具；activation 3 failures + 1 error 必须改生产代码；Lifecycle c7 1 error 只需隔离冲突夹具 | **已修复并复审 pass**：13/13 定向与容差用例通过；全套 184 项仅余两条 base 既有失败；未放宽宿主准入 |
| P2-2 冗余副本 | **确认** | 5 份 ARCH/DRW 副本与权威快照逐字节相同，共 14,971 行 | P2 治理债，随仓库卫生 repair |
| P3-1 V3 状态滞后 | **确认，已修** | 原 §3 仍写 DRW-0065 未注册/未派工/未同步 | 已按账本 seq 2026/2028/2030–2034 与 PR #3 实际状态更新 |

## 已执行修复（仅工作树）

1. `docs/MILESTONES.draft.md`：同步到已确认 plan rev43（PRD rev54、ARCH rev76、REQ-212..214 → M10C）。
2. `drawings/DRW-0065.md`：从已签字 `drawings/archive/DRW-0065.rev1.md` 逐字节恢复；SHA-256 `bc5ae630627b68830371110ca41368aab570dc5e0c7158450e9c08d08abb0124`，与注册收据一致。
3. `docs/PROGRESS.md`：官方 `codist.plan --write` 生成，`plan --check` 通过。
4. `docs/REMEDIATION-EXECUTION-V3.md`：状态段更新为真实注册、派工、PR 与 review 停点。
5. `run/investigations/ch-full-suite.out`：曾试转 UTF-8，但会暴露历史输出中的行尾空白并扩大无关 diff，已恢复原始 UTF-16LE 字节；portability 仍按既有债保留，不伪称全绿。
6. `docs/TODO.md`、`dispatch/M10/defect-log.md`：登记 B53–B55 与下一张图修复项。

## 复验结果

- `codist.milestones check --root .`：exit 0。
- `codist.drawing check drawings/DRW-0065.md --root .`：`pass`。
- `codist.plan --check --root .`：一致。
- `codist.doctor --preflight supervisor`：全 OK。
- `tests.test_supervisor_bundle`：25/25 OK。
- `tests.test_review_bridge`：28/28 OK。
- `tests.test_m10_dispatch_wiring`：39 项/49 failures（已知 B14 夹具债）。
- `tests.test_m10_runtime`：8 项/2 failures（合成事件缺 `at`）。
- `tests.test_worker_contract`：182 项/11 failures/2 errors/1 skipped；base 为 2 failures/1 skipped。
- GitHub PR #3：`mergeable=true`、`mergeable_state=clean`；唯一 check 为 CodeRabbit `skipped`，无全绿 CI。

## 根因复核明细（regression-audit）

- **预算 6 条新增 failure**：`worker_runtime.py` 的 code 默认轮次预算已由操作员授权从 120 改为 3600；测试仍按 120/0.5 秒断言。只更新测试预期/夹具；`Budget.test_c2` 必须改造成显式小预算或超过 3600 秒的夹具，保留超时覆盖，不能只把期望改成 `returned`。
- **activation 3 failures + 1 error**：当前 `activation.py` 在 `store.locked()` 内才校验 `at`，而锁创建会先建 `ledger/`；非法/缺参输入因此留下目录。另统一捕获 `LedgerError` 把可重试的 `LedgerBusy` 错包成 `ActivationError`。最小修复为锁前纯校验 + 锁内重复校验，并先 `except LedgerBusy: raise`；不改 `ledger_store.py` 的全局锁语义。
- **Lifecycle c7 1 error**：测试预置了同 `review_id` 下 dispatch/artifact 冲突的两条 `review.requested`，却期望正常 review 成功。`submit.py` 的严格绑定是正确行为；只隔离冲突夹具，不放宽生产绑定。
- **基线既有 2 failures**：`Activation.test_c5` 与 `Teaching.test_collect_teaching_gaps_leave_evidence_and_ledger_unchanged` 在 base main 同样失败，不计入本次新增回归。

## 修复执行与独立复审

- 授权：`operator@2026-12-07T06:51:33-05:00:m10-pr3-repair-dispatch-and-review-feedback#<object>`。
- 派工：独立工作树 + agy `gemini-4-neon-high`，conversation `9f06d33f-ef09-4456-a76b-3bdfa2826c98`；prompt SHA-256 `1dd72d27cb4b19090c56e02014018aa14588b7d17b37fb89f8638473b1e2b958`。未写主工作树、Git 或督导运行时状态。
- r1 复审发现锁前读取轮转竞态 P1；r2 复审发现“锁前成功但缺尾段”竞态 P1 及三条测试补强 P2；r3 彻底删除锁前 foundation 读取，最终复审 `pass`。
- 生产修复：`activation.py` 锁前仅做纯输入校验与空仓库无写入拒绝；账本存在时 foundation/时间判断全部在锁内；`LedgerBusy` 原类型透传；不改 `ledger_store.py` 全局锁语义。
- 测试修复：预算跟随已授权 3600 秒并保留“正常→耗尽→恢复”覆盖；Lifecycle 冲突夹具隔离且前后快照读取同一隔离账本；真实损坏用例证明持锁读取且字节不变。
- 督导独立复跑：13/13 定向与 `test_m10_tolerance` 通过；`test_worker_contract` 184 项仅余 `Activation.test_c5` 与 `Teaching.test_collect_teaching_gaps_leave_evidence_and_ledger_unchanged` 两条 base 既有失败；`git diff --check` 通过。
- 提交前最终复验：`milestones check`、`drawing check DRW-0065`、`plan --check`、`rules check` 均 exit 0；`test_worker_contract + test_m10_tolerance` 共 187 项，仅余上述两条 base 既有失败（输出 `pr3-regression-repair/run/44-supervisor-final-contract-and-tolerance.out`）。
- 证据与复审正文：`dispatch/M10/REMEDIATION-V3/pr3-regression-repair/`。原始控制台日志含机器路径/账号信息，不入库；入库证据为脱敏副本。

## 剩余债务与合并边界

- B14 `test_m10_dispatch_wiring`、`test_m10_runtime` 合成事件时间契约债：保留原 owner/due，不在本轮扩大修复范围。
- P0-4 `.tmp` 批准脚本入库、P1-2 grant 冲突、P1-4 全局门禁债务、P2-2 冗余副本：保留为治理债，下一步按 TODO/defect-log 处置。
- 本轮不 accept T01、不恢复 DRW-0064/T01、不合并 PR #3。推送新 head 后必须重新读取云端 review；只有新报告绑定新 SHA 且本轮 findings 关闭后，才决定是否合并。

本轮生产代码/测试由独立 worker 写入；督导未亲自写生产代码/测试。督导已写文档、配置、生成物与复核记录，尚未写 Git、尚未合并 PR。

## 第 2 次 Drive Review 复核（2026-12-07T08:2x-05:00）

- 报告：[PR3 第2次审查报告](https://docs.google.com/document/d/1EAvxPOmlr16sqVb1oM7kkbKHlpOIMjQDQ1dMzoCHqhY/edit)；审查 SHA=`4031125955ea6406b07d935a91ff41bec6326748`。
- 报告计数：P0=0、P1=3、P2=4、P3=1；云端明确暂不放行自动合并。
- 督导判定：**混合处置，不合并**。P1-3 选 A 已修；P1-1 选 B 记录并排入下一修复图；P1-2 选 C 的“记录后继续”例外，但不合并、不删除仍被 DRW-0065 绑定的批准材料。

### P1 逐条裁决

| 报告项 | 复核事实 | 动作 |
|---|---|---|
| P1-1 跨平台与既有核心测试 | Windows 本机 `tests.test_supervisor_bundle` 25/25、`tests.test_m10_runtime` 8 项仅 2 条已知失败；云端 Linux 的 reparse mock 失败是 Windows 专用 patch 未按平台分支，另一条 `test_c07_runs_through_closure` 为 Linux 隔离差异。`test_m10_dispatch_wiring` 49 败仍为 B14 既有夹具债 | **B：记录并排期**。不把平台专属测试mock当生产回归；下一修复图补 POSIX 真实 symlink/O_NOFOLLOW 覆盖、Linux CI 与 B14 清偿。owner=supervisor，due=下一张修复图首批 |
| P1-2 29 个 `.tmp/` 脚本与 4 处 exec | `.tmp/github_sync.ps1` 虽为个人同步脚本，但仍在 `dispatch/DRW-0065/T01/code-bundle.json` 的 changed/undeclared 材料清单中；直接移除会使当前 T01 bundle 失效 | **C：记录后继续例外**。保留至 DRW-0065/T01 验收后，再迁入 `scripts/` 或正式证据包、替换 exec 并解绑；不冒充已清零 |
| P1-3 新增 3 组 grant 冲突 | 实测确认 ARCH-0001 rev75、DRW-0064 rev2/rev3 各有一对活跃 grant；设计确认 grant 已用于历史注册，主 grant 保留 | **A：已修**。官方 `codist.grant revoke` 追加 seq 2039/2040/2041，分别撤销 1902/1912/1921；三组剩余冲突均为 0。`plan --write`、`ledger verify --full` 通过 |

### P2/P3 处置

- P2-1 worker 备选沙箱、P2-2 ratchet 单行/分号、P2-3 review_debt 覆盖、P2-4 `.out`/重复副本/domain I/O：保留既有 owner/due，进入下一张图仓库卫生与工具债批次。
- P3-1 activation 文案顺序：退出码与错误码一致，不构成功能缺陷；随下一轮 activation 维护统一文案。

### 合并边界

- 本轮不合并 PR #3。P1-1/P1-2 尚未关闭，且 Linux 跨平台复验未完成。
- grant 清理与复核文档将随下一次 PR 推送；推送后以新 SHA 触发第 3 次云端审查。

## T01 accepted 后的 PR 同步（2026-12-07T09:42-05:00）

- DRW-0065/T01 已正式 accepted（seq 2064）；洁净累计包 `91fb3d46…`，原生 Codex 报告 pass-with-notes（P0/P1=0、P2=4）。
- 提交 `a377814b850e1c25fb819fdc93f03ed088d7cad3` 已推送到 PR #3，PR 正文已加入 accepted 证据、293 项定向测试与 P2 债务链接。
- 4 项 P2 已进入 `reviews/P2-DEBT.json`，owner=supervisor、due=2027-01-06；B67 的 `review_debt check` 覆盖缺口在远端基线同样存在，留待关图前清理。
- PR #3 仍 open/未合并；close wake 因合并门与云端新 SHA 报告未满足而暂缓。下一次云端审查应以最新 PR head 为绑定 SHA。

## 第 3 次 Drive Review 与合并（2026-12-07T10:02-05:00）

- 报告：[PR3 第3次审查报告](https://docs.google.com/document/d/1OexkTLOrz0uJMYk8mgAbXJKyxAYVL6Oz3EegjNz7Nug/edit)；[合并放行](https://docs.google.com/document/d/1hOFOXn8GSApL51pwulRCIdx6B2FyCNlXyiZOBHdWq6Y/edit)。
- 绑定 SHA `d901e41e` 与 PR #3 最新 head 一致；结论 P0=0、P1=0、P2=5、P3=1。P1-3 已关闭，P1-1/P1-2 按 B/C 降级为有 owner/due 的 P2。
- GitHub `mergeable=true`、`mergeable_state=clean`，无失败 check；按仓库规则采用 merge commit，PR #3 已合并，merge SHA `2036d4e02909b7f5093fe54354a9126556729abc`。
- 合并后 `git fetch origin main` 并核验 `main == origin/main == 2036d4e0`。
- `supervisor pause --drain` 返回 `status=drained, in_flight=[]`；随后官方 `drawing close` 落账 `drawing.closed DRW-0065 rev1 seq=2065`。
- `closure check --milestone M10C` 仍被 4 项 T01 P2 与 B67 review_debt 覆盖缺口阻断；未伪造 override、未执行 milestone close。`codist.next` 虽建议 DRW-0064/T01，但 V3 停点禁止自动恢复，留待操作员决定。
