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
| D-CH11 | 预检与 TDD 打架（独立审核已定位）：next.py:543 先算缺失测试模块、:548 才算写集权威，没取差集 → 新建测试文件的 TDD 任务 100% 误杀；run_worker.py --skip-preflight 直接不跑 preflight，连路由门与越权门一起跳过 | operator 转达的独立审核（2026-11-25）、src/codist/next.py:543-548、dispatch/M8/tools/run_worker.py | 一轮极小修补（T06 收尾后）：① next.py 用图纸 declarations.created 与 repair-order write 的并集做差集，只有「磁盘不存在且未获准新建」才报 E_PREFLIGHT_TEST_MISSING；② --skip-preflight 仍跑 preflight()，只豁免 E_PREFLIGHT_* 静态项，绝不豁免 BLOCK_ROUTE_MISMATCH / E_PREFLIGHT_WRITE_UNAUTHORIZED |
| D-CH12 | E_DEPENDS_CYCLE 双表重名 + 文档一码两行（当前 HEAD 的隐藏 bug，由 T04 commit 引入）：codes.py:256(OTHER_CODES) 与 drawing_codes.py:38(DRAWING_CODES) 同名，drawing_codes.py:716 的 DRAWING_CODES|OTHER_CODES 并集静默覆盖原 8.3 图定义；DRAWING-CODES.md:37 与 :617 同名两行；tests/test_drawing_codes_have_fix.py:29 的 rows[code]= 后盖前漏检 | operator 转达的独立审核（2026-11-25）、src/codist/drawing_codes.py:716、docs/DRAWING-CODES.md:37/617 | 同一轮极小修补：删 OTHER_CODES 与文档 617 行、保留 8.3 图唯一权威；删 M9_PRE_DOCUMENTED_CODES 补丁；supervisor_queue 的 QueueError fix 查表改为并认两表；补两条防呆断言（set(DRAWING_CODES).isdisjoint(OTHER_CODES)；文档解析遇重复 code 直接 fail） |
| D-CH13 | worker 自评审起不来（非沙箱限制）：在 codex worker 的 shell 里直接调 `codex` 会解析到 `codex.ps1`，被 PowerShell ExecutionPolicy 拒绝（`SecurityError: UnauthorizedAccess`）；实测 `cmd /c codex --version` 退 0。`scripts/review.py` 本来就有 `.cmd` 垫片处理，所以督导侧一直能跑 | 实测（2026-11-25）：`dispatch/M9/channel-probe/nested-codex.md`（fail）与 `nested-codex-cmd.md`（pass） | 派工书与 `docs/DISPATCH-TEMPLATE.md` 的自评审命令一律写 `cmd /c codex exec …` 或 `py -X utf8 scripts/review.py …`；不再写裸 `codex`。如需固化成门禁，在 `next.py --preflight` 里对 `codex exec` 字面量给 warn |
| D-CH14 | 通道入口与探针缺产品级容错（operator 要求治本）：① Windows 上直接 exec `codex`/`agy` 会命中 `.ps1`，被 ExecutionPolicy 拒（嵌套 shell 必现）；② 探针一次瞬时失败（agy `userinfo: EOF`）即判组不可用并降级，不分 transient/terminal、不重试、不留尝试记录 | 实测 `dispatch/M9/channel-probe/nested-codex*.md`、`dispatch/DRW-0025/T04/agy-out.md.log`；设计见 `dispatch/M9/CHANNEL-ROBUST/DESIGN.md` | 独立一轮 `M9-CHANNEL-ROBUST`（T06 之后）：统一 `resolve_cli`（.exe/.cmd/.ps1/裸名四态，Windows 永不 exec .ps1）、`classify_probe_error` + `probe_retries/probe_backoff_s`（transient 重试、terminal 立即降级、全组失败才 15m/1h/3h）、ops 尝试记录（脱敏）、`codist.review self` 作为 worker 自评审正式入口；不改门禁强度、不新增错误码 |
| D-CH15 | `scripts/review.py` 对「从未产出字节的挂起」无判据：一次 codex 评审挂死 25 分钟、日志 0 字节、CPU 1.1s，`STABLE_SECONDS=20` 不触发；杀掉后 420s 超时重试，43 秒返回 | OPS-LOG §47.4 | 并入 `M9-CHANNEL-ROBUST`：加**首字节超时**（默认 90s 无输出即杀整棵进程树并重试一次） |
| D-CH16 | **宿主 Goal 与 codist 争方向盘**（operator 转达的独立审核）：宿主 Goal 是死循环调度器，会把「合法停机等人类」顶成无限唤醒，诱发 sleep 硬扛 → 终态通知积压；worker 误开 Goal 则写完 `report.md` 仍不收尾。根因之一是交接书「你的目标：…」句式会被当成 goal 触发词 | `dispatch/M9/HANDOVER-PROMPT.md`、D-CH17；裁定见 §九 | 分三层处置：规则重绑定 + 停轮锚点已派 `dispatch/M9/HOST-GOAL/`（T06 收口后立即派）；`agentPreset` 已满足；会话侧告警见 D-CH17（不做） |
| D-CH17 | 「机器督导发现无 wake_packet 却反复 `running: true` 就记 `WARN: unexpected_supervisor_activity`」**当前不可实施**：`dsh_bridge` 只有 `send_prompt`，没有会话状态读接口，要做得先加 `session/list` 客户端 + 轮询 + 阈值，且「督导正在思考/在跑门禁」与「宿主 Goal 空转」在无 wake packet 时不可区分，误报率极高 | `src/codist/dsh_bridge.py`（仅 `send_prompt`）| **不做**：判据不可靠，宁缺勿假。改由 §九 的三条可确证证据（终态通知积压、`Start-Sleep`、交接书句式）兜住，owner=supervisor、due=M9b（若届时有了会话状态接口再评估） |
| D-CH18 | **唤醒推送不可验证**：22:15 到达一条 `trigger: stage=close` 的推送，但本仓无 `run/supervisor/`、无 `wake_packet.json`、无 `codist.supervisor` 进程，且 stage 与施工中的现实相反；推送文本只有相对路径 + trigger，没有 root / at / packet digest，收方无法区分「真推送」「陈旧重放」「伪造」 | OPS-LOG §49；`src/codist/supervisor_wake.py:122` | 并入 R1：推送文本带绝对 root + `at` + `sha256(packet)`，并写明「校验不过就别动」；收方规则（校验不过 = 不动作 + 留痕）同步写进交接书与派工模板 |
| D-CH19 | **测试能把假唤醒推到操作员的真实会话**（D-CH18 的源头）：`tests/test_supervisor_loop.py:86` 真起 `codist.supervisor run` 子进程，`_subprocess_env()` 是全量 `os.environ.copy()`，把 `DSH_WEB_URL`/`DSH_HOME`/`DSH_SESSION_ID` 原样传给被测进程；该进程用 `dsh_transport()` 建 Push 栈，于是 `trigger: stage=close` 被真实投递到当班会话（四次都落在套件运行期间）。`tests/support.py` 无任何 `DSH_` 清洗 | OPS-LOG §49.3；`tests/test_supervisor_loop.py:86,100`；`tests/support.py` | 并入 R2：①`tests/support.py` autouse 置空三个 `DSH_*`，`_subprocess_env()` 显式过滤；断言「任何用例都拿不到非 None 的 push」；②产品侧推送文本带发起方项目根，收方比对 `pwd` 不符只留痕不动作 |
| D-CH20 | `DRW-0025` 的 T06 `deliverables[0].not_consumed` 写着「`supervisor_budget` 纯域判定…M9a 图内无下游任务消费」，与事实矛盾：T05 的 `WakeService._poll/_advance` 已经按 `config.budget_for("code")` 判软预算，因此 `intervene extend` 之后循环会在下一 tick 按旧水位**再次暂停**——图把「谁消费」写错了 | `drawings/DRW-0025.md` T06 deliverables[0]；`src/codist/supervisor_wake.py:265,310`；T06 自评审 P1-1 | 裁定 R1 已放行写 `supervisor_wake.py` 做常驻接线（净增 0 行）；`DRW-0025` rev2 的变更说明里更正 `not_consumed` 措辞 |
| D-CH21 | **为守 400 行把 argparse 写成 `for flag in (...): add_argument(flag)`，反被能力棘轮当成「删了三条存量能力」**：AST 口径的 `enumerate_inventory` 看不见循环里的开关，于是库存 472≠基线 474 且多出未认领的 `#intervene` | `src/codist/supervisor.py:71-73`；`dispatch/M9/T06-RATCHETS/`；实测差集见 OPS-LOG §50.3 | 已修：参数声明写回显式 + 登记 7 条新能力（REQ-176），基线 474→481。**派工模板要加一条**：行数上限只能靠压缩/迁移，不许用「让机器看不见」的折叠语法 |
| D-CH22 | T06 复审越权（D-CH8 第二次复发）：`codex-r1..r5` 的 P1 计数 7→7→5→4→0，其中「重启对账」「`.del` 恢复」「`@1` 兼容」都不在 AC-202 里 | `dispatch/DRW-0025/T06/blocked.md` §阻断点 3；`codex-r4.md` | 裁定 R2 已把验收面钉死为 AC-202 c1–c4 并要求「不引用 AC 或图纸 expect/must_not 的只算 advisory」；四项转债 M9b |
| D-CH23 | **所有 ARCH 版本的 impact 记录共用一份 `impact35-defenses.json`**：rev36–rev40 的 `three_defenses` 讲的都是 rev35 的「`supervisor`/`supervisor_config` planned→existing」，与各自版本不符 | `arch/impacts/PRD-0001.rev40__ARCH-0001.rev3[6-9].json` 与 `rev40.json` 的 `three_defenses.scope_drift` 逐字相同 | 自 rev41 起单版单写（`impact41/42/43-defenses.json`）；历史五条**不追改**（改它等于改历史），登记为复核债：收口批的 astra 批次要能说清「这五条记录讲的是 rev35 的事」 |
| D-CH24 | **`write_record` 撞名生成 `.r2.json`/`.r3.json`**：同一 `(PRD rev40, ARCH revN)` 出现三份记录，我手动把 r3 内容写回规范名并删掉 r2/r3 | `arch/impacts/PRD-0001.rev40__ARCH-0001.rev41.*.json` 的产生与合并 | 工具化：`arch_add_module.py` 改成「干算 → 加宽 → 一次 `write_record`」；`arch_promote.py` 同口径。中间态删除必须留痕（OPS-LOG §51.4） |
| D-CH25 | **派工书让草稿写进 `drawings/`，把门禁打红**：未注册图纸一出现，`09-closure`/`12-review-debt` 立刻报 `E_REVIEW_DEBT_COVERAGE: 已注册图纸 DRW-0026 不在债务清单里` | `dispatch/M9/DRAW-M9B/README.md` §7 原文；`drawings/DRW-0026.md` 于 02:11 出现后门禁变红 | README 改为「草稿落 `dispatch/M9/DRAW-M9B/`，注册时才移入 `drawings/`」；20 分钟内修掉，后续四张图未再复发 |
| D-CH26 | **我把已存在的 `dispatch/M9/arch_bump.py` 整份覆盖了**（转正工具，rev36–rev40 在用），因为 `write` 前没查目标路径是否存在 | `git status` 里该文件显示 `M` 而我以为是 `??` | 从 HEAD 恢复并核对 `--help`；新脚本改名 `arch_add_module.py`；规则：写 `dispatch/M9/*.py` 前先 `Test-Path`，出现 `M` 即停手核对 |
| D-CH27 | **`REQ-171` 的「干跑 `at` 不晚于注册时刻」根本没实现**：`drawing_relations._check_dry_run` 只校验 64 位 hash 与带时区格式；`dry_run.py` 的 `E_DRY_RUN_LATE` 只在落账后再调 `dry_run.run()` 时生效 | `DRW-0027` 出图核对（`dispatch/M9/DRAW-M9B/report-DRW-0027.md` 三栏表第 2 栏） | 归 `DRW-0027/T03`（build）；这也是 M9 余量里第一条**由出图核对发现、而非测试红发现**的实现缺口 |
| D-CH28 | **分工写在派工书里不算，写进图纸 `traces` 才算**：我把 `REQ-11` 的 `AC-17`/`AC-45` 指到 `DRW-0030/T02`，但图纸 `traces.ac_refs` 只写了 `AC-206`，`closure check` 报两条「没有任务认领」 | `closure check --milestone M9` 的两条 `E_MILESTONE_NOT_READY` | `DRW-0030` rev2 amend（只加两条 `ac_refs` + 人工记录路径）；此后出图 checklist 加一条「每个 AC 必须在某任务的 `traces.ac_refs` 里」 |
| D-CH29 | **占位评审必须走模板**：`reviews/<ID>.rev<N>.placeholder.json` 的 `prompt` 要逐字节等于 `review_placeholder.make_placeholder` 的结果，手写被 `E_PLACEHOLDER_SHAPE` 拒 | `drawing check --stage full` 对 `DRW-0026` 的首次注册 | 统一用 `dispatch/M9/placeholder_make.py` / `drawing_register.py`；ARCH 侧三份手写占位也一并重生成 |
| D-CH30 | **注册不写债务表**：`--stage full` 成功只写 `drawings/REGISTRY.json` 与快照，`REVIEW-DEBT` 那条要另跑脚本，否则 `E_REVIEW_DEBT_COVERAGE` 红 | `DRW-0026` 注册后 09-closure/12-review-debt 双红 | `debt_add_drawing.py` 固化这一步；每加一条债同步 `EXPECTED_DEBT_TOTAL` 与 `OUTSTANDING`（本轮 40→48） |
| D-CH31 | **干跑「处置」列出现 `open` 字样即为未闭环**：`dry_run._dispositions` 按 `open/TODO/待定/未处置` 判，我在 `DRW-0027` 的处置里写了错误码 `E_DRY_RUN_OPEN`，被判成「缺口 1 没有有效处置」 | `drawing check --stage full` 的 `E_DRY_RUN_OPEN / 干跑缺口 1 没有有效处置` | 写处置时不引错误码原文；`dry-run.md` 模板注释里写明这条 |
| D-CH32 | **队列激活没投影进 next 路由，机器督导一接手就误判「可以收口」并自我停机**：`next._latest_drawing_for` 只遍历 `drawing.validated`，不看 `drawing.activated`/`drawing.closed`；DRW-0027 已被队列激活（seq 474）但 `collect_facts` 仍取最后一张 validated 且已 closed 的 DRW-0026（三任务全 accepted），`select_stage` 于是返回 `close`，`supervisor_wake._tick` 发 `stage=close` 唤醒并 `request_stop` | `supervisor run --max-ticks 2` 实跑：`{"trigger":"stage=close","head_seq":474,"missing_projection":"REQ-169"}`；事实探针 `stage=close / drawing=DRW-0026 / active_drawing=null / pending_task=null` | 已修（`93bc9ae`）：`next.py` 641/641 行净增 0，按「未闭图最后事件序号」选当前图、全闭时兜底派生 `close/done`，复用 `ledger_core.allowed_roles` 并只采信已注册 `(id, rev)` 的激活；真实账本实测 `dispatch / DRW-0027 / T01` |
| D-CH33 | **「13 门禁全绿」冒充「全量套件全绿」**：`gates.py --no-suite` 不含 unittest，我连续几轮只跑门禁 + 靶向测试就宣布收口，结果 4 个模块里 10 条预存红一直没被发现（6 条 `E_DRY_RUN_OPEN` 来自 `f016902` 的干跑时序门、2 条 BOM 来自 PowerShell 写文件、2 条 `test_ledger_query` 的 `current.jsonl` 引用未登记） | `D-CH32` 修复轮跑全量套件时 `Ran 3750 tests / FAILED (failures=8, errors=2)`；用 `git worktree` 在 `8e3f011` 同环境复现出同样 10 条 | 已清（`1caed6d`）：夹具 `at` 对齐注册时刻、去 BOM、`importlib` 取 `codist.ledger`、登记 5 行引用；全量套件回到 `Ran 3750 tests / OK (skipped=3)` |
| D-CH34 | **`supervisor run --max-ticks N` 会杀掉正在跑的 worker，且重启后陷入「republish 同一条唤醒」死循环**：探测用 `--max-ticks 3` 在派工后立刻退出 → agy 子进程被带走 → 下一轮启动时 fold 把「有 requested 无 envelope」记成 `dispatch.ended(outcome=timeout, reason=timed_out)`；而 `_tick` 第 176 行的条件 `excerpt.reason != STALE` 恒真，于是每次 tick 都走 `_terminal → pause('timed_out')`，表现为「一启动就推同一条唤醒并停机」 | `ops.jsonl`：11:22:57 / 11:23:40 两次 `supervisor.wake.pushed trigger=timed_out`；`ledger seq 478` 的 `dispatch.ended` | 恢复办法（已实测）：① 写一条新的 `task.activated`（清掉 `requested > activation_seq` 的命中）② 归档并删 `run/supervisor/{budget,wake_packet}.json`（旧 dispatch 永远 `status=running`）③ 再起 `supervisor run`。治本方向：非 STALE 的「无 envelope 结束」应当可重派而不是永久 pause——记 M9b 债 |
| D-CH35 | **代码评审通道拿不到「三栏结构化作答」，整条施工链卡在自评审**：`review_channel.review_once` 以 `read_only=True` 跑通道（codex `--sandbox read-only`），却要求评审者把 JSON **写进**临时目录的 `lens-answer.json`；只读沙盒写不了盘 → 读回 `b""` → `E_FIELD_MISSING: /lenses`。另外它不检查执行结果、失败也不回退 `priority=2` 的 agy。叠加因素：`review.code[0].provider` 是 `openai`，而本机 `codex` 配置是 `model_provider = "custom"`，直接 401 | `DRW-0027/T01` worker 的 `report.md`：`codist.review run … → exit 1 / E_FIELD_MISSING: /lenses`；我用 `CHANNEL-PROBE` 复现两次；单独跑 `codex exec -c model_provider="custom"` 得到 `pong / exit 0` | 已修（`b8a5e7f`）：只读通道改从 `--output-last-message`/终端响应取答、解析失败可定位、一号失败回退二号；`.codist/agents.json` 把 provider 改 `custom`。worker 在写报告前 60 秒撞 7200s 墙钟，回执由 `SUPERVISOR-VERIFY.md` 补齐 |
| D-CH36 | **评审报告天生不可放行**：`review.py` 组装报告时把 `coverage` 写成恒空、`independence_declared` 写成恒假（L1004/L1012），brief 还自述「不作为放行依据」。于是即使三栏 accepted、`review check` 通过，督导验收仍报 `E_FIELD_MISSING: /coverage` 停机 | `supervisor.wake.rejected` + `wake packet trigger=E_SUPERVISOR_WAKE_INVALID`；报告实测 `coverage={ac_refs:[],anchors:[],req_refs:[],tasks:[]}`、`independence_declared=false` | 派 `dispatch/M9/REVIEW-BASIS/`：在 `review_schema.py`（889/976）加纯函数汇总三栏 coverage 与独立性证明，`review.py`（2101/2102）只做等量替换；判据是 `RELEASE-PROBE` 报告能过放行判定，**不许**放宽 `check_release_basis` |
| D-CH37 | **L1 派工视图超过 1 KiB 契约，所有 M9 任务一律 `BLOCK_WORKER_CONTEXT`**：`worker._prepare` 在 `ledger_view.build_tier(root,1) > 1024` 时直接拒绝开工，而 M9 的 forbidden 清单本身就有 20 项 | 探针 `BLOCK_WORKER_CONTEXT: L1 exceeds the 1 KiB dispatch contract (1025 bytes)` | `ledger_view` 分级压缩（先 `forbidden` 折成 `{count,sha256}`，再丢 `current_task.goal`，最后压 `deferred`），`worker` 把完整 forbidden 注入 Authority 并严格校验 digest/count；16 个 M9 任务全部 ≤1024（最大 1017） |
| D-CH38 | **督导自己写账本，把「文档与派生一致」这条门禁打红**：`docs/PROGRESS.md` 是从账本派生的快照，任何 `ledger` append 都会让它变旧；`10-plan` 与套件里各有一条测试对它做**逐字节比对**。于是常驻督导每落一条 `task.completed`/`task.accepted`，下一轮门禁与全量套件就必红——不是代码坏了，是没人刷新快照 | 2026-11-26 两处实测：套件 5 条 `E_PROGRESS_STALE`（督导在轮内写了事件）；T03 收口后 `10-plan` 直接红，必须手动 `codist.plan --write` 才恢复绿 | **未修**。修法二选一：① 督导每次 append 后同步刷新 `docs/PROGRESS.md`（在 `_append_at_head` 收口）；② 把该测试改成「与 `plan --check` 当场派生结果比」而不是与提交的字节比。倾向 ①，但要先确认 400 行红线（`supervisor_wake.py` 352/400） |
| D-CH39 | **红步骤核验器要求的东西，仓库里没有任何生产者**：`_parse_red_records` 按**固定列位**解析 `report.md` 证据行（`\| id \| run/x.out \| exit \| sha \|`），`_verify_red_evidence` 还要求 `run/gates.log` 里有对应行、`.out` 里有 `actual_exit:` 尾行。但派工提示只声明 `run/<run_id>/gate-results.json` 是机器记录，`DISPATCH-TEMPLATE.md` 从未规定表格列序，全仓没有工具写 `gates.log`（PRE-M6 第 8 条），也没有任何工具写 `actual_exit:`——这两者只存在于 `test_supervisor_wake.py` 的合成夹具里。`DRW-0027/T03` 是**第一张带红步骤（`expect_exit=1`）的图纸**，这条路径第一次真跑就三条全不满足 | `supervisor.wake.pushed trigger=red_evidence_missing`，`reason=malformed report.md red evidence row for C-01`；实测报告行是 6 列（与已受理的 T01/T02 一致）、`dispatch/DRW-0027/T03/run/gates.log` 停在 16:52 且尾部是 UTF-16 乱码、两份红 `.out` 都没有 `actual_exit` 行 | 消费者改按**形状**取单元格（恰好一个 `run/*.out`、一个退出码、一个 64 位 sha），列序不再固定；`gates.log` 行与 `actual_exit:` 尾行降为**可选一致性旁证**（有则必须与报告/receipt 一致，无则不阻断）；字节哈希、receipt `output_sha256`、`gate-results.json`、mtime「先红后绿」四道检查一字未删。新增 `tests/test_red_evidence.py`（14 例），`worker_receipt.py` 400/400；`test_supervisor_wake.py` 中 `no_actual_exit`/`no_gates_log_line` 两个模式从「必须唤醒」改为「必须放行」 |
| D-CH42 | **指导校验器把「动作—宾语」绑定锁在单行内，跨行 Markdown 列表直接绕过**：`validate_task_guidance` 逐行 `splitlines()` 调用 `_targets_protected`，动作标题行与列路径的列表项各占一行时，路径行没有前置动作词、动作行没有宾语，两行各自通过，而 worker 收到的是完整指令。这不只影响 `preview`：写入、预览、派发复核**复用同一个函数**，等于派工侧这道闸门对跨行写法是敞开的 | `DRW-0028/T01` 修轮 2 官方 `@2` `N01 (P1)`：`src/codist/supervisor_preview.py:114`，静态核对「动作标题 + 换行列表项」仅此分支漏拒 | 修轮 3 裁定：维护「当前生效动作」上下文，空行/新标题/新动作词处重置，继承后仍走原有 W/P/R 判定；否定前导行只豁免被否定的动作；双向用例各五例 |

