# DONE — M4.2 设计链架构门（worker）

- **status: in-progress**（codex 复评未收口：等下一轮返回 P0=0 / P1=0 的**实际输出行**后再改 delivered）
- 日期：2026-11-06（+08:00）｜分支 `main`｜HEAD `eafb6cf`（**未提交**）
- 真实账本：**170** 条（**未写**）｜副本演练：**172** 条（170 + `arch.registered` rev4 + `milestones.confirmed` rev10）
- 全量测试：`py -3 -m unittest discover -s tests -t .` → 最近一次 **2018 tests OK**（基线 1809）
- codex：已跑 5 轮；**第 2 轮（P0=5 / P1=1 / P2=3）的 6 条已全部修完并补测试**（见 §2），
  第 3–5 轮又各自发现并修掉 9 条；**收口轮（第 6 次调用）正在跑**，结果见 `codex.md`
- blocked：**无**（没有 `blocked.md`）

## 1. 数字（滚动）

| 项 | 值 |
|---|---|
| 新增源码模块 | 5（`arch_snapshot` / `arch_impact` / `impact` / `review_placeholder` / `review_debt`） |
| 改动源码模块 | 15 |
| 新增测试模块 | 16（AC-110…125 的 verify 目标）+ 1 个夹具模块 |
| 新增码 | 40（`docs/DRAWING-CODES.md` §8.19，每个带 fix + 锁它的测试） |
| 能力基线 | 238 → 317（冻结摘要已更新） |
| 新契约版本 | 4（`arch@3` / `plan-milestones@2` / `impact@1` / `placeholder@1`） |
| 新事件类型 | 0（`EVENT_TYPES` 仍 36） |
| 候选 | `ARCH-0001.rev4.md`（hash `14a5004f…`）、`MILESTONES.rev10.draft.md`（plan digest `83b622ab…`） |
| 演练日志 | 19 组，全 `exit 0` |

## 2. 第 2 轮 6 条的闭合证据（代码位置 + 测试名）

| # | 问题 | 闭合方式 | 证据 |
|---|---|---|---|
| P0-1 | 派工没把目标图模块集合传给 `check_hold` | `dispatch._drawing_modules` 读 `drawings/<id>.md` 的 `architecture.modules` 传给 `check_hold(modules=…)`；无法确认（缺失/非数组/条目缺 id）→ `None`，minor 下按挡住 | `dispatch.py` `_drawing_modules` / `impact_gate`；测试 `test_impact_matrix.py::WiringTest::test_dispatch_minor_blocks_on_the_drawing_modules`、`::test_dispatch_refuses_a_malformed_module_declaration` |
| P0-2 | 账本读失败 fail-open（派工 / 收口） | 派工 `DispatchError("io", "<CODE>: 账本不可读…拒绝派工")`；收口转带码 findings → `confirm` 退 2，且不写产物 | `dispatch.py` `impact_gate` / `closure.py` `_impact_hold_findings`；测试 `::test_broken_ledger_refuses_dispatch`、`::test_broken_ledger_refuses_milestone_close_entry` |
| P0-3 | `_previous_revision` 只看文件 | 新增 `_previous_registered(events, …)`，`verify_content(root, record, events)` 按**账本注册历史**取前版；正文缺失/与事件 hash 不符 → `E_IMPACT_EVIDENCE` | `arch_impact.py` `_previous_registered` / `verify_content`；测试 `test_arch_impact_diff.py::ContentRecheckTest::test_registered_history_without_body_is_refused` |
| P0-4 | 同 `(arch_id, revision)` 改内容可再注册 | `register_file` 先按 `(id, rev)` 查账本：同内容 → `already`（不写快照）；不同内容 → `E_ARCH_REVISION_REWRITTEN`，不追加事件、不覆盖快照 | `arch_register.py` `register_file`；测试 `test_arch_register.py::RegisterTest::test_same_revision_with_a_different_hash_is_refused`、`::test_reregister_does_not_rewrite_the_snapshot` |
| P0-5 | rev3 物化快照没有 hash 绑定 | `compute_diff(events=…)` 核两侧正文的 `content_digest` 等于该 revision 的 `arch_hash`；`rebuild` 对 legacy 物化正文（含空文件）同样核 | `arch_impact.py` `compute_diff` / `arch_snapshot.py` `registry_document`；测试 `test_arch_impact_diff.py::ContentRecheckTest::test_tampered_legacy_body_makes_the_diff_unverifiable`、`test_arch_snapshot.py::SnapshotTest::test_empty_legacy_body_is_refused`、`::test_tampered_legacy_body_is_refused` |
| P1-6 | PRD 回滚没核 `revert_of` 注册关系 | `verify_revert(root, record, events)` 六步：已注册 → 记录绑最新 PRD → 两侧 revision → 两侧注册 hash → 语义内容 → `major` 矛盾 | `arch_impact.py` `verify_revert`；测试 `test_arch_unblock.py::ChannelTest::test_channel_two_prd_revert`、`::test_channel_two_requires_the_same_content`、`::test_channel_two_rejects_a_fake_body`、`::test_revert_of_an_unregistered_revision_is_refused`、`::test_channel_two_requires_the_record_to_bind_the_latest_prd` |

P2 的 6 条对抗也各有专门用例：坏账本拒派工/拒收口、同 revision 不同 hash 拒、
已注册旧 revision 缺正文 → `E_IMPACT_EVIDENCE`、物化正文被篡改拒、回滚指向未注册 revision 拒、
真实派工 minor + `affected.modules` 不漏挡（见上表测试名，全部走真实入口 `dispatch.once` /
`run_checks` / `closure.confirm`）。

## 3. 一句话

四个契约、四个阻塞点、四条通道、占位与历史债务按 PRD REQ-91…101 / AC-110…125 落地；
四个门统一读验证过的事件、缺任何判据 fail-closed；真实账本一行未写，改动留在工作树等复核。
**delivered 要等收口轮给出 `P0=0 P1=0` 的实际输出行。**
