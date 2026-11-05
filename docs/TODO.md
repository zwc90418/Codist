# 待办（等图纸或后续里程碑处理）

> 这里只记**已确认要做、但现在不做**的项；每条写清触发时机与验收方式。
> 历史快照（2026-11-04 第 13 轮后；**当前状态见下方「M3 状态」**）：PRD-0001 **rev17**（`fbf19548…`，90 条需求 / 109 条验收）已注册；M1 收口 seq **148**、M2 收口 seq **149**，两者 `event_digest_matches:true`、`gaps:[]`；账本 **149** 条；9 张图 `audit` 全 0；全量 **1270 tests OK**；`DRW-0005` rev5（`@4`，seq 115/116）是历史 `@4` 图，`DRW-0001` 已到 rev27（`@5`，seq 146/147）。以下旧条目（rev2–rev4 时期）保留原文作为历史。

## M3 状态（2026-11-05）

> 事实：M3 三图 `DRW-0011`/`DRW-0012`/`DRW-0013` 已注册（`@6` + ARCH-0001 rev3 pin），17 条 M3 REQ 全覆盖；账本 **165** 条，M3 收口为 `milestone.closed` **seq164**（首次）与 **seq165**（修掉 `flow note post` 随机输出后重收口），`closure check --milestone M3` → `ok:true` / `gaps:[]` / `event_digest_matches:true`；全量 **1797 tests OK**，12 张图 audit 0。M1/M2 的 seq159/160 仍 `ok:true`/`gaps:[]`（`event_digest_matches` 因后续 M3 事件为 false，未重收口）。详见 `dispatch/M3/B6/report.md`。

| 仍开着的 M3 欠账 | owner | 到期 |
|---|---|---|
| review 机器化（REQ-72/14/15/17/57）：M3 用 `reviews/PRD-0001.rev17.review.json` + codex 收据，未建 `review.jsonl` | supervisor | M4 |
| `milestones.confirmed` rev17：最新仍是 seq85/rev16，M3 未补 | supervisor | M4 |
| `tests/fixtures/{close-cycle,amend-cycle,scope-change}` 是一次性夹具：重跑收口证据前必须 `git checkout --` 并删 `*.rev2.json` | supervisor | M4（修夹具隔离） |
| B3 四档语义债务（`dispatch/DRW-0011/T05/codex-review.md`）：`crash→2`、`auth→4` 映射已落，但缺“默认推进条件”与“认证失败 vs 施工授权失败”的区分 | supervisor | M4（随 dispatch 第二轮）；验收：默认推进条件、认证失败、施工授权失败三面各有正/反例测试 |

## 第 13 轮状态（2026-11-04，M1 在 `@5` 下收口）

> 事实：`DRW-0001` **rev27**（`codist/drawing@5`，`drawing_hash=1e3a792d…`，override **146** / validated **147**；rev26 是同一轮的初版，override 144 / validated 145）；`audit` 从 **101 → 0**；M1 重收口为 `milestone.closed` **seq 148**（旧 seq 75 原样保留为历史），`closure check --milestone M1` → `ok:true`、`gaps:[]`、`event_digest_matches:true`；M2 的 seq 143 与 `DRW-0002/0003` 未动（两图 `audit` 仍 0）。范围纠偏：REQ-06（`plan.milestones.json` 属 M3）移出本图 `scope`，M1 的 32 条 REQ 一条未减（记录：`dispatch/DRW-0001/rev26/scope-change.md`）。工具补一条：`drawings/archive/<id>.rev<rev>.md` 历史正文快照是被引用旧 revision 的可核验契约来源（必须过 `drawing_hash` 与账本事件，不猜，两条用例锁住）。

| 仍开着的欠账 | owner | 到期 |
|---|---|---|
| claims 条款级（REQ-76）**已关闭（A2）**：正式 `reqdiscuss/codist/claims.json` 已换成 `codist/source-claims@2`（1129 条，逐条 verdict/target/digest），`claims check --strict` 0、`undecided=0`、`sources check` 0、全量 **1317 tests OK**；codex P0=0/P1=0/P2=1（物理行多句共享判定，owner=supervisor，下次 claims 迭代） | supervisor | 已关闭 |
| REQ-74 三条 + `--help` 弱证据 **已关闭（A3）**：`DRW-0004` rev5（override seq150 / validated seq151），close/reopen CLI + 三条检查器落地，audit 0，全量 **1354 tests OK**；P2=固定 fixture 一次性（A6b 重收口前重置） | supervisor | 已关闭 |
| `E_ENTRY_RELABELED` **已扩到“同 CLI 不同子命令”**（A6a + A6a-fix）：`{python} -m <module>` 模块根相同即同族；保留 ref/声明模块/handover/wiring/同图豁免；9 图 audit 0，全量 **1423 tests OK**，codex-fix P0=0/P1=0/P2=0 | supervisor | 已关闭 |
| `DRW-0002` / `DRW-0003` 引用 `DRW-0001` rev25 **已升 rev28**（A6b）：0002 rev25 / 0003 rev16 均 `@6` + ARCH pin，ref 指向 rev28；0002 EP-11 升 DRW-0004 rev5 | supervisor | 已关闭 |
| `DRW-0001` T03 收据覆盖 **已补 rev28**（A6b）：D-05 shape 覆盖 rev24/26/27/28，`T03-receipt-rev28.md` 已并入 `dispatch/DRW-0001/T03/receipt.md` | supervisor | 已关闭 |
| `DRW-0001` 的 `expected[]`：rev27 的 14 条**已全部** `kind:"machine"` 且 `run` 指向真实 C-xx；A6b 只收紧 X-10 的断言面（补命令/退出码），`done_when.evidence` 未动 | supervisor | 已关闭 |

## 需求与可追溯性

