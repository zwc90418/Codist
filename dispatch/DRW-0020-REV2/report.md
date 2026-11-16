# C2 施工回执：DRW-0020 / DRW-0021 重出 rev2

STATUS: done

## 1. 顺序：先出图 → 再评审 → 再干跑 → 注册留给督导

| 时点（Asia/Shanghai） | 动作 | 可复核证据 |
|---|---|---|
| 2026-11-17T01:04:08 | 两图 rev2 出图（`revision: 2` + 新 `confirmation`） | `drawings/DRW-0020.md`、`drawings/DRW-0021.md` |
| 2026-11-17T01:18:22 | 两图 rev2 评审记录落盘（`@2`、pass、0 findings） | `reviews/DRW-0020.rev2.review.json`、`reviews/DRW-0021.rev2.review.json` |
| 2026-11-17T01:18:33–01:18:48 | 在 `%TEMP%` 隔离副本逐任务跑 22 + 23 条步骤 | `dispatch/DRW-0020-REV2/run/dryrun-results.json`、`run/05-dryrun-results.json` |
| 2026-11-17T01:18:48 | 两图 `## rev2 干跑` 落盘 | `dispatch/DRW-0020/dry-run.md`、`dispatch/DRW-0021/dry-run.md` |
| 之后 | 只做自评审与回执；**没有注册** | 账本末条 seq249（`operator.override`）；没有两图 rev2 的 `drawing.validated` |

C② 要求证明的「评审记录早于干跑、干跑早于督导注册」成立：评审 `at=01:18:22` < 干跑 `at=01:18:48`；
干跑开始时账本末条是 `seq=249`（`operator.override`，2026-11-16T17:01:27Z），最后一次
`milestones.confirmed` 是 `seq=248`；两图 rev2 均无 `drawing.validated` 事件。

## 2. 两图结果

| 图 | rev2 `drawing_hash` | 文档字节 sha256 | 字节数 | 评审记录 / 结论 | 干跑缺口 |
|---|---|---|---|---|---|
| DRW-0020 | `b0fbcd5f0cdf004b33d9ade6aa5a711ea6144b8add95e288040b87271a3daf82` | `c28fccac9f649a9dd0f61c375f7883bd881eed99bd282162b8a19588ff7f067e` | 110816 | `reviews/DRW-0020.rev2.review.json` / pass | rev1 12 条 + rev2 新增 13；全部有处置行 |
| DRW-0021 | `d253d48a141104210125149e847d5387ed54c9ce445becc4968cbe40b2417a4a` | `3261620b034028e5f1542ab4aa5ed2d55c1beb98382a595aec6f483b9fe53fb0` | 96345 | `reviews/DRW-0021.rev2.review.json` / pass | rev1 12 条 + rev2 新增 13；全部有处置行 |

两图 rev2 评审记录均为 `codist/review@2`、`type=drawing`、`mode=delta`、`stage=已出图未开工`、
`conclusion=pass`、`findings=[]`；`input.artifact.rev=2` 且 sha/bytes 与上表一致；
`pins` 为 PRD-0001 rev33（`133accf1…`）/ ARCH-0001 rev19（`9377c816…`）；
`coverage` 覆盖全部 traces 的 REQ/AC 与 6 个 task（0020 为 7 REQ / 7 AC；0021 为 6 REQ / 6 AC）。
`codist.review check --type drawing --root .` 退 0（`run/03-review-check.out`）。

## 3. A：rev2 出图只改允许的三处

- 机器块只改 `revision`（1→2）与 `confirmation`；`tasks` / `steps` / `AC` / `traces` /
  `architecture` / `decisions` / `declarations` / `scope` 与 rev1 **逐字相同**（codex 复核：
  `BLOCK_CHANGED_KEYS = ['confirmation','revision']`，`NORMALIZED_EQUAL=True`）。
- 正文只改标题 rev1→rev2、开头版本引用、以及新增 `## rev2 重出说明`（0021 另改开头一句把
  「rev1 静态干跑记录」改为「rev1 静态自检 + rev2 真实干跑将在注册前追加」）。
- `confirmation`：`by=supervisor`；`capability_ref` 含
  `operator@2026-11-15T23:40+08:00` 的授权原文，并带 `reason=重出 rev2：修正注册顺序` 的文字；
  `drawing_hash` 为重算值。
