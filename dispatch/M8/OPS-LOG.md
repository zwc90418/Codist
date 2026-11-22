# M8 夜间值守日志（督导，append-only）

值守：2026-11-23T01:45+08:00 起。授权：操作员"按 M8 前检查 → PRD 注册 → Arch 影响面 → Milestone 调整 → 出图 → 图纸注册 → 逐任务派工"全链代签；停机条件仅三条（取舍类决策 / 需求必须调整 / 架构需重设计）。

## 1. 决策记录（按授权自决，可撤销）

| # | 决定 | 依据 |
|---|---|---|
| D1 | L3/L4 归 M9；四层账本投影拆两条 REQ：`REQ-164`=L1/L2（M8）、`REQ-169`=L3/L4（M9）；新 REQ 实为 **12 条**（158…169） | 操作员 2026-11-23 指示"L3/L4 放 M9" |
| D2 | 覆盖判定口径：能力类判 `prd` 回指 REQ；来源/置换/编号映射类判 `out_of_scope` 并写理由；不用 `to_prd` | PRD 已存在，`to_prd` 会被 `E_SRC_UNRESOLVED` 拒 |
| D3 | worker 通道 = codex / `gpt-6.2-sol` / high；评审 = codex / `gpt-6.2-astra` / high；降级链 DSH worker + agy 评审（`gemini-4-carbon`/high）→ codex 退避重试 | 操作员指定；两条通道已冒烟（review 6s、worker 46s 且写权限正常） |
| D4 | 契约债基线按 rev37 重冻：57→53，只删已修好的 `AC-18/19/21/25`，不新增债 | `prd_contract_baseline.evaluate` 的 pin/stale 语义 |
| D5 | `AC-167/c7` 与新提交门冲突，随 `REQ-142` 原地修订一起改写 | 该冲突由 P01 worker 上报，督导裁定 |
| D6 | 评审 findings 一律先判真伪：r1–r7 共 34 条 finding **全部判为成立**，无驳回 | 每条都能指到锚点硬条款或 PRD 内部矛盾 |

## 2. 已完成

1. **需求覆盖两层账本**（门禁 03/04 的前置）
   - `coverage.json`：11 个章节判定（`#01`/`#11` 判 `out_of_scope` 并写理由，其余 9 个判 `prd`）。
   - `claims.json`：96 条条款判定（`prd` 56 条 + `out_of_scope` 40 条），按 12 条新 REQ 与 6 条原地修订 REQ 回指。
   - 工具：`dispatch/M8/tools/fill_notes.py`（干跑 + 写盘；缺条款即报错，不静默漏判）。
2. **PRD rev37**：169 REQ / 195 AC；新增 `REQ-158…169` 与 `AC-184…195`；原地修订 `REQ-06/12/14/17/142/143` 与 `AC-18/19/20/21/24/25/167`；`glossary.pass` 改写（三遍→单次三栏）。
3. **契约债基线重冻**（`docs/prd-contract-baseline.json`，pin=rev37）。
4. **独立评审 8 轮**（`dispatch/M8/P01-PRD37/review-r1..r8.json`），结论见 §3。
5. `prd check` 终态：**0 block**，109 条 `E_PRD_CONTRACT_DEBT`（基线内）+ 若干 `E_AC_UNREACHABLE`（M8 待建测试）。

## 3. 评审轮次与处置

| 轮 | 结论 | P1/P2/P3 | 处置 |
|---|---|---|---|
| r1 | fail | 9/2/0 | 全部采纳，worker 回改 11 条 |
| r2 | fail | 4/0/0 | 全部采纳，督导改 4 条 |
| r3 | fail | 5/1/1 | 全部采纳，督导改 6 处 |
| r4 | fail | 4/3/0 | 全部采纳，督导改 7 处 |
| r5 | fail | 3/1/0 | 全部采纳，督导改 4 处 |
| r6 | fail | 3/1/0 | 全部采纳，督导改 4 处 |
| r7 | fail | 2/0/0 | 全部采纳，督导改 2 处 |
| r8 | 见 §5 | | |

## 4. 事故与修正（教训）