### 10.1a 未修缺陷与开放问题台账（2026-11-26 21:05 快照）

上表是「发现过什么」；这张表是「现在还坏着什么」。只有这里清零，才谈得上 M9 收口。

| 编号 | 问题 | 状态 | 归属 / 下一步 | 最迟何时修 |
|---|---|---|---|---|
| D-CH38 | 督导写账本会让 `docs/PROGRESS.md` 变旧，`10-plan` 与套件逐字节比对必红 | **未修** | 优先在 `_append_at_head` 收口处刷新快照；注意 `supervisor_wake.py` 352/400 余量 | M9 收口前（否则每轮都要手动 `plan --write`） |
| D-CH40 | `stage=close` 唤醒的理由写「queue exhausted and closed drawings cover the milestone」，但当时 `run/supervisor/queue.json` 还有 `DRW-0028/0030/0029` 三张 pending；报的 `missing_projection: REQ-169` 也已由已收口的 `DRW-0026` T01/T02 覆盖 | **待核实** | 定位 `stage=close` 的投影来源（`next` 投影 vs `closure` 投影），确认是文案错、还是收口判定真的没把队列算进去 | M9 收口判据之前（现在它给的是错误理由，会误导收口） |
| D-CH41 | 唤醒包没有投递序号：已消费的包会被再投一次给 agent 通道。今天两次：① `stage=close`（18:19:12，sha `0e79c90e…`）在 18:22 重投；② `E_SUPERVISOR_WAKE_INVALID`（19:19:37，sha `5227677…`）在 19:22 重投 | **未修（已 2 次）** | 给唤醒投递加单调 `delivery_seq`，消费后落 `wake.consumed` 事件；投递前比对最后序号。每次重投都要我多花一轮核对，且存在「操作员按旧包重复动作」的风险 | 可排在 D-CH38 之后，但已经重复两次，建议提前 |
| 开放问题 A | ARCH L263 声明 `supervisor` 子命令为 `queue/logs/wait/intervene/preview/handover/run/status`，代码 `COMMANDS` 是 `check-config/run/logs/queue/wait/intervene`：`preview`（→ DRW-0028 T01/T02）与 `handover`（→ DRW-0030）有图纸归属，**`status` 没有任何图纸认领** | **已裁定：选项一（操作员 2026-11-26 18:50）** | 在 `DRW-0028` 追加 `T05` 实现 `supervisor status`（只读一行 JSON），不新增 AC、不动 ARCH 声明。**唯一干净窗口 = T04 受理后的 `stage=close` 停机时刻**（轮内 amend 会把 T01 白跑；收口后 amend 则队列已推进到 DRW-0030，reopen 会两张 open 图）。施工单已备：`dispatch/M9/STATUS-SUBCOMMAND/PLAN.md` | DRW-0028 收口唤醒时立即执行 |
| 开放问题 B | 非 `STALE` 的 `dispatch.ended`（如通道崩溃 `channel_failure`）会让该任务停在 `pause`，没有重派路径，只能人工再写 `task.activated` | 设计待确认 | 若确认为「操作员闸门」就写进文档；若不是，需要在 `_terminal` 里给 `channel_failure` 一条有界重试 | 随 D-CH38 一起定 |
| 文档债 C | `DISPATCH-TEMPLATE.md` 至今没有规定 `report.md` 红证据表的列序与必填项；消费者已改成「按形状取值」兜住，但生产者仍是猜的 | **已修（2026-11-26 18:45）** | 已在模板「回执」节写死六列格式 + 示例 + 三条判据（真实文件 / sha 与 receipt 一致 / mtime 先红后绿），并声明 `gates.log` 行与 `actual_exit:` 为可选一致项 | 已闭合 |
| 文档债 D | `dispatch/DRW-0027/T03/run/gates.log` 尾部是 UTF-16 乱码（442 行里末段不可读），且全仓没有写它的工具（PRE-M6 第 8 条）。D-CH39 已把「必须有它」降为旁证，但文件本身仍脏 | 已知 | 只追加 `ANNOTATION` 说明该段损坏、不得据以判读；不删旧行 | 收口举证时要说明 |
| 流程说明 E | 施工轮内跑 `09-closure`/`05-arch` 必红：worker 一落 `src/codist/<planned 模块>.py`，`E_ARCH_MODULE_UNMAPPED` 立刻出现（2026-11-26 18:38 实测：`supervisor_preview.py` 24 KB 刚落地，`09-closure exit=2`）。这是 ARCH rev40 已写明的口径「施工期告警、转正前禁止 register 与收口」 | 已知设计，不是回归 | 判定门禁只在轮末 ARCH 把 `planned → existing` 转正之后跑；轮内只跑靶向测试，**不拿 13 门禁当轮内健康信号** | 每次派工都适用 |
| 编号说明 | `D-CH10` 从未使用（表里 1–9 后直接 11），不是漏记 | — | 保留空号，方便对齐历史对话 | — |

