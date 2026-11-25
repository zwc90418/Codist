# M9 督导现场状态（SUPERVISOR-STATE）

> 换会话先读这里 + `dispatch/M8/OPS-LOG.md` §36–§38。授权：`operator@2026-11-25:supervisor-handover#<决定号>`。
> 放行凭据：`dispatch/M9/HANDOVER-GO.md`（01:47）。

## 一、已完成（三个提交 + 本批）

| HEAD | 内容 |
|---|---|
| `ce2c919` | 清欠账：claims 机械迁移（strict **365→0**）+ R06 绿基线（7 红→0，3660 tests OK） |
| `64f9d33` | 立项：PRD rev39（后被评审打回）、ARCH rev33（seq 419）、计划 rev29（seq 420）、impact minor |
| `99c7b23` | 放行 GO（operator） |
| `694d8df` | 钉版链：PRD rev40（seq 422）+ ARCH rev34（seq 423）+ impact@2 + 计划 rev30（seq 424）+ 债 33 |
| `0767522` | M9a 出图：DRW-0025 rev1 注册（`drawing.validated` seq 425）、19 个 AC case 对齐、干跑 4 缺口全处置、债 34、impact r2 |
| `3521ac6` | 激活 DRW-0025 rev1（`drawing.activated` seq 426）+ 干跑时间戳据实（`dispatch/DRW-0025/timestamps.md`，含一处我写错的 `confirmation.at`） |
| **T01 在途** | worker 会话 `session-e61b51ce-d812-46e6-ae35-3fc8e7357390`（`deepseek-flash/high`）：代码已写完、自评审 **r6 pass**、`C-01…C-05` 全绿；卡在**全量 8 红**（治理冻结基线 + ARCH 转正），已发**裁定一/裁定二**（见 `dispatch/DRW-0025/T01/ruling-1.md`、`ruling-2.md`）。**施工在途，督导不写 Git** |

### T01 当前的分歧点（下一任必须做决定，别回避）

**进度（09:40，最新）**：裁定二的 1、2 组已修完（`docs/capability-baseline.json` 4 条能力 + `459→463`、
`tests/fixtures/emitted-codes.json`、`test_capability_claim_binding`/`test_code_capability_trace`/
`test_gate_decoupling`/`DRAWING-CODES.md`），`claimed_by` 又按 REQ-63 改成图纸真实声明过的 ref。
定向复核：`tests.test_code_capability_trace` 18 例 **OK**。

**全量剩 1 红**（`Ran 3668 tests, FAILED (failures=2)` 的前一条已修）：
`tests.test_t12fix2_write_isolation...test_m6_check_adds_no_prd_resigned_to_copy_ledger` →
`E_ARCH_MODULE_UNMAPPED`：`supervisor.py`/`supervisor_config.py` 在 ARCH rev34 仍是 `planned`。

**这一步必须有人做决定（我留在这里，不再自己动）**：

- **(a) 提前出 ARCH rev35 转正**（推荐，能保持"全量绿才提交"）：ARCH 里两模块 `planned`→`existing` +
  `revision 34→35` + `title`/`confirmation`（`operator@2026-11-25:supervisor-handover#ARCH35`）→
  棘轮重冻（`arch/ratchet-baselines/ARCH-0001.rev35.json`）→ `reviews/ARCH-0001.rev35.placeholder.json` +
  债表 +1 → `codist.arch register` → `codist.arch rebuild` → **图纸 amend 到 rev2 只改 arch pin**
  （`codist.drawing amend --reason repair --of 1` + 新 dry-run 绑 rev2 的 `drawing_hash` + rev2 占位）→
  worker 复跑全量 → 全绿后一起提交（T01 代码 + ARCH rev35 + 图纸 rev2 + 债 + 测试期望）。
- **(b) 接受这 1 条为施工期已知红、挂 M9 收口批**：纪律代价是必须先在 OPS-LOG 写清"哪条、为什么、收口批怎么验"，
  **并且不能在红树下提交 T01 代码**——也就是 T01 的代码与证据只能留在工作树里等收口批之后一起提交。

**T01 的代码交付已完成且自评审 r6 pass**（`supervisor_config.py` 131 行、`supervisor.py` 90 行、
`agents_config.py` 400 行净增 0、5 个 `E_SUPERVISOR_*` 码 + 文档、`tests/test_supervisor_budget.py` 352 行）。

## 二、PRD 四轮独立评审（本轮最重要的产出）

`codex gpt-6.2-astra / high / 只读`，任务书与原文在 `dispatch/M9/REVIEW-PRD39/`：

