# M10 A3｜PRD rev51 注册回执

PRD rev51（seq 1304）→ ARCH rev52（seq 1306）→ plan rev35（seq 1307）已注册，八道门禁全为 0。四个旧验收用例无完整等价断言，未记作通过。**本回执不是独立评审或首图放行。**

## F1–F6 对照

| 项 | 落点与处置 |
| --- | --- |
| F1 | `reqdiscuss/codist/2026-11-29-m10-release.md:427`、`reqdiscuss/codist/2026-11-29-m10-release.md:432` 追加 2026-11-29 23:31 +08:00 操作员决定；旧讨论字节为新文件的完整前缀。`reqdiscuss/codist/coverage.json:1695` 新增 2 个 `prd` 锚点，`reqdiscuss/codist/claims.json:14045` 用 `document_claims` 新增 4 条严格绑定；既有判定不变。 |
| F2 | `prd/PRD-0001.md:2308`、`prd/PRD-0001.md:6406`：保留 #06、追加 #23；M10B 的 REQ-187 实现任务落地并注册后才切换一般注册门，之前仍按 REQ-100。无 `supersedes`；首图前仍须同版独立全量 `review@2`。 |
| F3 | `prd/PRD-0001.md:4947` 的 c11 认同派发上一轮、拒跨派发及跳轮；`prd/PRD-0001.md:1799` 同步以免需求正文仍暗示跨派发。c7–c10 无等价断言，保留旧判据和目标，见下。 |
| F4 | `prd/PRD-0001.md:5361` 三条验收命令指向实际断言，criterion 不变。 |
| F5 | `prd/PRD-0001.md:2474` / `prd/PRD-0001.md:6846` 回指 #24；3 例均指向待交付模块 `tests.test_m10_cross_dispatch`。`arch/ARCH-0001.md:3` 既有 review 组件与 M10 目标认领；`docs/MILESTONES.draft.md:155` 仅 M10B 分配。M10A/B/C = 10/5/6，A+C 仍为 16，三段共 21；15 个里程碑唯一覆盖 202 REQ，首图 scope 未改。 |
| F6 | `prd/PRD-0001.md:137`：事件发生时间在封套 `at`，`expires_at` 是授权到期事实、`confirmed_at` 是签名事实。`prd/PRD-0001.md:384`：`M<N>[A-Z]?`，计划 ID 未改。 |

与 rev50 注册快照对比，原 197 REQ、224 AC 条目不变；改 4 REQ、3 AC，新增 1 REQ、1 AC。r3 已关闭项未重开，原 53 条契约债基线条目不变。ARCH 无层、模块或依赖变更；棘轮父子快照逐字节相同。后续待办：AC-167/c7–c10 的完整离线证据由督导安排，里程碑未获另行授权，不擅自分配；跨派发和一般注册门实现归 M10B；独立全版评审与首图重钉、干跑仍归督导/图纸侧，本轮不做。

## Case 对照

本表七条旧命令均以 `{python} -m unittest tests.test_worker_contract.` 为前缀；新目标若列出，用同样前缀，期望退出 0。

| Case | 旧后缀 | 新后缀、等价性或缺口 |
| --- | --- | --- |
| AC-167/c7 | `Lifecycle.test_c7_history_pending_replay_vs_new_submit` | 原命令保留，未验收。`Receipt.test_c4` 只检查收据形状；未证明同一份历史 pending 无状态写入且作为新提交拒绝、不进 `completed`。 |
| AC-167/c8 | `Lifecycle.test_c8_argue_stops_self_review` | 原命令保留，未验收。既有 `argue_pending` 唤醒/裁决测试没有同时断言未达上限、停止调通道与材料封存。 |
| AC-167/c9 | `Lifecycle.test_c9_propose_stops_self_review` | 原命令保留，未验收。既有 `propose_pending` 唤醒/请求测试没有同时断言未达上限、停止调通道与材料封存。 |
| AC-167/c10 | `Lifecycle.test_c10_default_self_review_happy_path` | 原命令保留，未验收。`Lifecycle.test_c7` 另起正式评审，只走单轮；桥接测试的两轮 delta 子用例不同时证明首轮 P1、二轮清零、提交到受理及无第三次调用。 |
| AC-178/c1 | `Dispatch.test_c1` | `Events.test_real_once_writes_started_before_runner`：实际跑假 runner，核 requested/started/ended 顺序、固定事件时间与 90 秒差；请求到结束为 1590 秒，故断言锁定 started→ended。 |
| AC-178/c2 | `Dispatch.test_c2` | `Events.test_end_rejects_missing_start_at_dispatch_boundary`：已有同 dispatch 的 requested，但只有另一派发的 started；`dispatch.end` 拒绝且账本不变。 |
| AC-178/c3 | `Dispatch.test_c3` | `Budget.test_c5`：实际双事件历史夹具，`dispatch.once` 按 requested→ended 得 240 秒，无 runner、读钟或写账。完整断言在 `Budget`，未把 `Events` 中的近似用例当等价。 |