- [ ] **REQ-37 要先于一切图纸活**：`drawing_prd` 拿磁盘上的 `prd/<id>.md` 对 revision，所以 rev2 一注册，钉 rev1 的 DRW-0001 立刻报 `E_PRD_HASH_MISMATCH`。**不要按旧 fix 把它重签成 rev2**——那会掩盖问题。正确做法是让历史版本走 registry 与账本，只有新 revision 的图纸才要求钉最新。
- [ ] **rev2 带来的七条新码**：`E_TERM_UNDEFINED`、`E_FIELD_NO_REQUIREMENT`、`E_STEP_USES_LATER_ENTRYPOINT`、`E_ENTRY_CREATED_TWICE`、`E_MODULE_UNREACHABLE`、`E_DRY_RUN_MISSING`、`E_DRY_RUN_OPEN`。
- [ ] **rev2 带来的六块实现**：`glossary`（REQ-41）、字段与需求互指加 `intent` / `prerequisite` 词表（REQ-42）、图纸 L1 关系层（REQ-43）、签署前干跑门禁（REQ-44）、`kind: baseline` 任务（REQ-45）、里程碑起止状态与 `after`（REQ-46）。
- [ ] **DRW-0001 重出**：等 REQ-37 落地之后再出图；现有 rev1 保留作为"PRD 升版把旧图打红"的实证。
- [ ] **里程碑划分待确认**：六个里程碑加一组跨里程碑，40 条需求全部有归属；确认后先实现 `codist.milestones` 生成器，再由它写 `docs/plan.milestones.json`（手写不算数）。
- [ ] **M1 图纸的缺口**：轮转与归档（REQ-04）、图纸校验器里尚未实现的部分、以及已经写成代码却没写上断言的那些。
- [ ] **任务跳过与复活（REQ-40）**：事件闭集 30 → 31（`task.resumed`）、`task.skipped` 的 payload 加 `kind: superseded|deferred` 与 `superseded_by`、下游依赖自动改指；`task.skipped` 目前只从 `pending / current` 出发，状态机与 fold 一起改。
- [x] **里程碑生成器 `codist.milestones`**：**已实现**——`propose` / `check` / `confirm` 三个子命令、`milestones.confirmed` 事件与 `docs/plan.milestones.json` 产物均在；截至 2026-11-04 账本有 17 条 `milestones.confirmed`（最新 seq85 / PRD rev16；rev17 的确认仍是一个已知审计缺口，见 M3 前置债务表）。
- [ ] **图纸码表 46 → 51、blocked 码 7 → 8**：`E_SCOPE_FROZEN`、`E_AMEND_OUT_OF_SCOPE`、`E_REVISION_DROPS_ACCEPTED`、`E_DEPEND_UNKNOWN_DRAWING`、`E_DEPEND_SKIPPED`，以及 `BLOCK_AMEND_BUDGET`；实现时一起加入，并把 REQ-25 从"46 个（已实现）"改成实现后的实数。
- [ ] **`codist.drawing amend`**：版本差集门禁（REQ-35、REQ-38、REQ-39）——全项目第一个"新旧版本比较"的校验，`prd_registration` 与 `drawing_registry` 现在都只查到"版本单调递增 + 同版本不许改"。
- [ ] **PRD 版本回溯（REQ-37）**：`drawing_prd` 现在拿磁盘上的 `prd/<id>.md` 对 revision，所以 PRD 一升版旧图全废；要改成历史版本走 registry 与账本，只有新 revision 的图纸才要求钉最新。
- [ ] **跨图依赖（REQ-36）**：任务 `depends_on` 现在只能指同一张图，要允许 `DRW-0002/T01`；图纸 schema、图校验与派工三处一起改。
- [ ] **五片 skill 一个都还没写**：`skills/` 下只有 `codist-drawing` 草稿，它现在只是"出图"那片的一部分；路由片、记需求、出 PRD、评审、督导四片都还是空的。`codist.doctor --skills` 与 `codist.next` 也没有。
- [ ] **规则块模板还没有落成文件**：REQ-29 要求"整块复制追加到尾部"，但模板本身（版本、digest、块标记、四种目标文件的检测表）还没写。
- [ ] **争议流程补一步「回发证据要求自查」**：确认第二步执行者（裁判 or 直接问人）之后加进 `FLOW`。
- [ ] **FLOW 的心跳自相矛盾**：§4.1 说心跳 5 s，§5 的 tick 第 6 步是"写心跳"，而 tick 间隔 2 s —— 等于每 2 s 写一次。要么改成节流（距上次 ≥5 s 才写），要么把 §4.1 改成 2 s。
- [ ] **进度报告是"已实现但没被图纸认领"的债**：代码在（`codist.plan`），但按新规则它要被第一个里程碑图纸的 `scope` 覆盖、被任务引用，否则账本上等于没人认领。
- [ ] **L1 条款级锚点（约 500 条）**：章节级判完再定；L1 才能抓"节内某句话被丢"。
- [ ] **L2 双盲抽取**：已定要进第一个里程碑（⑧）。L0/L1 拿同一批文档比同一批产物，有共同盲区；只有独立抽一遍才能碰到。

## 等下一版图纸 / M2

- [ ] **任务断言不要写死产物版本**：上一版图纸的断言写的是 `rev1.json`，rev2 签完就对不上。规则保留：断言用 `rev<n>.json` 或当前 revision 的产物名。

