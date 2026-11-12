# PRD-0001 rev31 收据

任务：AC-132/c5 判据与命令对齐 + RV-11/RV-12 措辞澄清。
合同：`dispatch/PRD-REV31/prompt.md`。本轮注册成功后工作区留给督导验收，未做任何 `git add/commit/checkout/reset`。

## 1. 证据表

| # | 命令 | 退出码 | 摘要 |
|---|---|---|---|
| 1 | `py dispatch/PRD-REV31/apply_rev31.py` | 0 | 改 rev31 三处：AC-132/c5+c6、REQ-127、REQ-130；`revision` 30→31；保留 rev30 旧签名待重签 |
| 2 | `py -m codist.prd check prd/PRD-0001.md --stage list` | 0 | 结构/语义自检通过；仅既有 `E_AC_UNREACHABLE` 警告（M6 测试尚未实现，非本轮引入） |
| 3 | `codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/PRD-REV31/codex-r1.md -` | 0 | 独立只读评审：`pass-with-notes`，新增 p0=0、p1=0、p2=0（`codex-r1.md`） |
| 4 | `py dispatch/PRD-REV31/extract_codex_json.py` | 0 | 从 codex 最终回复抽取评审 JSON → `dispatch/PRD-REV31/review-rev31.codex.json` |
| 5 | `py dispatch/PRD-REV31/build_review_record.py` | 0 | 生成 `reviews/PRD-0001.rev31.review.json`；artifact hash=`f90f4a5e…`，review.at=2026-11-12T22:02:08+08:00 |
| 6 | `py -m codist.prd confirm --resign --by operator --authorized-by "operator@2026-11-12T21:55+08:00:…" prd/PRD-0001.md` | 0 | 重签成功；digest=`cef9d6bd…`，旧签名入账本历史（`prd.resigned` seq232） |
| 7 | `py -m codist.prd register prd/PRD-0001.md` | 0 | 注册成功：`prd.registered` seq233，rev31，prd_hash=`f90f4a5e…`，artifact=`prd/PRD-0001.rev31.json` |
| 8 | `py -m codist.sources check` | 0 | `codist：全部章节都有判定`（需求覆盖门禁） |
| 9 | `py -m codist.claims check --strict` | 0 | 无输出即通过；未删锚点、未降级 `prd`/`to_prd` |
| 10 | `py -m codist.impact check`（记录前） | 2 | `E_IMPACT_MISSING … PRD-0001.rev31__ARCH-0001.rev16` |
| 11 | `py -m codist.impact record … --level minor --write` | 0 | 落 `arch/impacts/PRD-0001.rev31__ARCH-0001.rev16.json`（唯一一条新记录） |
| 12 | `py -m codist.impact check`（记录后） | 0 | `记录可用：arch/impacts/PRD-0001.rev31__ARCH-0001.rev16.json（等级 minor）` |
| 13 | `py -m codist.portability check --all` | 0 | `清理 0 处，冻结 74 处` |
| 14 | `py -m unittest discover -s tests -t .` | 1 | `Ran 2530 tests in 375.732s`，`FAILED (failures=13)`；13 条全部由下游 rev30 pin/派生文档引起，见 §4 |
| 15 | `py -m codist.prd_revision scan --root .` | 2 | `E_PRD_HASH_MISMATCH`：DRW-0016 钉 rev30，rev30→rev31 命中 scope（AC-132、REQ-127、REQ-130） |

逐条原始输出：`dispatch/PRD-REV31/gates.log`（#2、#8–#13、#15）与
`dispatch/PRD-REV31/full-suite.log`（#14）。

## 2. 变更清单

`prd/PRD-0001.md`（diff：15 insertions / 8 deletions；含 `--resign` 重写 confirmation 四字段）：

- 顶部新增 rev31 版本记录（第 3 行）：只写本轮三处对齐，其余同 rev30。
- 机器块 `"revision": 30` → `31`（第 88 行）。
- `REQ-127`（第 1600 行）`statement`：写清评审者只读、worker 不直接写账本（只 propose / 经 argue 申请）、
  request/tick/argue/waive 由督导经 `codist.review` 按同一张能力表（REQ-03）落账。
- `REQ-130`（第 1633 行）`statement`：确定性只约束报告本身——给定同一份输入快照与同一份报告内容时
  校验/序列化逐字节可复现；不承诺重新评审或跨快照。
- `AC-132`（第 3065 行）：
  - `criterion` 逐字点名 c1…c6，分开写「@1 缺任一轴拒绝」与「合法 @2、pass-with-notes 可注册」；
  - c5 命令改为 `test_c5_incomplete_axes_rejected`（第 3092 行）；
  - 新增 c6 命令 `test_c6_pass_with_notes_registrable`（第 3097 行）。