- **关于 `reason` 键**：`codist/drawing@7` 的 `confirmation` 键闭集只有
  `{by, at, drawing_hash, capability_ref}`（`drawing_schema.py` 的 `_unknown`），加 `reason` 会报
  `E_FIELD_UNKNOWN`。因此没有按字面新增该键：重出理由完整写在 `## rev2 重出说明`，
  `capability_ref` 里保留 `reason=重出 rev2：修正注册顺序` 的文本。这是按 schema 执行，不是漏项。
- 没有改任务、AC、判据、`prd/`、`arch/` 或其它图纸；没有迁就评审改内容。

## 4. B：评审过程

- **DRW-0020**：codex `gpt-6-astra` / `high` / read-only / 不跑套件，r1 直接
  `P0=0 P1=0 P2=0 P3=0`、`VERDICT: pass`（`dispatch/DRW-0020/codex-r1.md`）。
- **DRW-0021**：r1 给 1 条 P2 —— 开头引用块把「rev2 的真实干跑记录」写成已存在事实，与「将在注册前
  追加」冲突；已按建议改为「rev1 的静态自检保留在 `dry-run.md`，rev2 的真实干跑记录将在评审记录落盘后、
  督导注册之前追加到同一文件」，复审 r1 变为 `0/0/0`、`VERDICT: pass`
  （`dispatch/DRW-0021/codex-r1.round1.md` 保留首轮，`codex-r1.md` 为复审通过稿）。
- 评审记录落盘前没有再改图纸；落盘后图纸字节 sha256 与记录绑定值一致。

## 5. C：真实干跑（评审之后、注册之前）

- 隔离副本：`%TEMP%\codist-dryrun-20261117-011832`。复制 `src / tests / prd / arch / ledger /
  drawings / reviews / docs / skills / reqdiscuss` 与两图 dispatch 目录；排除 `.git`、`run`、
  `__pycache__`、日志。逐任务用 `py -B`、`PYTHONPATH=src` 执行，cwd 始终在副本内。
- 22 + 23 条步骤逐条记录 cmd / exit / 关键失败原文 / 「现在能跑到哪」；原始结果在
  `dispatch/DRW-0020-REV2/run/dryrun-results.json`，回执副本在 `run/05-dryrun-results.json`。
- **结果**：0020 的 22 步全部退 1（5 条 red 为 `ModuleNotFoundError`，17 条 green 为
  `AttributeError`）；0021 的 23 步中 19 步退 1（6 red + 13 green，均为 `AttributeError`），
  `T05/3`、`T06/7`（M6 收口夹具）、`T06/8`（`doctor --skills`）、`T06/9`（既有账本 schema）退 0。
  `T06/8` 仍无模块清单段，按「退出码对上、判据 token 无落点」记为不可判（rev1 缺口 7）。
- **新缺口 13（两图同一条事实）**：`tests/test_worker_contract.py` 现在存在（17786 字节，
  2026-11-16 20:50），但只有 `ReviewEntry` / `CodeTypeBoundary` 两个类，本图需要的类一个都没有，
  所以 green 步的失败形态从 rev1 记录的 `ImportError` 变成 `AttributeError`。处置：顺延到 T01，
  在该既有文件里追加本图类区段，不整文件重写。
- rev1 的 1–12 条缺口与处置保留；其中缺口 2 的「文件不存在」已被缺口 13 更新，其余事实未变。
  逐条处置表没有「待定/未决/未处置/TODO/open」。
- 真实账本 `ledger/current.jsonl` 的 sha256 在干跑前后同为
  `304c5e25f74cdbe39b2ca852551fdb0be0cf7eee7e7806901c31a0c59338a142`；没有写真实账本。
- 干跑后复跑 `drawing check --stage list`：DRW-0020 `pass`（退 0）；DRW-0021 退 0（只有 rev1 继承的
  `W_*` 警告）。评审阶段预期的 `E_DRY_RUN_OPEN` 已消失。

## 6. 自评审

- 每图的 `review-task-r2.md` 对「rev2 记录 + 干跑记录」做只读复核：
  - DRW-0020：`dispatch/DRW-0020/codex-r2.round1.md` 首轮 pass；修正 `brief` 中混入 0021 的
    「开头干跑记录一句」后，r2b 复审 `0/0/0`、`VERDICT: pass`（`dispatch/DRW-0020/codex-r2.md`）。
  - DRW-0021：首轮 `P1=1 P2=2`（账本末条误写 seq248、red 计数/失败形态写错、与 rev1 缺口 2 冲突）；
    逐条修正后 r2b 复审 `0/0/0`、`VERDICT: pass`（`dispatch/DRW-0021/codex-r2.md`，首轮保留为
    `codex-r2.round1.md`）。

## 7. 测试与已知失败（如实报告）