- [ ] **DRAWING 样例补齐**：`reqdiscuss/codist/DRAWING.draft.md` §10 的样例还缺 `milestone` / `scope` 与每个任务的 `deliverables` / `expected` / `must_not`，且 `traces.prd.hash` 是 `prd@1` 时的旧值；图纸格式下次变动时一起重算（样例的 `drawing_hash` 目前由测试锁定）。
- [ ] **图纸 registry 与账本缺事件**：若 registry 有条目但账本没有 `drawing.validated` 事件，当前会在 commit 时补事件（把账本当派生物）；这与"账本是主判据"相反。M2 前要么拒绝并给重建命令，要么明确 registry 可作为冷启动缓存。
- [ ] **跨进程锁测试**：用独立进程持锁，验证第二个写者收到 `LedgerBusy`、CLI 返回 4。当前测试只覆盖单进程与 mock。
- [ ] **启动器与解释器解析**：`REQUIREMENTS` 约定的 `bin/codist` / `bin/codist.cmd` 与 `CODIST_PYTHON` 尚未实现；新机器目前靠 `PYTHONPATH=src` 或 `pip install -e .`。实现后 `{python}` 由启动器一处解析。
- [ ] **剩余 28 类事件的 payload 形状校验**：`ledger.validate_payload` 目前只约束 `prd.registered` 与 `drawing.validated`；事件生产者落地时逐类补。
- [x] **账本 `verify` 命令**：**已实现**——`ledger verify --full / --schema / --payload-limit` 均可用（2026-11-04 实测 `--full` exit 0）；`--refs-committed` 不在当前 CLI（如仍需要，另开条目）。
- [ ] **分段轮转与归档**：8 MiB / 20000 条、HEAD 段边界、归档不可变；M1 只有单段。

## 等数据量上来后

- [ ] **PRD 产物体积**：`confirmation.projection` 让 PRD 从 ~540 行涨到 ~1090 行，注册产物 ~29 KB。若后续 PRD 普遍超过 100 条 AC，再评估把投影放独立 sidecar（需改契约）。
- [ ] **snapshot 生成**：目前 `snapshot_seq` 恒为 0；归档轮转时再实现。

## 工具性小项

- [ ] **`prd confirm` 辅助命令**：自动把当前 req/ac 写入 `projection`、重算 digest，减少手改出错。
- [ ] **`register` 的 `--json` 输出**：目前成功/失败都是 JSON，但人类可读版（差异、下一步）还没做。
- [ ] **写图 skill 完整化（等开发进度到位、需要实测时）**：`skills/codist-drawing/SKILL.md` 目前是草稿，frontmatter、触发条件、输入输出、完整示例和失败案例都要补；验收方式是让一个没有上下文的 agent 只凭 skill + PRD 写出一张能通过 `codist.drawing check` 的图，并记录卡点。未完成前不得当作正式 skill 发布。
- [ ] **写图 skill 接入 DSH**：`skills/codist-drawing/SKILL.md` 已是仓库内 agent 说明，但还没注册进 DSH 技能目录；封装时把 frontmatter 与触发条件接到技能清单。
## 第二轮干跑带出来的

- [ ] **PRD rev2 要写清"切段对消费者透明"**：REQ-04 里的"运行期只读最新段"与"派生视图必须看到全量"目前互相拉扯。rev3 图纸用 T04 落地了行为（读取面收到账本一处），但需求文字还没认领；下次升版补一条 REQ，否则同类接缝还会再漏。
- [ ] **事件闭集计数**：PRD 写 31 类，代码 30 类（已含 `milestones.confirmed`），补上 `supervisor.handover` / `task.resumed` 后应为 32，随 PRD rev2 一起改准。
- [ ] **图纸负例的"作弊开关"惯例**：rev2 起改用 `--root tests/fixtures/...` 这类真实输入，不再写 `--tamper head` 这种不存在的旗标；后续图纸沿用。

## 三路评审（rev3 → rev4）带出来的需求级缺口

- [ ] **历史读取面没有需求**：REQ-04 写"运行期只读最新段"，但 `prd register` 的幂等判断、`drawing check` 找 `prd.registered` 都要查历史。PRD 需要一条"跨段读取面"的 REQ + AC；现在 T04 只能挂 AC-06，而 AC-06（"存在归档段"）证明不了"派生不丢事件"。
- [ ] **`system.recovered` 的发起者未定义**：AC-07 只说"HEAD 与链不符才写"，没说谁写、用哪个能力。代码里 `system.recovered` 不在能力表，默认只有 supervisor 能发，实施时必然写不进去。PRD rev2 要写清"发起者 + 能力 + 幂等键"。
- [ ] **环境谓词缺失**：`prerequisite` 闭集只有 `prd_registered` / `task_accepted` / `milestone_confirmed`。干净 checkout 上 `python -m codist.ledger` 会 `ModuleNotFoundError`，图纸没有任何合法方式表达"先装好路径"。二选一：补 `env(K=V)` 谓词，或提供 `bin/codist` 启动器。
- [ ] **空段轮转语义**：rev4 图纸定义为幂等空操作（退出 0、不产生新段），PRD 应当认领这条，否则下一张图会重新猜。
- [ ] **校验器缺两条码**：`intent=red` 时 `expect_exit` 不得为 0（这轮三路评审里四处独立发现同一类错误，全被 46 码放过）；以及 `expected[].kind=machine` 的 run 必须指向会断言内容的测试，而不是只比退出码。

## 越界判定的口径缺口（rev5 之后）

- [ ] **import 行迁移算不算越界**：`ledger.py` 拆成 core/store/cli 之后，`prd.py`、`drawing.py`、`milestones.py` 与 4 个测试文件必须改 import 行，但这些文件不在图里的模块表里。按"changed 减 declared"的口径会被判成未声明改动。需要一条规则：纯 import 行迁移属于被改模块的重命名，不计入新增能力，或者让模块表支持 `import_only` 声明。

## 6 项的处置状态（PRD rev2 之后）