- `confirmation` 由 `--resign` 重写（by=operator / at / digest / authorization 四字段，见 §3）。

`prd/` 新增/更新：`PRD-0001.rev31.json`（注册产物）、`REGISTRY.json` 追加 rev31 条目。
`reviews/` 新增：`PRD-0001.rev31.review.json`（含 RV-01…RV-16、RV-13/14/15/16 四笔
继承债与 RV-11/12 措辞已解决证据；新增 p0/p1/p2 均为 0）。
`arch/impacts/` 新增：`PRD-0001.rev31__ARCH-0001.rev16.json`（唯一一条；affected 只加宽不缩）。
`tests/` 改 1 个断言（见 §4），未改 `src/codist/`、未改 `drawings/`、未改 `docs/`、未改 ARCH 正文。

## 3. 注册事实

`prd.registered` 事件：

- seq: `233`
- revision: `31`
- digest: `cef9d6bda8f61f2109eb35cdadc9a821e494e7bdb0de3afbbfa25ae3984de5d6`
- prd_hash: `f90f4a5efb589ede30259b73a1ad150a4f7af4aca9a497dffe167d11129f450d`
- confirmed_by: `operator`
- confirmed_at: `2026-11-12T22:02:19+08:00`
- validator: `codist.prd`

`confirmation`（PRD 机器块原值）：

```json
{
  "by": "operator",
  "at": "2026-11-12T22:02:19+08:00",
  "digest": "cef9d6bda8f61f2109eb35cdadc9a821e494e7bdb0de3afbbfa25ae3984de5d6",
  "authorization": "operator@2026-11-12T21:55+08:00:PRD rev31（AC-132/c5 判据与命令对齐、RV-11/RV-12 措辞）由督导代签（操作员本会话明确授权：第一件，你代我签）"
}
```

`review.at` = `2026-11-12T22:02:08+08:00`，早于 `confirmed_at` / 注册事件（REQ-81 时间关系成立）。
旧签名 `42f9111d…`（2026-11-11T20:53:32+08:00）已由 `prd.resigned` seq232 写入历史。

## 4. 测试同步

改了 `tests/test_arch_unblock.py::WidenedRepoRecordTest` 一处：它锁的是 **rev30** 的 r2 影响记录，
却用 `impact._candidates_for_current(ROOT)` 算候选集；PRD 升到 rev31 后“当前候选集”换成了新 diff，
历史 rev30 记录便看起来“多出” `declarations/drawing_checks/drawing_schema`。改为按
`prd/PRD-0001.rev30.json` + `impact._candidates_for(..., 30, ...)` 计算 rev30 候选集，断言不变
（仍是 `r2 == r1 ∪ PRD 候选集`，仍校验 level/decided_by/capability_ref/时间/记录内容），
只是把“候选集”钉回被测记录的那一版。这是跟着新事实修测试，不是放宽。

全量：`Ran 2530 tests in 375.732s`，`FAILED (failures=13)`（首轮含 `test_arch_unblock` 共 14 条，
修该测试后 13 条）。13 条**全部**是下游 rev30 pin / 派生文档未随 rev31 更新，修复它们必须写本轮禁止的
`arch/ARCH-0001.md`、`drawings/DRW-0016.md`、`docs/MILESTONES.draft.md`、`docs/PROGRESS.md`
（`test_clean_copy_commands_succeed` 有两个 subTest 失败，故 12 个测试方法共 13 条 failure）：