c11 另从 `tests.test_review_lenses.CrossDispatchPriorTest.test_prior_findings_requires_latest_task_round` 改到同类的 `test_r30_f03_prior_findings_requires_same_task_same_dispatch_and_adjacent_round`（`tests/test_review_lenses.py:668`）：同派发相邻轮保留未结 finding、排除已核销项；拒跨派发、跳轮、同轮与错任务/制品。实际运行本条与 AC-178 三条定向用例：**4 tests OK**。上述四个缺口的旧方法不存在；PRD checker 只查模块，不能以退出 0 代证。

## 门禁

最终门禁时间：2026-11-29T23:42:10.7859323+08:00。Windows `py` 无已注册解释器，改用同一已安装的 Python 3.12.9，统一 `-X utf8`。

| 命令（省略 Python 前缀） | Exit | 输出摘要 |
| --- | --- | --- |
| `-m codist prd check prd/PRD-0001.md` | 0 | 无阻断；109 条 `E_PRD_CONTRACT_DEBT`、90 条 `E_AC_UNREACHABLE`（既有 87 + AC-228 三条待交付）。 |
| `-m codist arch check --placeholder arch/ARCH-0001.md` | 0 | 仅既有 `W_ARCH_BUDGET_UNCALIBRATED`。 |
| `-m codist milestones check --now <墙钟>` | 0 | 无输出。 |
| `-m codist plan --check` | 0 | `docs/PROGRESS.md` 与派生结果一致。 |
| `-m codist ledger verify --full` | 0 | 无输出。 |
| `-m codist sources check` | 0 | codist：全部章节都有判定；另跑 `sources check --prd prd/PRD-0001.md` 同为 0。 |
| `-m codist claims check --strict` | 0 | 无输出。 |
| `-m codist.impact_cone check --pair PRD-0001.rev51__ARCH-0001.rev52` | 0 | `impact@2 校验通过`。 |

重签、两次注册、影响面落盘、里程碑确认（通道① / minor）及 `plan --write` 均为 0。三份新占位由 `make_placeholder` 生成，只供一般注册。impact@2 以 PRD rev50 / ARCH rev51 为基线，钉 seq 1306，`minor / complete`；既有合同直接命中 DRW-0001、DRW-0002、DRW-0021，保留其历史 pin；二阶 33 图、24 任务、56 模块合计 113 项逐条有据。

## 注册收据

| Seq | 事件 | 事件 hash |
| --- | --- | --- |
| 1303 | prd.resigned | `0844ee6cc04ca3d27f268dd83b932df0ab75ef0b63c02e037c5beffd7f6865d8` |
| 1304 | prd.registered rev51 | `4de734b799bdd5451031fb51854a1cc05e7c076d5128705e60f9659aca538e64` |
| 1305 | grant.recorded（ARCH rev52 棘轮） | `3273be756a04e6baf587177e0065d1c9e138536a66a5d35d94af1e43c1a868f9` |
| 1306 | arch.registered rev52 | `e98c9fb961070c557162cd10e1ae3ebfa5a7648234428a9020082b4d9c3575a6` |
| 1307 | milestones.confirmed rev35，HEAD | `3c594d3067680d93afa591b18a836158d8d98eb5f954c47c0a456782f288c133` |

- PRD 内容 hash：`7f839cd52383df2d494fbef45d2a08d3a981fe85ae3e88cd2d7dd4ae0d3feca7`；REQ/AC 确认摘要：`63bcf4d7025e1dbad00b1b6e6cf1a2b6e3ea3ac2bf95787ac53059853329cb54`；正文 SHA-256：`6e2d9efdfa42877b393458397632a75a9f28971336fca8bd15ebac758320b055`（354541 字节）。
- ARCH 内容 hash：`08e53c736a64e2bc2c7d95c54127baa935f25fee1637685045c06427c239d328`；注册快照 SHA-256：`3646a4ad18b8f571d5cf9a0a8247ad062a74f77efd44694da6faeedd16db0716`；棘轮父子 SHA-256：`36e62fb4c9e58d0535b761cd220ad2bf49371aae181499f45323308b562dc1d0`，`_changes=[]`，授权 reason 由 `arch_ratchet._reason` 生成。
- Plan 摘要：`e5ecddc564a715f1a4c779be27c1e7f56d3e873cff57506a1c59c1f3107927d8`；影响面文件 SHA-256：`7377b6a743c63279b00ce200997c60abbbfbbfd18ab72691a56fc1012e77738d`；影响锥摘要：`0a9acefee0cfb15e465e2bb7a8f12b99580bed5fd64616640d0fe2526141de5b`。

## 写集

`git status --porcelain` 只读核对：本轮新增变更只在讨论/覆盖/条款、PRD/ARCH 正文与注册产物、允许的四个计划及基线文件、三份评审占位、`run/m10/` 跟版产物、账本（含 HEAD）与本报告。全仓入场已有其他未提交状态与派工产物，未接管；`drawings/`、`src/`、`tests/` 状态为空。未暂存、提交、改索引、改图或发起自评审。