- [x] **历史读取面**：REQ-47 / AC-63（唯一读取面，按 seq 升序、段边界不可见、只读不校验）
- [x] **system.recovered 发起者**：REQ-48 / AC-64（归 validator，幂等键 `(type, last_hash)`，worker 写入被拒）
- [x] **部署方式**：REQ-49 / AC-65（`pip install -e .` + `package_installed(<name>)` 谓词，不搞启动器）
- [x] **空段轮转**：REQ-50 / AC-66（幂等空操作）
- [x] **校验器两条码**：`E_RED_EXPECT_ZERO` / `E_RED_NO_EXPECT` 已实现，码表 46 → 48
- [x] **import 行迁移**：REQ-51 / AC-67（`declarations.import_only`，越界判定算已声明）
- [ ] **`import_only` 的判定器**：REQ-51 在 DRW-0001 rev12 从 T01 摘成独立任务 T05（`src/codist/scope_drift.py`、EP-05、W-11），T01 只留 `declarations.import_only` 清单；T05 等 T01 收口后开工
- [x] **DRW-0001 重钉 PRD**：rev12 钉 rev5（`656547e8…`）；REQ-47/48/50/51 都在图上
- [ ] **AC-68 / AC-69 只能证明退出 0**：`prd check` 的 17 条 `E_AC_UNREACHABLE` 是"需求先于实现"的合法状态，`--strict` 会把它们全算成失败。要真正闭合需要 `prd check --fail-on E_REQ_REF_UNKNOWN` 这类按码收紧的开关；现在缺的不是实现，是口径

## M2 补做（2026-11-03）

- [x] **REQ-62 / REQ-69 的严判层**：`codist/drawing@3` + `drawing_selfproof.py`，12 组夹具与两条 AC 的真收据；记录见 `dispatch/M2/fix-round-2026-11-03.md`。
- [x] **REQ-58 / REQ-59 的生产接线**：入口调用链属主判定（`E_ENTRY_CROSS_AUTHORITY`）接进 `@3` 图校验；`host_selfcheck` 成为 `doctor` 的第 5 项摘要，跳过带原因；凭据对齐 `set/unset/shape` 三态。
- [x] **M1 收口可复跑**：`unittest discover` 用 600 秒套件超时，`closure check --milestone M1` exit 0 / gaps 0；连跑两次 `evidence_digest` 同为 `21fd3af1…`（`content_digest` 本就保留有效数字，不用于历史比对），运行约 258 秒。历史 seq 75 摘要（`ea5c7ec5…`）未改写，记为漂移。第 5 轮 R3 复跑（R1 新增测试后）：exit 0 / gaps 0 / self_skipped 0，`evidence_digest` 变为 `c3126a3b…`、`content_digest=918fd81f…`、`event_digest_matches=false`；seq 75 历史值仍不改写。
- [ ] **旧图的整仓 `discover` 证据**：DRW-0001/0002 的 9 个步骤仍跑整仓套件，随测试增长会继续变慢；新图把证据写成目标测试模块，不再用 `discover`。
- [x] **claims 回填并启用**：`anchor_claims` 认 `##`–`####`、空小节合成标题条款；`reqdiscuss/codist/claims.json` **1129** 条从 `coverage.json` 回填（原记 1107 条是旧数），`claims check` / `sources check --prd` 均 0。**2026-11-04 复核：1129 条；条款级细判仍未做，见 §5-1。**
- [ ] **claims 的条款级细判**：本轮按节判定回填（每条绑摘要），没有对节内每条重新做语义判断；`claims.json` 约 222 KB，后续按需细化。
- [x] **DRW-0005 的认领与步骤不一致**：rev3 已注册（`drawing.validated` seq 112，`operator.override` seq 111，`drawing_hash=df168b59…`），T02/T03/T04 认领的 AC 与 steps 实际命令已对齐。**注册后 codex round5d 抓到 P1**：EP-05 的 `invoke` 与 DRW-0002 已登记入口相同，只是把 `created_by` 记成 T03，仍是既有入口换属主；且它实际跑 `prd_checks.check_consistency`，不是 REQ-62 的交付物追溯。**rev4 已处置**：删除 EP-05；REQ-62 的交付物与 AC-81 移到 T02，入口面接 EP-04 → `drawing_selfproof#check_deliverable_trace`；记录见 `reviews/DRW-0005.rev4.md`。
- [x] **`test_artifact_closure` 是假收据**：已改成真断言（2026-11-03 第 5 轮 R1）。`src/codist/drawing_artifact.py` 实现 REQ-71 的 L1.5：显式 `produces/consumes` + 入口 / authority 隐式生产者 + 步骤派生消费者，六个判定码；01/03 夹具用全阶段 CLI 精确断言。口径见 `docs/M2-EXECUTABILITY-DESIGN.md` §3.8。
- [ ] **L1.5 的四条欠账**（同 §3.8.5）：① 隐式 `module` 生产者的 ref 是模块 id（`模块id#符号` 左半），与 `-m codist.xxx` 的命令模块名不做 path_prefix 映射，派生消费常匹配不到；② 同一产物多个显式生产者只要求“有一个在闭包 / 有一个更早 step”，不判重复生产歧义；③ `W_ORDER_DECLARED_ONLY` 只覆盖声明了 `produces/consumes` 的任务，存量任务仍靠 `depends_on` 自证；④ 删除 `produces` 声明会让派生消费静默（01 的删除变体可过），本层只判“已声明产物”，不臆造外部/应产边界；回归用例已锁该边界，下一张 `@3` 图或 REQ-71 后续评估是否要求每个被步骤消费的测试/模块都有本图生产者声明。
- [x] **`@3` 图的真实注册对象**：DRW-0005 rev3（seq 112）是第一张真实注册的 `@3` 图；rev4（seq 114，`drawing_hash=682704d1…`）是注册后按 codex P1 修出的第二版，`drawing check --stage full --require-checks` 0 findings。记录见 `reviews/DRW-0005.rev3.md`、`reviews/DRW-0005.rev4.md`。
- [x] **DRW-0005 rev3 注册后 codex P1（EP-05）**：rev4 已删除 EP-05（`codist.prd check` 是 DRW-0002 EP-08 / DRW-0004 EP-02 的既有入口，本图不再登记）；REQ-62 的交付物追溯改由 T02 的 `drawing_selfproof.check_deliverable_trace` 承载，`REQ-62`/`AC-81` 与步骤 C-03 一起移到 T02，入口面由 W-05（EP-04 → `drawing_selfproof#check_deliverable_trace`）承载；`prd_checks.py` 退为 T03 的 infrastructure 交付物。授权：`operator@2026-11-03T16:37+08:00:authorize-DRW-0005-rev4`。
- [x] **`drawing_selfproof.py` 的交付物归属**：rev4 由 T02 D-03 认领（`req_refs=["REQ-62","REQ-69"]`），并补 `architecture.modules.drawing_selfproof` 与 W-05 接线。
- [x] **DRW-0005 rev3 的 W-04/05/06 负例质量**：rev4 换成三份合法参数夹具（`tests/fixtures/wiring/{relation-defect,trace-defect,cross-authority}.md`），分别只触发 `E_MODULE_UNREACHABLE` / `E_AC_NOT_EXECUTED` / `E_ENTRY_CROSS_AUTHORITY`，exit 2；断开对应检查器后同一命令 exit 0（收据见 `reviews/DRW-0005.rev4.md` §2.3）。
- [x] **DRW-0002 handover 的 `capability_ref` 语义错**：**已解（第 10 轮 rev22）**——`DRW-0002` rev22 按 operator B-1① 把 `scope` 里的 REQ-73 与 `T11.traces` 的 REQ-73/AC-92 移出（职责落 `DRW-0004` rev3），同时把 `prd_checks` 的 `capability_ref` 从 `#REQ-62` 改成 `#REQ-70`；rev24 仍保持 `#REQ-70`（机器块实读，2026-11-04 复核）。第 8 轮 rev22 被 `E_TRACE_OUT_OF_SCOPE` 拒的旧记录保留在 `dispatch/M2/round-2026-11-04a-blocked.md` B-2，作为历史。
- [x] **codex round6 复审（P1 + P2）**：round6 已执行（`codist-review-evidence/round6-codex.md`）：P1 = EP-04 的 `created_by` 声称本图创建 DRW-0002 已登记的 `codist.drawing` CLI；P2 = `docs/HANDOFF_TWO_MACHINES.md` 仍写 rev3/112/rev4 待授权、三条新欠账未同步。P1 由 DRW-0005 rev5 的 `@4` 引用形式关闭（`drawing.validated` seq 116）；P2 由第 7 轮 R3 同步本文件、设计 §8、评审 §5、HANDOFF §1。round7/7b/7c 复审无未处置 P1（`reviews/DRW-0005.rev5.md` §6/§7）。
- [x] **`codist/drawing@3` 缺“引用既有入口”的表示法**：已由 `codist/drawing@4` 落地——入口 `ref{drawing_id, revision, entrypoint}` + `resolution_by`（本图解析归属）；9 条 `E_ENTRY_REF_*` 码进 8.16 闭集；`@1–@3` 只读兼容、出现 `ref` 按 `E_FIELD_UNKNOWN` 拒；首次注册必须 `@4`。真实收据：DRW-0005 rev5（seq 115/116，`drawing_hash=d05a0f83…`）、`tests/test_entrypoint_reference.py` 42 条、`tests/fixtures/references/` 6 份真 CLI 夹具。
- [ ] **引用链的 cap 与失败方向**：`load_referenced_drawings` 最多加载 32 个 view、引用链最多 16 跳；超限时分别按 `E_ENTRY_REF_UNKNOWN_*` / `E_ENTRY_REF_CYCLE` 拒（只失败、不放行，不新增码）。当前没有真实链式引用图；首次出现链式引用时需要评估 cap 是否够用。owner：supervisor；到期：下一张使用链式引用的 `@4` 图注册前。
- [ ] **引用依赖边取“被引用图当前已注册 md 的 handover”**：不是钉住 revision 的产物；被引用图升版后旧引用仍能用已登记产物校验，但依赖边语义来自最新已注册 md。若某图会改写 handover 语义，升版时要重跑引用方的校验。owner：supervisor；到期：下一个引用既有入口的图注册前。

