# DONE — M4.2 设计链架构门（worker）

- **status: delivered && accepted**（督导已在 `9340847` 接受并注册；本文件此后只做对账）
- 日期：2026-11-06（+08:00）｜分支 `main`｜交付时 HEAD `eafb6cf`（我的改动由督导提交为 `9340847`）
- 全量测试：交付收据 `py -3 -m unittest discover -s tests -t .` → **2018 tests OK**（基线 1809，+209）；
  现在工作树里有 A4 的并发新增（`tests/test_artifact_review.py` 等），当前是 2031 OK —— **不是** A2 的数字
- blocked：**无**

## 账本：交付时 170，督导注册后 172（+2 不是我写的）

| seq | 事件 | 说明 |
|---|---|---|
| 171 | `arch.registered` ARCH-0001 rev4（`arch_hash=14a5004f…`） | 督导把我的候选提升为 `arch/ARCH-0001.md` 后注册（02:55），与我副本演练的 seq 完全一致 |
| 172 | `milestones.confirmed` rev10（payload 带 `arch` 与 `scale_hint`） | 同上，`plan-milestones@2` |

我在 A2 期间**没有**写过真实账本（交付时逐条核对 170）；这两条是督导复核后的注册动作。

## codex 收口（判据 `P0=0 / P1=0`）

第 2 次调用（返回 01:24）的 5 P0 / 1 P1 / 3 P2 **全部修完并补测试**（逐条证据见 §2），之后又跑了 4 次；
收口轮（第 6 次调用，2026-11-06T03:12）原文：

```
结论：按判据 **ACCEPT**。6 条修复均已闭合；唯一残留为只读扫描口径的 P2。
### P0
无。
### P1
无。
P0=0 P1=0 P2=1
```

唯一 P2（codex 明确"不构成放行缺陷"）：图纸 `architecture.modules` 声明畸形时，只读
`prd_revision scan` 可能漏报 `E_ARCH_STALE`。处置 **owner=supervisor / 到期=M5**：
注册与升版先过 `drawing_schema` 的结构门（`ARCH_REQUIRED` 含 `modules`），畸形块到不了影响面门；
派工侧已 fail-closed。要现在收：`_stale_applies` 里把"`modules is None` 且 `affected.modules` 非空"
判成 stale（1 行）。历史轮存档 `codex-round1.md` … `codex-round6.md`。

## 1. 数字

| 项 | 值 |
|---|---|
| 新增源码模块 | 5（`arch_snapshot` / `arch_impact` / `impact` / `review_placeholder` / `review_debt`，合计 ~1980 行） |
| 改动源码模块 | 15 |
| 新增测试模块 | 16（AC-110…125 的 verify 目标）+ 1 个夹具模块 |
| 新增码 | 40（`docs/DRAWING-CODES.md` §8.19，每个带 fix + 锁它的测试） |
| 能力基线 | 238 → 317（冻结摘要已更新） |
| 新契约版本 | 4（`arch@3` / `plan-milestones@2` / `impact@1` / `placeholder@1`） |
| 新事件类型 | 0（`EVENT_TYPES` 仍 36） |
| 交付记录 | 1 影响面记录（bootstrap minor）+ 1 复验债务表 + 3 占位 + 1 评审债务清单（14 条）+ 1 物化 rev3 快照 |
| 候选 | `ARCH-0001.rev4.md`（hash `14a5004f…`）、`MILESTONES.rev10.draft.md`（plan digest `83b622ab…`） |
| 演练日志 | 19 组，交付时全 `exit 0`（注册后不能再跑：副本里 rev4 已注册） |

## 2. 第 2 轮 6 条的闭合证据（代码位置 + 测试名）