`py -m unittest discover -s tests -t .`（`run/04-unittest-all.out`）：**2991 tests / 15 failures**。

其中 **1 条是派工前基线就有的**：`tests.test_t12fix2_write_isolation...test_m6_check_adds_no_prd_resigned_to_copy_ledger`
（`run/00-baseline-unittest-all.out` 的 21:49 基线也是这 1 条失败）。

其余 **14 条是 rev2 尚未注册造成的派生状态**，不是本轮改坏的记录形状：

- 6 条 progress/plan：`docs/PROGRESS.md` 仍按已注册 rev1 生成，rev2 工作稿使其显示 stale
  （`test_clean_copy_commands_succeed`、`test_contract_e2e...plan_check`、`test_install_clean_env...plan_check`、
  `test_m5_gates...plan_check`、`test_install_clean_env...editable`、`test_m5_progress...`）。
- 2 条 impact：`E_IMPACT_PRD_DRAWING`，rev2 工作稿与 registry 的 rev1 不一致
  （`test_impact_prd_readonly...`、`test_m5_integration...ep07`）。
- 1 条 latest-registered 假设：`test_m5b_checks...latest_registered_drawings_are_not_backscanned`
  期望工作稿 revision 等于最新已注册的 1，现在工作稿是 2。
- 1 条 next-action：`test_next_stage...` 现在建议「修复图纸漂移并重新注册」，而不是派发 T01。
- 3 条 review-debt：`reviews/P2-DEBT.json` 的补审记录仍绑 rev1 字节，rev2 工作稿使其报
  `E_REVIEW_DEBT_UNCONSUMED`（`test_review_debt...` ×2、`test_review_debt_retro...`）。
- 1 条 handover：`test_owner_handover...ledger_core` 期望 `DRW-0016/T03`，当前图纸的 handover
  指向 `DRW-0021/T06`。**这条在 rev1 注册后即已存在，rev2 的 `handover` 与 rev1 逐字相同，不是本轮
  改的内容**；但它可能是需要督导裁决的既有合同冲突，单独留在这里，不靠改 rev2 任务来掩盖。

没有一条失败是「评审记录形状/绑定」：`codist.review check` 退 0，两图 `drawing check --stage list`
退 0。督导注册 rev2 后重新生成 `docs/PROGRESS.md`、并处置 `reviews/P2-DEBT.json` 的 rev1 绑定，
上述 14 条中的大部分应转为通过；handover 那条需要督导按既有合同口径裁决。

## 8. 范围、禁区与没有做的事

- **没有注册**：没跑 `codist.drawing check --stage full`；`drawings/REGISTRY.json` 未改；
  账本里没有两图 rev2 的 `drawing.validated`。
- **没有写账本**：真实 `ledger/current.jsonl` 前后 sha256 相同（`304c5e25…`）；干跑只在副本内跑。
- **没有收口**：没有 `drawing.closed`，没有 `task.*` 事件。
- **没有 Git**：没有 `git add / commit / reset / checkout / clean`；工作树变化只有本任务范围内的文件。
- **没有碰**：`prd/`、`arch/`、其它图纸、`ledger/`、`reviews/P2-DEBT.json`；没有伪造命令输出；
  `run/gates.log` 只由工具原有的追加方式保留，本次未写。
- 写入范围：`drawings/DRW-0020.md`、`drawings/DRW-0021.md`、`dispatch/DRW-0020/`、
  `dispatch/DRW-0021/`、`dispatch/DRW-0020-REV2/`（本轮派工目录与证据）、
  `reviews/DRW-0020.rev2.review.json`、`reviews/DRW-0021.rev2.review.json`、`run/` 下的证据文件。

## 9. 给督导的下一步

1. 按 C② 注册两图 rev2：`codist.drawing check --stage full drawings/DRW-0020.md` 与
   `drawings/DRW-0021.md`（注册归督导，本轮未跑）。
2. 注册后重新生成 `docs/PROGRESS.md`，并处置 `reviews/P2-DEBT.json` 里 rev1 的补审绑定。
3. 裁决 `test_owner_handover` 暴露的既有 handover 冲突（DRW-0016/T03 vs DRW-0021/T06）；
   这不在 rev2 重出的差异范围内，本轮未改任务内容。
4. 处置 rev1 留下的督导决策项：`DispatchSpec`/`requested_payload` 归属、`BLOCK_ROUTE_MISMATCH`
   定义、`doctor --skills` 模块清单、`docs/WORKER.md` 归属、M7 新码登记（均见两图 dry-run 的 rev1 段）。