## M2 彻底收口（第 8 轮，2026-11-03/04）

- [x] **`discover` 的证据口径**：整仓 `unittest discover` 覆盖它 `-s/-t/-p` 范围内能发现的用例。判据：目标恰好一个、不带会改变收集范围的选项；步骤只许 `-s/-t/-p`；`-s/-t` 必须是真实且互相包含的目录；来源文件由读取层按**导入边界**解出（包优先、非包目录不可穿、`..`/盘符拒绝），中间目录必须都是包；`-f/--failfast` 不算噪声（会截断执行）；`-t` 必须是仓库根、目标必须是纯点号模块、整条链不得出现 `load_tests`、大小写按真实目录项判。解不出来一律不认（路径目标/类方法目标/包目标等保守误拒见 DRAWING-CODES §8.16）。判据写进 `docs/DRAWING-CODES.md` §8.16，`tests/test_deliverable_trace.py::DiscoverCoverageTest` 25 条锁住（含 codex round8/8b/8c/8d/8e 的复现与保守护栏）。
- [x] **`codist.drawing audit`（只读体检单）**：`{python} -m codist.drawing audit <id|path> [--json]` 按 `codist/drawing@4` 跑语义检查（版本门贯穿结构、声明闭集、任务合同、语义层），输出 `{drawing,revision,schema,as_if_schema,path,findings[]}`；不注册、不写盘、只排除注册态检查，缺检查器直接报错。`docs/DRAWING-CODES.md` §8.17，`tests/test_drawing_audit.py` 18 条（含只读前后字节哈希对比与逐类对照）。
- [x] **DRW-0009 rev2 / DRW-0004 rev3 升 `@4` 并注册**：seq 117/118（`48680a97…`）、seq 119/120（`975adec8…`）；audit 4 → 0、22 → 0。评审记录 `reviews/DRW-0009.rev2.md`、`reviews/DRW-0004.rev3.md`。
- [x] **`E_ENTRY_CROSS_AUTHORITY` 只能表达双属主**：`DRW-0007/0008/0010` 的入口忠实串起 5 / 4 / 2 个外部属主的模块，没有不缩声明的合规路；`DRW-0003` 有一条**改图语义的 `ref` 路**（4 类符号由 DRW-0002 的 `codist.drawing check` / `codist.prd_revision scan` 行使，EP-01 只留 T02+T05、EP-02 只留 T02+T01；代价是把跨属主边改成引用入口）。待定 A（只做 0003）/ B（扩契约，见下一条）/ C（认账留 `@2`）。owner：operator；到期：M2 收口/8b 开工前。详见 `dispatch/M2/round-2026-11-04a-blocked.md` B-1。**已解（第 9 轮，PRD rev17 + `codist/drawing@5`）**：`resolution_by` 成为有序多跳数组，`DRW-0007/0008/0010` 已按链上首次触达顺序声明并按受控方式注册；`DRW-0003` 在 rev14 用同一形式（不再走 ref 路）。
- [x] **M2 重收口（第 2 条 `milestone.closed`）**：本轮**没做**——4 张图还在 `@2`，此时收口会把“未彻底”冻结成既成事实，还要再要 override。seq 108 存的是 `568d71b3…`，第 8 轮开工时重跑 `be1a5022…`、两张图注册后重跑 `5f629e7a…`（每注册一张图都会改摘要）；`event_digest_matches` 仍为 `false`。owner：supervisor；到期：B-1/B-2 决定之后、`audit` 对 M2 七张图全 0 时。**已完成（第 10 轮）**：7 张 M2 图 audit 全 0，`closure confirm --milestone M2` 追加 `milestone.closed` seq 134（`20bd7597…`），`closure check` 的 `event_digest_matches=true`、`gaps=[]`；旧 seq 108 原样保留为历史。
- [ ] **REQ-74 的三条实现缺口**（DRW-0004 T05 收据 §4，codex round8 P1 牵出）：① `drawing_closed` 没有把“之后发生过 `drawing.reopened`”算进冻结判定，重开后仍被判冻结（“重新取得写权”不成立）；② 没有检查器判“重开后任务只能是 repair/fix-only、已受理 traces 与断言不可改”；③ “重开的图不能把已交出去的模块抢回来”没有专门断言。owner：DRW-0004 下一次升版（T02/T03）；到期：M3 开工前（原写“M2 收口复核前”，第 12 轮 M2 已彻底收口，如实记为顺延）。
- [x] **`E_ENTRY_CROSS_AUTHORITY` 的双属主上限（B-1 的另一面）**：`entry_authority.check` 只允许 `created_by` + 一个字符串 `resolution_by`；若将来要扩成数组，codex round8 判定那是**放宽 REQ-58/AC-74 的属主数量上限**，需要需求授权与契约版本化（不能在本轮“不动 PRD”的边界内做），且必须改 `entry_authority`/`check_selfproof` 的消费者、按**整条可达链**核属主（`_resolution_issue` 现在只看入口直接边，直接复用会把中间属主判成“凑数”）。owner：operator；到期：M2/8b 决定时。**已解（第 9 轮）**：operator 选 A，PRD rev17 新增 REQ-90/AC-109，`@5` 用有序数组逐跳核属主（不是按集合放行）；`@1–@4` 只读兼容。
- [ ] **`--help` 不是接线执行证据**（codex round8 P2-4，存量）：`DRW-0004` 的 EP-01 走查步骤是 `{python} -m codist.drawing --help`，实测退出 0 但不会进 check/close/reopen 的业务路径，W-02～W-04 的“被走到”因此只是弱证据。owner：DRW-0004 下一次升版；到期：M3 开工前（原写“M2 收口复核前”，同上顺延）。