**2026-11-26 21:02 起：`DRW-0028/T01` 修轮 3 在飞**（`dispatch D-ef844a73ed…`，`run f8bb6a3ad8…`）。
官方 `@2`（`reviews/D-9d1bb5ec…`，`fail`，`P1×1 / P2×2 / P3×3`）裁定为：`N01`（D-CH42 跨行归属）、`N02`（回滚失败被 `suppress(Exception)` 静默吞掉）、`N03`（逐任务装配 `OSError` 从 CLI 逸出）三条阻断；`A01`（预览与正式派工重复定义指令段）维持非阻断，由 `C-03` 全文比较器兜住，不重构；`U01`/`U02` 为已授权的冻结常量同步。
起点条件 `B01`–`B05` 已由修轮 2 全量闭环，`@2` 一条未再出现。
`.codist/agents.json` 的 `supervisor.task_budget_s` 已改 `{default:1800, code:3600}`，本轮 `budget.json` 实测 `base_budget_s=3600`（配置在进程启动时解析，旧进程用 1800、新进程用 3600）。

**修轮 3 结果（21:34 官方 `@3`，`reviews/D-ef844a73…`，仍 `fail`）**：`N02`（回滚静默）已闭环；`B06`(P1)/`B07`/`B08`/`N01`/`N03` 新开或未闭。其中 `N01` 是 R3 修法的**反向副作用**——跨行继承让「已结束的写句」把写意图传给下一段中性资料清单，合法指导被拒。
**21:38 起：修轮 4 在飞**，裁定不再打补丁而是换机制：W-02 从「猜意图」翻成**默认拒绝**（敏感提及 = 禁写集路径 / 契约字段名；句内未被否定的写动词一票否决；只读标记可同句绑定或从只读引导行继承；**写上下文一律不继承**）。理由：「跨行丢关联」是意图推断的固有面，补一个边界长一个边界，三轮已证。附带裁定：`N03` 在失败点分类、`B07` 读者与写方共用同一把锁、`B08` 写路径 `OSError` 统一分类。