| # | 问题 | 闭合方式 | 证据 |
|---|---|---|---|
| P0-1 | 派工没把目标图模块集合传给 `check_hold` | `dispatch._drawing_modules` 读 `drawings/<id>.md` 的 `architecture.modules` 传给 `check_hold(modules=…)`；无法确认 → `None`，minor 下按挡住 | `dispatch.py`；`test_impact_matrix.py::WiringTest::test_dispatch_minor_blocks_on_the_drawing_modules`、`::test_dispatch_refuses_a_malformed_module_declaration` |
| P0-2 | 账本读失败 fail-open（派工 / 收口） | 派工 `DispatchError("io", "…账本不可读…拒绝派工")`；收口转带码 findings → 退 2、不写产物；读取面换成 `verified_events()` | `dispatch.py` / `closure.py`；`::test_broken_ledger_refuses_dispatch`、`::test_broken_ledger_refuses_milestone_close_entry`、`::test_tampered_ledger_cannot_erase_the_adoption_point` |
| P0-3 | `_previous_revision` 只看文件 | `_previous_registered(events, …)`：前版按**账本注册历史**；缺正文/核不上 → `E_IMPACT_EVIDENCE` | `arch_impact.py`；`test_arch_impact_diff.py::ContentRecheckTest::test_registered_history_without_body_is_refused` |
| P0-4 | 同 `(arch_id, revision)` 改内容可再注册 | 先按 `(id, rev)` 查验证事件：同内容 `already` 且不写快照；异内容 `E_ARCH_REVISION_REWRITTEN`，不追加事件、不覆盖快照 | `arch_register.py`；`test_arch_register.py::RegisterTest::test_same_revision_with_a_different_hash_is_refused`、`::test_reregister_does_not_rewrite_the_snapshot` |
| P0-5 | rev3 物化快照没有 hash 绑定 | `compute_diff(events=…)` 核两侧 `content_digest == arch_hash`；`rebuild` 对 legacy 物化正文（含空文件）同样核 | `arch_impact.py` / `arch_snapshot.py`；`test_arch_impact_diff.py::ContentRecheckTest::test_tampered_legacy_body_makes_the_diff_unverifiable`、`test_arch_snapshot.py::SnapshotTest::test_tampered_legacy_body_is_refused`、`::test_empty_legacy_body_is_refused` |
| P1-6 | PRD 回滚没核 `revert_of` 注册关系 | `verify_revert` 六步：已注册 → 记录绑最新 PRD → 两侧 revision → 两侧注册 `prd_hash` → 语义内容 → `major` 矛盾 | `arch_impact.py`；`test_arch_unblock.py::ChannelTest::test_channel_two_prd_revert`、`::test_channel_two_requires_the_same_content`、`::test_channel_two_rejects_a_fake_body`、`::test_revert_of_an_unregistered_revision_is_refused`、`::test_channel_two_requires_the_record_to_bind_the_latest_prd` |

## 3. 注册后的对账（2026-11-06T03:2x，只读）

| 命令 | exit |
|---|---|
| `codist.arch check arch/ARCH-0001.md`（真实正文 = rev4） | 0 |
| `codist.milestones check` / `codist.plan --check` | 0 / 0 |
| `codist.prd_revision scan` | 0（`pass`） |
| `codist.claims check --strict` / `codist.sources check` / `--prd` | 0 / 0 / 0 |
| `codist.ledger verify --full`（172 条） | 0 |
| `codist.impact status` | 0（生效点 seq=171；`(19, rev4)` 判定 `minor`，自举不参与阻塞） |
| `codist.review_debt check` | 0（14 条，未清 14 条） |
| 12 张图 `codist.drawing check --stage list` | 12 × 0 |

## 4. 一句话

四个契约、四个阻塞点、四条解除通道、占位与历史债务按 PRD REQ-91…101 / AC-110…125 落地；
四个门统一读**验证过**的事件、缺任何判据 fail-closed；`(PRD rev19, ARCH rev4)` 记录先行不参与阻塞；
12 张存量图注册后仍全绿；真实账本的 +2 是督导复核后的注册，不是我写的。