## M2 收口收尾与第 9/10 轮遗留（2026-11-04）

- [x] **`E_STEP_CMD_UNRESOLVED` 的“已声明模块”解析缺陷**：`_module_names` 只把目录前缀翻成点号模块名，单文件前缀会拼成 `codist.plan.py`，于是“已声明模块 path_prefix 下的模块”的命令永远解析不到（与 §8.16 口径不符）。已按“剥 `src` + 剥 `.py` + 点号拼接”修正，`tests/test_drawing_selfproof.py::ModuleResolutionTest` 锁住文件/目录前缀都解析、未声明模块仍拒；文档 §8.16 补口径。owner：supervisor；已关闭。
- [x] **codex round9 的三条 P1**（`dispatch/M2/round-2026-11-04c-report.md` §5）：① `discover` 的 `-s/-t/-p` 缺值不再按默认范围认覆盖；② 可信引用 view 携带原图 `schema` 与声明序 `wiring`，`@5` 引用链最终入口整链复核接通真实加载路径（缺信息不猜）；③ `@5` 引用形式自己的 `resolution_by` 按声明序判。修复提交 `649d4e5`，复核见 `round9b-codex.md`。
- [x] **`milestone.closed` 重收口语义**：同证据幂等；证据变了追加一条新事件，`check` 取**最新**一条判 `event_digest_matches`，旧事件保留为历史。`tests/test_milestone_close.py` 与 `tests/test_closure_idempotent.py` 同步。owner：supervisor；已关闭。
- [x] **round9b/10 的两条工具 P1**：① 负数取值（`--durations -1`）不再被当缺值，`_covers` 对缺值签名直接拒绝；② `@5` 引用的最终入口契约版本不可证时 fail-closed（`E_ENTRY_REF_RESOLUTION`），`@4` 与 audit 旧口径不变（`34936b6`）。
- [x] **codex round10 P1-1：无 wiring 入口重复声明既有 CLI 的 `created_by`**：`DRW-0002` EP-09/10/11、`DRW-0003` EP-03 与 `DRW-0001` rev25 EP-04/EP-02 同签名，却把 `created_by` 记成本图任务。**第 11 轮已关 3 条**（EP-09/EP-10 → `ref{DRW-0001,25,EP-04}`，EP-03 → `ref{DRW-0001,25,EP-02}`，各写 `ref.reason`；新码 `E_ENTRY_RELABELED` 进 8.16 闭集，`DRW-0002`/`DRW-0003` 的 audit 各 1 → 0）；**第 12 轮关掉最后 1 条：`DRW-0002` EP-11（`codist.milestones check`）**——operator 2026-11-04T20:35 选 A 后，`DRW-0004` rev4 补 `EP-05 = {python} -m codist.milestones check`（`created_by:"T04"`、`milestones` 现属主、无 wiring，override 139 / validated 140），`DRW-0002` rev24 把 EP-11 改成 `ref{DRW-0004,4,EP-05}` + `ref.reason`（override 141 / validated 142）；`audit` 实测 rev23 **1 → 0**（新码在 `DRW-0004` rev4 注册后立刻抓到），AC-30/AC-62 的 `verify.cmd`、`T05/C-08`、`T10/C-19` 与最终 `invoke` 逐字相同（`_covers` 未放宽），`milestones check` 只读（账本 142 → 142）。四条 P1-1 全关，codex round12 复核无 P0/P1。owner：supervisor；已关闭。
- [x] **`check_registration` 在“候选稿未注册”时误判重复**：**已解（A5）**——`ownership.check_registration` 把 `registered=ownership.registered_ids(root)` 传给 `handover_map`；承接图已登记但工作树是未注册草稿时 handover 仍生效，不再误报 `E_OWNER_DUPLICATE`。回归测试在 `tests/test_ownership.py`。
- [x] **ARCH-0001 的机器块只覆盖 rev2 的 42 模块**：**已解（A4）**——`ARCH-0001` 升 rev3（`codist/arch@2`，钉 PRD rev17，**67 个现状模块 + 5 个 M3 计划模块**，13 组件/6 层，15 条现状断言/32 个 file+line 证据），`arch.registered` seq **152**（`arch_hash=42e3bd4f…`）；`arch check` exit 0。仍开：`arch check` 未接线 drivers/layers/ADR/棘轮（G-2，A5 之后评估）；`arch_register` 无内容快照（G-1）。
- [ ] **DRW-0002 T11 的 `declarations.created[0].reason` 仍写“REQ-73 的收据”**：rev22 把 T11 的 traces 改成 REQ-61/AC-78，但这条历史说明文字保留（`declarations` 语义未改）。owner：DRW-0002 下一次 revision；到期：下一次碰 T11 时。
- [x] **M1 的 `event_digest_matches` 在 DRW-0002 rev22 后仍是 `false`**：**已解（第 13 轮）**——M1 重收口为 `milestone.closed` seq **148**（`c0b1c0c4…`），`closure check --milestone M1` 复跑 `event_digest_matches:true`、`gaps:[]`；旧 seq 75（`ea5c7ec5…`）保留为历史。
- [ ] **设计 §9.3 的错误码映射与实现对齐**（codex round9 P2）：漏跳实际返回 `E_ENTRY_CROSS_AUTHORITY`、重复/自跳/超限/成环返回 `E_RESOLUTION_CHAIN`、引用目标问题包装为 `E_ENTRY_REF_RESOLUTION`；文档已在第 10 轮按实现改写（§9.3 表），此处留痕。