### 10.2 M9b 施工进度与下一步（2026-11-26 08:50 快照）

**2026-11-26 08:45 起状态切换**：`DRW-0025`、`DRW-0026` 已 `drawing.closed`（seq 472/473），九条 `task.accepted` 落账（seq 463–471）；
四张待建图全部入队（`DRW-0027`/`DRW-0028`/`DRW-0030`/`DRW-0029`，`queue.json` epoch 5），队列 `active` 第一次真正指向 `DRW-0027`。
机器督导首跑（`--max-ticks 2`）暴露 D-CH32，修复单在 `dispatch/M9/QUEUE-PROJECTION/`。

五张图 rev1 全部注册（`DRW-0030` 已 rev2、`DRW-0026` 已 rev2）。ARCH 已到 **rev45**。
任务级进度：

| 图 | 任务 | 状态 | 证据 / 备注 |
|---|---|---|---|
| `DRW-0025` | T01–T06 | **accepted + closed** | seq 463–468 受理；seq 473 闭图 |
| `DRW-0026` | T01–T03 | **accepted + closed** | seq 469–471 受理；seq 472 闭图（rev2） |
| `DRW-0027` | T01/T02 | 未开工（`align`，零改码） | 只需逐字复跑 8 条既有 AC 命令并留收据；队列 active 已指向本图 |
| `DRW-0027` | T03 | **done 待验收** | 干跑时序门（`at ≤ 注册时刻`）已补：`drawing_relations.py` 398/400、新测试 197/200、R3 `P0=0/P1=0`；督导已复跑 56 tests OK |
| `DRW-0028` | T01–T04 | 未开工 | 派工书 `dispatch/DRW-0028/T01/prompt.md` 已就绪（`supervisor.py` 396/400，先腾再增 ≤4 行） |
| `DRW-0029` | T01–T05 | 未开工 | 三个 planned 域模块（judge/authority/converge）待落盘 |
| `DRW-0030` | T01–T04 | 未开工 | rev2 已把 `AC-17`/`AC-45` 写进 T02 的 `traces` |