| 失败测试 | 直接原因 | 需更新的下游产物 |
|---|---|---|
| `test_cli_exit.CliExitTest.test_clean_copy_commands_succeed`（milestones/plan） | `E_MS_PRD_MISMATCH`、`E_PROGRESS_STALE` | `docs/MILESTONES.draft.md`、`docs/PROGRESS.md` |
| `test_cli_exit.CliExitTest.test_half_ledger_commands_have_coded_refusal` | 半账本测试先撞 `E_MS_PRD_MISMATCH`，拿不到 `E_SEGMENT_TAMPERED` | 同上 |
| `test_cli_exit.CliExitTest.test_milestones_check_reads_the_registered_pin` | 同上 | 同上 |
| `test_contract_e2e.EightEntrypointsE2ETest.test_each_entrypoint_exits_zero`（EP-02） | `E_PRD_HASH_MISMATCH`：DRW-0016 钉 rev30 | `drawings/DRW-0016.md`（需 rev4 重钉 rev31） |
| `test_contract_e2e.EightEntrypointsE2ETest.test_first_line_matches_entrypoint`（EP-02） | 同上 | 同上 |
| `test_contract_e2e.RealRepoE2ETest.test_plan_check_is_green` | `E_PROGRESS_STALE` | `docs/PROGRESS.md` |
| `test_install_clean_env.CleanEnvironmentInstallTest.test_editable_install_then_plan_write_and_check` | 生成的 PROGRESS 与 `docs/PROGRESS.md` 不等 | `docs/PROGRESS.md` |
| `test_install_clean_env.RealRepoPlanCheckTest.test_plan_check_is_green` | `E_PROGRESS_STALE` | `docs/PROGRESS.md` |
| `test_m5_gates.GatesTest.test_arch_check` | `E_ARCH_PRD_NOT_LATEST`：ARCH-0001 rev16 钉 rev30 | `arch/ARCH-0001.md`（重钉 rev31） |
| `test_m5_gates.GatesTest.test_milestones_check` | `E_MS_PRD_MISMATCH` | `docs/MILESTONES.draft.md` |
| `test_m5_gates.GatesTest.test_plan_check` | `E_PROGRESS_STALE` | `docs/PROGRESS.md` |
| `test_m5_progress.ProgressRegenerationTest.test_write_then_check_matches_real_progress` | 生成 PROGRESS 与仓库文件不等 | `docs/PROGRESS.md` |
| `test_contract_e2e` 之外的其余条目见 `full-suite.log` | — | — |

没有改 `src/codist/` 的任何判据；没有删/放宽断言。

## 5. 未证明 / 残留

### 5.1 合同明确不做的三笔（owner=supervisor，due=M6 收口前）

| 债 | 对象 | 为什么本轮不动 |
|---|---|---|
| RV-13 | AC-151 补「RUN6 收据存在且可核验」case + 缺收据反例 | 要动已收口 M5C 的 case 集合，牵动已注册图纸逐 case 认领 |
| RV-15 | AC-150 补「文件已存在但方法不存在仍须拒绝」case | 同上（M5C 已收口） |
| RV-16 | AC-27 补「按优先级串行选第一个成功组」case | 要动尚未出图的 AC-27 case 集合 |

### 5.2 合同缺口（需 supervisor 裁决）

- **RV-14**（AC-154 补上游 pin / rubric / 材料哈希单独变化的拒绝例）：合同 §3 只列了 RV-13/15/16，
  但 AC-154 落在 §3「不碰 AC-152…AC-164」的冻结区，本轮同样无法处理。已按 RV-13/15/16 同等待遇
  登记为 residual（owner=supervisor，due=M6 收口前）。`propose(repair)`：把 RV-14 显式并入 §3 清单，
  或授权下一轮改 AC-154。
- **PRD 升版的下游重钉**：rev31 注册后，`arch/ARCH-0001.md`、`drawings/DRW-0016.md`、
  `docs/MILESTONES.draft.md`、`docs/PROGRESS.md` 仍钉/project rev30，导致上表 13 条测试红。
  本轮合同禁止写这些路径，无法在授权内变绿。`propose(repair)`：下一轮按正常下游顺序重钉
  ARCH-0001（rev17）→ DRW-0016（rev4）→ 重新生成 `docs/plan.milestones.json` / `docs/PROGRESS.md`，
  再收口 M6；或由操作员授权本轮直接改这四个下游产物。

### 5.3 本轮之后仍然「未证明」

- **AC-132/c5 与 c6**：测试方法 `test_c5_incomplete_axes_rejected` / `test_c6_pass_with_notes_registrable`
  仍不存在，由 `DRW-0016` T02 施工轮补齐。本轮只把判据与命令对齐，没有、也不能声称 c5/c6 已通过。
- RV-11 的 AC-152 账本写权限成对断言、RV-12 的 AC-155 brief>600 反例：AC 在本轮冻结区，
  已记 `residuals`（owner=supervisor，due=M6 权限契约/报告契约验收前）。codex 原始
  `prior_issue_dispositions` 因这两项覆盖增强仍把 RV-11/RV-12 标为 open；本记录按合同
  「RV-11/RV-12 是纯措辞澄清」把措辞部分记为 resolved，把 AC 覆盖部分单列 residual，
  不把「措辞已解决」冒充成「AC 覆盖已补齐」。

### 5.4 自评审

codex 只读一轮（`codex-r1.md`）：结论 `pass-with-notes`，新增 p0=0、p1=0、p2=0；
未运行测试套件。评审记录见 `reviews/PRD-0001.rev31.review.json`。