## 第 11 轮（2026-11-04，关 codex round10 P1-1）

- [x] **`@5` 的引用允许更早/同里程碑入口（`ref.reason`）**：`ref` 可以指向更早或同里程碑的已注册入口，**不要求** handover 边，条件是把理由写进非空 `ref.reason`，且能证明被引用入口（直接目标 + 引用链最终入口）的里程碑不晚于本图；顺序取自 `docs/plan.milestones.json` 的 `after` 闭包（序号 = 祖先个数），划分必须是**全序**，读不到/非法/并列一律“不可证就拒”。有 wiring 的引用仍按老口径判 `resolution_by`，纯消费（无 wiring）可**省略** `resolution_by`，但填了仍按原口径判（填了不免检）。`@4` 出现 `reason` 仍按未定义字段拒。判据写进 `docs/DRAWING-CODES.md` §8.16；`tests/test_entry_relabel.py::RefReasonTest` / `MilestoneRankTest` 锁住正/反例（含 codex round11 的“更晚里程碑”与 round11b 的“重复 id / 并列”）。owner：supervisor；已关闭。
- [x] **`E_ENTRY_RELABELED` 进 8.16 闭集**：入口 `invoke` 与另一张**已注册图**里的入口逐字同签名、本图既没声明/接收该 CLI 模块、这条入口也没有本图 wiring 时，必须写成 `ref`；写成 `created_by` 就报错。`run_checks` 与 `codist.drawing audit` 都跑（对照表由 `drawing.load_registered_entrypoints` 提供：只收“已注册且可信”的图，读不到/核不过的不进表）。真实收据：`DRW-0002` rev22、`DRW-0003` rev14 在 audit 下各报 1 条，rev23/rev15 修完后各 0；`DRW-0001` 的 101 条一字未变。owner：supervisor；已关闭。
- [x] **`DRW-0002` rev23 / `DRW-0003` rev15**：EP-09/EP-10 → `ref{DRW-0001,25,EP-04}`、EP-03 → `ref{DRW-0001,25,EP-02}`，各写 `ref.reason`；`plan --write` 的两条步骤改 `unittest tests.test_plan`。`operator.override` 135/136、`drawing.validated` 137/138；记录见 `reviews/DRW-0002.rev23.md`、`reviews/DRW-0003.rev15.md`。owner：supervisor；已关闭。
- [x] **M2 第 2 次重收口复跑**：`closure check --milestone M2` → `ok:true`、`gaps:[]`、`event_digest_matches:true`（24 REQ / 24 AC / 77 任务证据）；`confirm` 返回 `appended:false`、`idempotent:true` —— `DRW-0003` rev15 只改入口形式、一条 step 命令都没改，M2 的证据摘要与 seq 134 **逐字相同**，append-only 语义不追加重复事件。旧 seq 108（`568d71b3…`）与 seq 134（`20bd7597…`）都保留为历史。owner：supervisor；已关闭。
- [ ] **`E_ENTRY_RELABELED` 只覆盖“逐字同签名”，不覆盖“同 CLI 不同子命令”**：`milestones check` 与 `milestones confirm docs/MILESTONES.draft.md` 同属一个 CLI 家族但签名不同，本码不报；这是为了不把“同一 CLI 的不同调用形态”一刀切成违规（那会让 `DRW-0004` 的 `--help`/`--stdout` 之类也变成需要引用的入口）。**`EP-11` 那条“必须先有引用目标”的前置条件已经解掉**（`DRW-0004` rev4 的 EP-05 就是逐字同签名的创建者），所以剩下的只是**契约范围问题**：要不要把判据从“逐字签名”扩到“同 CLI 家族”。owner：operator；到期：下一张要登记「同 CLI 不同子命令」入口的 `@5` 图注册前（不晚于 M2 之后第一个维护轮）。