**下一步（严格顺序，别跳）**：

1. `DRW-0026/T02` 收口 → ARCH **rev45** 把 `ledger_close` 由 planned 转 existing（否则 `09-closure` 报 `E_ARCH_MODULE_UNMAPPED`）。
2. 注册 `DRW-0026` **rev2**（要等 T02 的 `test_close_projection_no_self_waiver` 与 `test_tier4_rejected_outside_close_stage` 落盘，
   否则 `E_CREATED_COVERAGE` 会拦——见 OPS-LOG §54.3）→ 补占位债 → `EXPECTED_DEBT_TOTAL` +1。
3. `DRW-0026/T03`（四层删缓存逐字节重建）→ 整图 `DRW-0026` 可 closed。
4. `DRW-0027/T01`+`T02`（align，便宜）→ 整图 closed。
5. `DRW-0028/T01`（preview）→ 注意 `supervisor.py` 396/400：T01/T02/T03/T04 都要动它，**必须串行**，
   每轮结束都要核行数（这是本里程碑最容易连环超限的地方）。
6. `DRW-0029`（5 任务，四禁区判据最重）→ 落盘后 ARCH rev46+ 转正三个模块。
7. `DRW-0030`（4 任务，租约/交接/adhoc）。
8. 收口批：评审债 50 条清零、`docs/teaching/M9.json`、`ownership.py` 棘轮例外（**必须排在最后两步之前**）、
   T01–T04 的 `task.accepted` 链、`dispatch/M9/CLOSURE.md` 定稿。