1. **PowerShell `>` 写坏基线**：`git show ... > docs/prd-contract-baseline.json` 写成 UTF-16LE，`json.load` 直接 `UnicodeDecodeError`。改法：用 Python `subprocess` 取字节并 `write_bytes`。
2. **文档非法时重冻会误删债条**：`REQ-143` 一度 302 字触发 `E_FIELD_OUT_OF_RANGE`，`prd check` 短路少报一条债（AC-97），重冻据此把该条删掉 → 变成 `E_PRD_BASELINE_STALE`。改法：每次先修到 0 block，再从 HEAD 恢复基线后重冻；重冻后的条数必须等于"旧条数 − 已修好条数"。
3. **REQ 300 字上限**是硬约束，压缩措辞时容易把锚点里的硬条款压掉——这正是 r1–r7 反复抓到的问题，最终靠"逐条 AC 反向覆盖"收敛。

## 5. 下一步（按授权链）

1. r8 通过后：装配 `reviews/PRD-0001.rev37.review.json`（`codist/review@2`）→ `review check --type prd` → `prd register`。
2. `swap_milestones.py`：M8/M9 双向置换 + `requirement_milestone` 全量重映射 + prd pin 更新 → `codist.milestones check`。
3. ARCH rev29：登记 M8 新模块（worker 入口、薄适配器、status/notifier、ledger view、agents 配置、code-bundle、skeleton、teaching）→ `arch check` → 注册 → `impact check`。
4. 出图（M8a/M8b）→ `drawing check --stage full` → 评审 → 注册。
5. 按图逐任务派 worker（codex `gpt-6.2-sol`），worker 自跑轮内自审，督导按回执验收后派下一个。

## 6. 注册结果（2026-11-23T02:36+08:00）

- 评审 r10 / r11 均 `pass`（0 findings）。r11 还做了一次强校验：移除 7 个新 source_refs 后整份 PRD 哈希与 r10 完全一致，证明 7 条新 REQ 的 statement 一字未动。
- `reviews/PRD-0001.rev37.review.json` 装配完成（`codist/review@2`，conclusion=pass），`codist.review check --type prd` → `records=ok`。
- **PRD rev37 已注册**：`prd.registered` seq=325，rev=37，ac_count=195；`prd/REGISTRY.json` 与 `prd/PRD-0001.rev37.json` 由工具写出。
- 提交：`PRD rev37 注册：M8 12 条新 REQ + 6 条原地修订…`（只暂存本任务精确文件）。

## 7. 门禁快照（注册后，未跑全量套件）

| 门 | 状态 | 说明 |
|---|---|---|
| 02 prd | exit 0 | 0 block；109 条契约债 warn + 66 条 `E_AC_UNREACHABLE` warn（M8 待建测试） |
| 03 sources | exit 0 | 「全部章节都有判定」 |
| 04 claims | exit 0 | 无输出 |
| 05 arch | **exit 2** | `E_ARCH_PRD_NOT_LATEST`：ARCH rev28 钉 PRD rev36，必须升 rev29 |
| 06 milestones | **exit 2** | `E_MS_PRD_MISMATCH`：三方 pin 不一致，依赖 05 |
| 07 impact | **exit 2** | `E_IMPACT_MISSING`：`PRD-0001.rev37__ARCH-0001.rev28` 无影响面记录 |
| 10 plan | **exit 2** | `E_PROGRESS_STALE`：PROGRESS 待 milestones confirm 后重生成 |
| 08 doctor / 11a portability / 11b ledger / 12 debt | exit 0 | — |
| 01 full-suite / 09 closure | 未跑 | 20 分钟套件与含套件的收口门，留到批量收口前 |

**一条依赖链**：ARCH rev29（钉 PRD rev37 + 登记 M8 新模块）→ `impact` 记录 → `milestones confirm`（草案已置换好）→ `plan --write`。05 未绿，06/07/10 都不会绿。

## 8. 下一次开工的第一件事

**出 ARCH rev29**：`prd` pin 改 rev37；为 M8 登记新模块（`worker` 入口、薄通道适配器、`status`/`notifier`、`ledger_view`、`agents_config`、`code_bundle`、`skeleton`/teaching），分层与 `gates`/`drivers` 按 REQ-158…168 的边界写；随后 `codist.arch check` → 注册 → `impact record` → `milestones confirm` → `plan --write`。
