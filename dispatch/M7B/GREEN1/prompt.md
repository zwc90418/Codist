# M7B GREEN1：把 T2/T3 收尾跑到全量绿，不许放宽门禁

仓库 `F:\codist`。T2/T3 的定向门与 astra 复审已过（`dispatch/M7B/T2FIX6-T3FIX4/review/codex-r1.md`：P0/P1/P2/P3=0），但**全量套件仍红**：3423 tests，44 failures + 5 errors。

先读：

- `dispatch/M7B/T2FIX6-T3FIX4/full-suite.out`（当前红，UTF-16）
- `dispatch/M7B/T2FIX6-T3FIX4/failures-summary.txt`（每条失败的末行摘要）
- `dispatch/M7B/T2FIX6-T3FIX4/baseline-head.out`（HEAD `62c84c8` 的基线；只是参照，HEAD 跑的是旧测试文件，含 import 失败，别当目标）
- `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md` §2、§3 的 T2/T3/T4 验收口径

## 写集与禁区

写集：`src/codist/{slice_digest,prd_revision,review_checks,arch_evidence,drawing_arch_pin,impact_cone,impact_cone_inputs,impact_points,arch_impact,drawing_prd,closure,drawing_schema,declarations}.py`、`tests/**`（可改既有测试的过时事实断言与夹具）、`docs/DRAWING-CODES.md`、`docs/capability-baseline.json`、`arch/REGISTRY.json`（**只许**由 `python -m codist.arch rebuild` 生成）、`drawings/REVIEW-DEBT.json`（如确需）、`dispatch/M7B/GREEN1/**`。

禁区：`prd/**`、`arch/ARCH-0001*.md`、`arch/impacts/**`（只允许把过时的旧路径引用改成 `.r2.json`，不改内容）、`drawings/DRW-*.md`、`ledger/**`、`docs/TODO.md`、其他 `dispatch/` 目录、`Git`。

## 红线

1. **不放宽门禁**：不删测试、不弱化断言、不 `skip`/`expectedFailure`、不加 `--no-strict`、不把 block 降 warning。测试只能改两类：①断言的是已过时的仓内事实（注册表条数、能力总数、码表文档），改成当前真值；②历史签名例外，按仓内既有先例（`tests/test_artifact_review.py` 的 rev29/rev32 waiver）新增 waiver 文件并登记，不静默放宽。
2. **过度工程一律不采纳**：不为低概率事件加抽象/缓存/扫描/双写；评审若坚持，记 `rejected-overengineering`。
3. 不要顺手重构无关模块；每处修法选改动面最小的。

## 已知失败分类与最小修法（逐项复核，不要照抄）

A. **T3 `@1` 拒写打穿测试夹具**（5 errors + 若干 FAIL：`test_arch_unblock`、`test_arch_impact_gate` 等）。`arch_impact.write_record` 现在拒绝为"PRD 有修改/删除"的 pair 写 `codist/impact@1`。修 `tests/design_chain_support.write_impact`：产出合法 `impact@2`（走 `impact_cone.write_record`，cone 可由测试构造，但必须过写前校验）；不要恢复 `@1` 破例。

B. **`_drawing_dependencies` 对"从未注册"的离线夹具拒读**（`test_m6_review`、`test_drw0016_rev5_contracts`、多例 `E_FIELD_MISSING /input/pins`）。已注册版本必须核字节 `json_hash`（现行为正确，别退）；但**账本与 registry 都没有该 `(id,rev)` 注册事实**的纯夹具，应保持旧的快照读取面（形状校验通过即可用），否则所有离线测试都被判死。用 `_event_kind_present` 的同一口径区分"该 id 无注册事实"与"已有事件但此 id 只有投影"。

C. **码表文档缺 4 个新码**：`docs/DRAWING-CODES.md` 缺 `E_IMPACT_CONE_MISMATCH`、`E_IMPACT_CONE_UNANSWERED`、`E_ALIGNMENT_REQUIRED`、`E_ALIGN_RETIRE_REQUIRED`；`test_count_matches_contract` 172 vs 176。补文档行（group/fix/owner 与既有格式一致），不改码。

D. **`arch/REGISTRY.json` 投影停在 rev25**（T0 漏刷）：跑一次 `arch rebuild` 让它补到 rev27，再跑 `test_arch_registry_complete`。

E. **PRD rev35/36 是 agent 首签**（`test_artifact_review` 两例）。账本 append-only，不改历史。按 rev29/rev32 先例：写 `dispatch/M7B/waivers/operator-signature-rev35-36.md`（引用操作员 2026-11-21 无人化值守授权原文与 OPS-LOG），并在测试的例外表里只加 rev35/rev36 两版；不要放宽成"所有版本"。

F. **能力总数 402 → 428**（`test_capability_claim_binding`，测试名里 393 是旧名）。改断言为当前真值，并核对 `docs/capability-baseline.json` 的 `ratchet.total` 与 `test_code_capability_trace` 冻结摘要一致；不要删能力。

G. **旧影响面路径仍被引用**（`test_portability`：`arch/impacts/PRD-0001.rev36__ARCH-0001.rev27.json` 不可读）。把引用处改成 `.r2.json`（只在注释/证据/清单里，别改记录内容）。

H. **新图 DRW-0022 未入 REVIEW-DEBT**（`test_real_debt_enumerates_every_drawing`）：按现有条目格式补，或按真实规则登记；不要改测试枚举口径。

I. 其余逐条看 `failures-summary.txt`：`test_real_root_enters_m8_drawing_after_m7_closed`、`test_scan_impact_reports_pending_version`、`test_out_of_scope_change_is_prd_level`、`test_semantic_content_exemption_is_taught`、`test_c*` 系列等，先判断是"T2/T3 真回归"还是"T0 注册后过时事实"，分别按生产修复/事实更新处理。

## 验收（必须全绿）

`$env:PYTHONPATH='src'`，Python 用 `C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe`（`py -3.12` 在这台沙箱里退出 112，不要用它）：

1. 先跑 25 个失败模块（列表见 `failures-summary.txt` 的模块），每修一批复跑。
2. 最终全量：`python -m unittest discover -s tests -t .` → **0 failures / 0 errors**。
3. `python -m codist.arch check arch/ARCH-0001.md` → 0（`E_ARCH_RATCHET_GROWTH` 不许出现；超限先抽取不涨行数）。
4. `python -m codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` → 0。
5. `python -m codist.drawing audit DRW-0022` → 0。
6. `python -m codist.portability check --all` → 0。

## 交付

- 回执 `dispatch/M7B/GREEN1/report.md`：`STATUS: fixed|partial`；每条失败"真回归/过时事实/环境"的判定与修法；改了哪些测试与理由（逐条一句话）；全量与 6 条门禁的实跑命令 + 退出码；触及文件行数前后；未决项。**不要提交 Git**（督导来做）。
- 不发起独立评审（沙箱起不了 astra，督导随后跑）；报告落盘即可。