**已知会被打红的三处**（不是缺陷，是顺序）：

- 新模块落盘但 ARCH 仍 `planned` → `09-closure` 的 `E_ARCH_MODULE_UNMAPPED`；转正即消。
- 图纸 amend 而后续任务的测试方法未落盘 → `E_CREATED_COVERAGE`；所以注册要在施工之后。
- 施工轮中 `docs/PROGRESS.md` 会随账本变化过期 → 每轮收口后跑 `codist.plan --write`。


## 九、裁定：宿主 Goal 与 codist 长程编排权（2026-11-25，operator 转达审核）

**结论**：审核的**诊断成立、分层方向正确**，但三条细则里有**一条已满足、一条不可实施**，按「只采纳能落地且能证伪的部分」处置。

### 9.1 逐层裁定

| 审核建议 | 裁定 | 依据 / 落点 |
|---|---|---|
| L1 规则重绑定（`doctor.py RULES_BODY`）| **采纳**，但**代码在 R1 单、本仓规则现在就落** | `RULES_BODY` 改正文必须同时升 `RULES_VERSION`（1→2）并修 `tests/test_rules_injection.py:289` 硬写的版本字面量；本仓 `AGENTS.md` 没有注入块（`rules check` 长期 MISSING），所以本仓规则由督导直接写进 `AGENTS.md` 新增的「长程编排权归属」节 |
| L1 交接书句式 | **采纳**（这条是本次事故的真根因）| `dispatch/M9/HANDOVER-PROMPT.md` 的「你的目标：…」已改为「**本班职责**：…」并加禁令；本会话确实照着那句建过一次宿主 Goal，症状与审核预测完全一致（等全量套件时用 `Start-Sleep` 占 Turn，终态通知在队列里积压）。当前宿主侧 goal 已为空 |
| L2 CLI 停轮锚点（`delegated_to` / `next_agent_action`）| **采纳但窄化** | 只加在**派工/入队这两个「我要去等」的出口**：`supervisor queue` 的 stdout 包装、`scripts/dispatch_session.py new`、`dispatch/M9/dispatch_worker.py`。**不加**到 `codist.next` 与 `run/supervisor/wake.json`（`codist/next@1` 与 `codist/supervisor-wake@1` 都有消费者，包装层加字段才是纯加性）；`supervisor.py` 已顶 400 行上限，必须净增 0 行 |
| L2 worker 提示词首句 | **采纳** | `src/codist/worker.py` 399 行，最多净增 1 行 |
| L3 建会话锁 `agentPreset: "standard"` | **已满足，无需改动** | `scripts/dispatch_session.py:67` 已经是 `"agentPreset": "standard"`；全仓只有这一处建会话，没有第二入口 |
| L3 `WARN: unexpected_supervisor_activity` | **不采纳（D-CH17）** | `dsh_bridge` 没有会话状态读接口，要做得先造 `session/list` 客户端 + 轮询 + 阈值；且「无 wake packet 时督导在思考」与「宿主 Goal 空转」不可区分，误报率极高。**诊断不需要这条告警也能落地**：禁句 + 停轮锚点 + 交接书改句式已覆盖成因 |