| 轮 | 对象 | 结论 | 关键 |
|---|---|---|---|
| r1 | rev39 | **fail P0=5 P1=16 P2=1** | 与 REQ-08/AC-13/REQ-142/REQ-38/REQ-72 五处硬冲突（把源文档 `#04` 判据草稿原样搬进 AC，连它自带的矛盾一起搬进权威契约） |
| r2 | rev40(草) | fail P0=2 P1=4 P2=1 | 18/22 已修；中断结清不能借 `dispatch.ended`、`review.requested` 是 reviewing 的必要事件 |
| r3 | rev41(草) | fail P0=0 P1=1 P2=1 | 只余修轮去重键（`run_id` 是 uuid4，与 `dispatch_id` 不同值） |
| r4 | rev42(草) | **pass P0=P1=P2=0** | 定稿 |
| r5 | **rev40(终)** | pass | 重编号后按当前字节重跑，`@2` 记录绑它（`input.artifact.sha256=730dea6e12dc…`） |
| r6 | rev40(LF) | **fail P0=0 P1=2** | 纯行尾刷新轮的字节等价复核（99 处 LF 还原即命中 `730dea6e…`，内容等价成立）；P1 两条是文档口径：版本记录把"修订"写成"新增"、confirmation 字段差异没交代 |
| r7 | rev40(改措辞) | **pass 0/0/0** | 只改第 3 行、`prd_hash` 未变；confirmation 差异用账本 seq=418(#PRD39)/422(#PRD42) 同授权交代 |

**行尾坑**：`prd/PRD-0001.md` 原本被 worker 写成 99 处 CRLF，而 `.gitattributes` 是 `* text=auto eol=lf` ⇒
仓库存 LF、干净签出字节变了 ⇒ 评审记录绑的文件字节作废。已规范为纯 LF 并**重跑 r6/r7 重绑**
（`input.artifact.sha256=0fbd0235…`，299250 字节，materials 11 条，exits 记满 r1–r7）。

**编号坑**：`revision` 必须 = 已注册最大 + 1；工作稿可以叫 41/42，注册必须落回 40。教训：**先定稿编号，再让 ARCH 钉**。

## 三、钉版链已完成（OPS-LOG §38 有全量实测）

`prd confirm --resign`（基线重冻 rev40）→ `prd register`(422) → ARCH rev34 纯钉版（只动 revision/title/prd pin/confirmation，
**架构内容与 rev33 逐字节相同**）→ `arch register`(423) → **impact@2**（rev39→rev40 改了 REQ/AC 正文，impact@1 明令禁止，
必须 `codist.impact_cone record` 并逐条回答 12 个 `supervisor_*` 模块的 second_order）→ `milestones confirm`(424，通道①) →
`plan --write` → `arch rebuild`(31→32)。

## 四、下一段：M9a 施工（DRW-0025 已注册，6 任务）

图纸：`drawings/DRW-0025.md`（`drawing_hash=bfc7db20…`，rev1，`drawing.validated` seq 425）。
任务顺序 `T01 → T02 → T03 → T04 → T05 → T06`（`depends_on` 无环，entry=T01）：

| 任务 | 交付 | 主证 AC |
|---|---|---|
| T01 | `supervisor.py`（CLI 骨架）+ `supervisor_config.py`（配置段）+ 码表登记 | AC-202/c1（配置面，c2–c4 归 T06） |
| T02 | `supervisor_loop.py`（单实例锁、2s tick、心跳、`ops.jsonl` 轮转） | AC-198/c1,c5 |
| T03 | `supervisor_reconcile.py`（崩溃孤儿对账、`dispatch.reconciled`） | AC-198/c2,c3,c4,c6 |
| T04 | `supervisor_queue.py`（`queue.json` 原子读写、repair 压栈/弹回） | AC-199 全部 |
| T05 | `supervisor_wake.py`（终态信箱、`wake_packet`、wait/Push、假死自愈） | AC-200 全部 |
| T06 | `supervisor_budget.py`（软预算 kill/extend、值班熔断） | AC-202/c1–c4 |

派工：`py scripts/dispatch_session.py new --title "M9a T01 …" --prompt-file dispatch/DRW-0025/T01/prompt.md --workspace-path .`
（worker 走独立 DSH 会话；合同写在 prompt 里：硬规矩、要读的文件、证据命令、自评审、`report.md` 格式）。
验收：`report.md` + 证据文件逐条核；代码评审 `codist.review run --type code` 要求 `P0/P1=0` 才 accepted。
六任务完工 → `closure check --milestone M9` → 出 M9b（`DRW-0026`：briefs/preview/authority/converge/lease+handover/adhoc）。

### 4.1 施工期纪律（容易忘的三条）

1. **在途不写 Git**：worker 跑着的时候不 commit、不 amend、不动它要读的文件；等 `report.md` 落盘再验收。
2. **验收只认证据**：`report.md` 里每条 `C-0x` 都要有 `run/*.out` 原始输出 + 退出码 + `gates.log` 行；
   红线是「先红后绿」的 `C-01` 必须是 `AssertionError`（不是 ImportError）。
3. **评审由 worker 发起**（`py scripts/review.py ...`），督导不代跑；若它报沙箱权限失败，督导改用
   `py scripts/review_sandbox.py --root <沙箱> --prompt <review-task.md> --out <codex-r1.md> --add-dir dispatch`。
4. 每个任务验收通过后：`py -m codist.next` 看下一个该激活谁，再派下一轮；**不要一次派两个**。

## 五、出门前必跑的验收（每轮提交前，全绿才提交）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m unittest discover -s tests -t .      # 基线：3663 tests OK（约 22 分钟，后段有长 stall，不是挂死）
py -X utf8 -m codist.prd check prd/PRD-0001.md
py -X utf8 -m codist.sources check --prd prd/PRD-0001.md
py -X utf8 -m codist.claims check --prd prd/PRD-0001.md --strict
py -X utf8 -m codist.arch check arch/ARCH-0001.md
py -X utf8 -m codist.milestones check docs/MILESTONES.draft.md
py -X utf8 -m codist.impact check; py -X utf8 -m codist.impact_cone check
py -X utf8 -m codist.plan --check; py -X utf8 -m codist.portability check --all
py -X utf8 -m codist.ledger verify --full; py -X utf8 -m codist.review_debt check
py -X utf8 -m codist.doctor
```

## 六、踩过的坑（都已复现过，别再踩）

1. **PowerShell 反引号 = 转义符**：`` `r `` / `` `t `` 会把长文**拆断成两行**（`reviewing`→空行+`eviewing`）。
   含反引号的文本一律先 `write` 落 `.md`，再用 python 拼接/追加（本轮修过 §37 两处、§38 全篇按此写）。
2. **占位 hash 的口径因制品而异**：`MILESTONES` → `sha256_hex(canonical_bytes(plan_document(block)))`；
   `arch` → `content_digest`（= `review_placeholder.artifact_hash('arch', …)`，两者实测相等）；`prd` → `canonical.prd_hash`。
3. **`@2` 评审记录绑"文件字节"**：改 PRD 任何字节都会让记录失效——不许改记录，必须对新字节重跑评审。
4. **`E_REVISION_NOT_MONOTONIC`**：见 §二编号坑。
5. **impact 口径分两档**：只加 REQ/AC 可用 `codist.impact record`（@1）；**改了/删了已注册 REQ/AC 正文只能用 @2**
   （`codist.impact_cone record`），且必须逐条回答 `second_order`，否则 `E_IMPACT_CONE_UNANSWERED`。
6. **计划占位进不了债务表**：债务表按账本 `{kind, id}` 认制品，`MILESTONES revN` 不是已注册制品 → `E_REVIEW_DEBT_UNKNOWN`。
   计划占位只留在 `reviews/`，不进 `REVIEW-DEBT.json`（`dispatch/M9/d3_milestone_debt_rows.py` 是这条坑的废脚本，别跑）。
7. **金标准夹具要重生成**：新增 `reviews/*.review.json` 会顶掉 `tests/fixtures/slice-digest/history-golden.json` 的
   `existing_reviews.total`，用 `py tests/test_slice_digest_backfill.py --write-golden` 重生成，并**核 diff 只动这几行**。
8. **加事件类型会打红两类测试** + `tests/` 不许 import 账本 CLI。
9. **`codist.review run` 在本仓不可用**（缺 `reviewers.json`）；评审走 `codex exec -m gpt-6.2-astra -s read-only`。
10. **`review_debt` 把 `drawings/*.md` 里带 `confirmation` 的文件当"已注册图纸"**：草稿不要放 `drawings/`。
11. **行尾就是字节**：`.gitattributes` 是 `* text=auto eol=lf`，写 PRD/图纸正文必须用纯 LF；worker 带 CRLF 进提交
   会让 `git add` 警告、让干净签出的字节与评审记录绑定值不一致。写完全文先查 `crlf` 计数（本轮 99 处踩过）。
12. **`brief` 上限 600 字**，超限即拒且"不许截断"，只能重写成完整表述。
13. **`input.artifact` 对 PRD 的绑定口径是存量错位**：检查器拿记录 sha256 比注册快照 JSON，而记录绑 md 字节，
    所以 58 条记录全在 `bind_inputs_rejected` 里（`bind_inputs_ok` 为空）——M9 收口批要处理，别当本轮回归。

## 七、给下一任的三句话

1. 立项期已收口（PRD rev40 / ARCH rev34 / 计划 rev30 全部注册且全绿）；**下一步是出图，不是改 PRD**。
2. 每个任务按 `REQ-160` 最小切片派工，验收只认 `report.md` + 证据文件；施工在途不写 Git。
3. 收口前必须把未清的 7 条占位债一次性拉 astra 销账，且**分两档**：撤销版（rev38/rev39/rev32/rev33）给"已撤回"结论，
   现行版（rev40/rev34）给 pass/fail；DRW-0023/0024/0025/0026 各自结清。

## 八、待收口缺陷（M9 收口前必须逐条给结论）

| 编号 | 缺陷 | 证据/位置 | 处置 |
|---|---|---|---|
| D-CH1 | AC-193 c1 要求「未预设 CODIST_HOME 的默认测试入口自动注入临时目录」，实测**从未实现**：`tests/__init__.py` 只加 `sys.path`，无 conftest、无共享入口，9 个测试类各自手工 patch | OPS-LOG §41.3 | 收口前决定：补默认注入（需 escape hatch）或写 PRD 偏差说明；不改 `project_root` 判据 |
| D-CH2 | `dispatch/DRW-0025/dry-run.md` 的 `confirmation.at=2026-11-25T07:10` 晚于图纸注册点 `06:52:02` | `dispatch/DRW-0025/timestamps.md` | 若 ARCH rev35 触发图纸 amend，则随 rev2 一并改正；否则收口评审登记 |
| D-CH3 | `dispatch.requested/started/ended` 至今**没有任何 CLI 会写**：`codist.dispatch` 只有 `activate`，`dispatch.request()` 无调用方，外部脚本不落账 | OPS-LOG §41.1、`src/codist/dispatch.py` | M9 收口前验证 R15 接缝（由 `supervisor_loop` 写），否则 M9 的 supervisor 常驻运行时无法自证 |
| D-CH4 | M9 前两轮施工走了 DSH 会话而非 §2 的 agy→codex 优先级，且未显式钉模型 | OPS-LOG §41.1 | 已改为 agy 首选；收口评审据实登记 |
| D-CH5 | `drawing check --stage list` 对 `DRW-0025` 报 9 条 `E_CREATED_COVERAGE`：T01 落盘的 `tests/test_supervisor_budget.py` 使 T06 步骤引用的 `SoftBudget/Breaker` 方法必须按 AST 存在 | OPS-LOG §42.3、`dispatch/DRW-0025/list-after.txt` | 出 `DRW-0025` rev2：T06 用例拆到独立文件（建议把 T01 的文件改名 `tests/test_supervisor_config.py`）|
| D-CH6 | `tests/test_review_lenses.py::test_baseline_rejects_each_missing_lens` 读宿主全局配置，全局 `review` 段一生效就顶掉它的伪造探针组 | OPS-LOG §42.5 | 用例侧隔离 `CODIST_HOME`，不放松断言（已派 TESTS-FIX）|
| D-CH7 | `codist.review run --type code` 在无 `reviewers.json` 的仓库里直接 `E_FIELD_MISSING /channel/reuse`：`review_channel.reuse` 非可选地读旧文件，而 PRD 只保留 `agents.json`；导致 `task.accepted` 的 `codist/review@2 type=code` 记录产不出来（代码评审链在本仓从未真实跑通）| OPS-LOG §43.2 | 改 `review_channel`/`review.run` 的 reuse 阶段：`agents.json` 为权威、旧文件缺失时退回它；补两态离线测试；禁止手工造 `reviewers.json` |
| D-CH8 | 自评审范围外扩：T02 连跑 4 轮，P1 数量 3→5→2→2，每轮都长出图里没写的加固项（目录重建竞态、硬链接/FIFO/junction、根身份 TOCTOU、备份尾部重复）| OPS-LOG §44.2、`dispatch/DRW-0025/T02/known-risks.md` | 已裁定：只修契约内项，范围外 5 条写入 known-risks（owner=supervisor, due=2026-12-31, M9b 加固）；后续每张图的自评审提示必须要求 findings 引用 drawing expect/must_not 或 PRD AC，否则只能记 advisory |
| D-CH9 | `codist.review run --type code` 还要两个隐式前提：`--dispatch-id`+`--self-review-round` 成对传入（否则 `round_context` 从前一条 `review.requested` 推出 round>1 并要求 `--prior-review`）、review 组必须带 `read_only: true`（否则「组缺可用的只读执行凭据」）| OPS-LOG §44.1 | 已写进 OPS-LOG；M9 收口时决定是否让 CLI 在无 `review.requested` 时默认 round=1，以及 `review` 组缺 `read_only` 时是否给出更早的提示 |