## 第 12 轮（2026-11-04，彻底收口 M2：关 EP-11）

- [x] **`DRW-0004` rev4：补 `EP-05 = {python} -m codist.milestones check`**（operator 2026-11-04T20:35 选 A 的第 1 条）：`created_by:"T04"`（`milestones` 现属主）、`kind:"cli"`、`e2e` 同串、**不新增 wiring**。注册门禁同时逼出两件机械改动：首次注册必须 `@5`（rev3 是 `@4`，升 `codist/drawing@5`），新 revision 必须钉最新 PRD（rev16 → rev17，4 条 `traces.prd` + 4 条 `prerequisite` 重钉）。`E_INTEGRATION_NOT_LAST` 要求集成任务覆盖每条入口的 e2e，T05 追加只读步骤 C-11 并进 `done_when.evidence` / `expected`（X-06）。override 139 / validated 140；`drawing_hash=3c63285b…`；audit 0、`--stage full --require-checks` `[]` 且幂等。记录：`reviews/DRW-0004.rev4.md`、`dispatch/DRW-0004/dry-run.md` rev4 段、`dispatch/DRW-0004/T05/receipt.md` §6。owner：supervisor；已关闭。
- [x] **`DRW-0002` rev24：EP-11 改成 `ref{DRW-0004,4,EP-05}` + `ref.reason`**（A 的第 2 条）：删 `created_by`/`invoke`，创建者从原图读（T04）；`e2e`、`T05/C-08`、`T10/C-19`、`AC-30`/`AC-62` 的 `verify.cmd` 全部与引用链最终 `invoke` 逐字相同，`_covers` 一条没放宽；`milestones check` 只读（账本 142 → 142，无副作用）。override 141 / validated 142；`drawing_hash=641481f1…`；`audit` rev23 **1 → 0**（新码在 `DRW-0004` rev4 注册后立刻抓到 EP-11），`--stage full --require-checks` `[]` 且幂等。记录：`reviews/DRW-0002.rev24.md`、`dispatch/DRW-0002/dry-run.md` rev24 段。owner：supervisor；已关闭。
- [x] **M2 第 3 次收口（`milestone.closed` seq 143）**：`DRW-0004` T05 新增 C-11 使任务证据 77 → 78，`evidence_digest` 由 `20bd7597…` 变成 `26f17654…`；`closure check` 首次返回 `event_digest_matches:false`，`confirm` 追加 seq **143**，复跑 `ok:true`、`gaps:[]`、`event_digest_matches:true`。旧 seq 108（`568d71b3…`）与 seq 134（`20bd7597…`）保留为历史，未删未改。账本 138 → **143**（2 override + 2 validated + 1 `milestone.closed`）。owner：supervisor；已关闭。
- [ ] **`E_ENTRY_RELABELED` 的判据边界（逐字签名 vs 同 CLI 家族）**：见上一条同名条目——`EP-11` 的引用目标已解，剩下的只是要不要扩到 CLI 家族级。owner：operator；到期：下一张要登记「同 CLI 不同子命令」入口的 `@5` 图注册前。
- [ ] **`DRW-0004` 的 `--help` 弱证据与 REQ-74 三条实现缺口**：到期日原写“M2 收口复核前”，本轮 M2 已彻底收口，如实顺延到 M3 开工前（owner 仍是 `DRW-0004` 下一次升版）。这不是本轮引入的缺口，只是把过期日写准。

## A4 复核发现（2026-11-05）

- [x] **单图 `drawing check` 会重写全局 `OWNERS.json`**：**已解（A5）**——`ownership.write_owners` 恒为“读现有全局表 → 按 path 用本图条目覆盖 → 只增不减”，删除单块重建的 `merge=False` 路径；`tests/test_check_registry.py` 锁住“单图 check 前后 OWNERS 条目数不减少”。
- [ ] **`arch_register` 无内容快照/索引（A4 G-1）**：事件只有 `arch_hash`，ARCH 内容只能从 git 正文取；A5 的 pin 门要按“读当前 ARCH 正文 + 对事件 hash”实现，不能从事件直接重建。
- [ ] **`arch check` 未接线 drivers/layers/ADR/棘轮（A4 G-2）**：`arch check` 目前只做 schema/映射/证据；这些数据人工可复核，不是机器门。到期=下一张引用 ARCH 的图注册前评估。