### 9.2 落地顺序（2026-11-25 23:15 调整：把 D-CH19 提到最前）

1. **现在（督导自己写，零代码、零套件影响）**：`AGENTS.md` 新节、`HANDOVER-PROMPT.md` 两处、本文件 §九、OPS-LOG §48。
2. **T06 收口后第一单：R0 = D-CH19 测试隔离**（只动 `tests/`，约 10 行：`tests/support.py` autouse 置空三个 `DSH_*`
   + `test_supervisor_loop._subprocess_env()` 显式 pop + 一条「清洗后 transport 必为 None」的断言）。
   提前的理由：T06 的 07 步会跑 `tests.test_supervisor_loop`（真起 supervisor），**每跑一次就往操作员会话喷一条假唤醒**；
   这条不修，后面每一轮施工都在给 operator 制造噪声，而且分不清真假停机信号。
3. **紧接着：R1 = `dispatch/M9/HOST-GOAL/`**（停轮锚点 + 规则注入 + 推送带 root/at/sha256，约 30 行 + 4 条断言）。
4. **再：R2 = `dispatch/M9/CHANNEL-ROBUST/`**（D-CH11/12/14/15 + 交付 4 的产品侧 root 比对）。
5. **收口批次**：`DRW-0025` rev2（T06 用例拆文件、`confirmation.at`）、欠账销账、`CLOSURE.md`。


### 9.3 对审核的一处纠正

审核说「连同上一问合计不到 35 行改动、通吃所有宿主」。**规则与锚点部分成立**；L3 的会话侧告警不成立——它要么不可实施（无接口），要么得新增 HTTP 客户端与轮询（远超 35 行）。本仓按 R19「宁缺勿假」处理：宁可少一层告警，不落一个会误报的判据。

## 十、M9 剩余路线图（`closure check --milestone M9` 2026-11-26 02:12 = **91 gap**：`E_MILESTONE_NOT_READY` 58 / `E_AC_UNREACHABLE` 31 / `E_ARCH_RATCHET` 1 / `E_TEACHING_MISSING` 1；T06 收口后从 97 降到 91）

`DRW-0025` 只覆盖 REQ-172/173/174。M9 还有 **10 条需求**没有任何图纸覆盖，按能力聚合成 5 张图（每张 3–5 个任务）：

| 图（建议号） | 覆盖 REQ | 要落的东西 | 关键验收 |
|---|---|---|---|
| DRW-0026 | REQ-169 | `ledger view --tier 3\|4` + `ledger query`（过滤/归档收据/L4 只在 stage=close）| 四层投影删缓存重算逐字节一致；L3 不整扫归档 |
| DRW-0027 | REQ-170 + REQ-171 | agy 适配器极性隔离（`--mode plan` vs `accept-edits`）+ 注册干跑隔离（禁写 `dry-run.md`/`placeholder.json`）| 只读侧不许出现 `accept-edits`/`dangerously-skip-permissions`；干跑 hash/at 完整 |
| DRW-0028 | REQ-175 + REQ-177 | `supervisor preview --drawing`（预派生提示词 + 三轴校验）+ `dispatch/briefs/YYYY-MM-DD.md` | 削弱禁写集必拒；同日多次触发递增到 `-NN`、≤30 行 |
| DRW-0029 | REQ-178 + REQ-179 | 四禁区代决权落账 + 未收敛轮键阶梯（K=2 停重派）| 同键 review/信封计 1、异键 +1；二次 argue 挂 `BLOCK_VERDICT_CONFLICT` |
| DRW-0030 | REQ-180 + REQ-181 | lease/handover（单会话单项目、epoch+1）+ adhoc 临时任务 | worker/reviewer/旧 epoch 一律 `capability.denied`；写类 adhoc 必须先排空 |

另两条要单独判：

- **REQ-08 / REQ-11**（fold 里的重试与预算、判断归 agent 落账归代码）：`docs/plan.milestones.json` 确实把它们映射到 M9，但 DRW-0025 的 `scope.req_refs` 没含它们。**先判是「该图漏登」还是「还没做」**——`AC-13` 当前退出 2、`AC-16` 退出 1 且目标模块 `test_supervisor_judge` 不存在，看起来至少 `AC-16`/REQ-11 的 judge 接口**还没实现**（→ 归入 DRW-0029 或单开一小图）；判完再决定是 amend DRW-0025 还是补图。
- **`E_ARCH_RATCHET` ownership.py**：例外 `due=M9@2027-03-31` 锚在当前收口里程碑上，收口动作会自己引爆它——必须排在收口批次**倒数第二步**之前处理（真拆或改锚 M9b + owner/due）。
- `docs/teaching/M9.json`、`AC-13/16/17/45` 的人工记录：收口批次内补齐。

### 10.1 AC 命令级实测盘点（2026-11-26 02:10，逐条跑过）

把 M9 剩余 11 条需求的 AC `verify.cases[].cmd` 抽出来，逐条查「测试方法是否存在」，**并跑了已存在的那些**：

| AC | case | 目标测试 | 状态 |
|---|---|---|---|
| AC-195（REQ-169） | c1/c2/c3 | `tests/test_ledger_query.py` 三个方法 | **全缺** → 真有活 |
| AC-196（REQ-170） | c1/c2/c3 | `test_channel_adapter.py:267/450/227` | **已存在且绿** |
| AC-197（REQ-171） | c1–c5 | `test_worker_entry.py:291` 等五个 | **已存在且绿** |
| AC-201（REQ-175） | c1–c5 | `tests/test_supervisor_preview.py` 五个 | **全缺** |
| AC-203（REQ-177） | c1–c4 | `tests/test_supervisor_briefs.py` 四个 | **全缺** |
| AC-204（REQ-178） | c1–c5 | `tests/test_supervisor_authority.py` 五个 | **全缺** |
| AC-205（REQ-179） | c1–c5 | `tests/test_supervisor_converge.py` 五个 | **全缺** |
| AC-206（REQ-180） | c1–c4 | `tests/test_supervisor_handover.py` 四个 | **全缺** |
| AC-207（REQ-181） | c1–c4 | `tests/test_supervisor_adhoc.py` 四个 | **全缺** |
| AC-13（REQ-08） | — | `supervisor dry-run --ticks 1` | 缺子命令 |
| AC-16（REQ-11） | — | `tests.test_supervisor_judge` | 缺模块 |

两条结论，直接影响 M9 剩余量的估算：

1. **REQ-170 / REQ-171 已经在 M8C 落地**（ARCH rev32 / PRD rev38 那批，8 条 AC 测试全绿），
   只是 `docs/plan.milestones.json` 把归属记在 M9，于是被算成「无图纸覆盖」。
   → `DRW-0027` 应写成 **`align` 图**（kind ∈ {build, fix, integration, baseline, repair, fix-only, align}），
   产出是「已满足 / 有偏差 / 缺失」三栏表 + 证据步，**不是重写**。重写等于自造返工。
2. **REQ-11 的 judge 接口需要新模块 `supervisor_judge`**（`supervisor.py` 已 396/400，`supervisor_budget` 396/400，
   三个 service/domain 模块也都顶格）。ARCH 现有清单里没有它 → 出 `DRW-0029` 前必须先做一次 **ARCH rev41**：
   只在 `modules[]` 增一条 `{id: supervisor_judge, component: supervisor, layer: domain, status: planned}`，
   M9 `target_state` 行模块列表同步 +1、陈述里「12 个规划模块」改「13 个」。
   这**不命中四条 ARCH 禁区**（不是删/推翻 ADR、不是删层或既有层间边、不是增删 technology），可由督导凭
   `capability_ref` 自签，不必等操作员。

M9 剩余真实施工量（按 AC case 数）：`DRW-0026` 3 + `DRW-0028` 9 + `DRW-0029` 10 + `DRW-0030` 8 + `DRW-0027` ≈0 = **30 个 case**，
比原来估的「97 gap 全要新写」小得多——gap 数把「无图纸覆盖」和「未实现」算成了一件事。


