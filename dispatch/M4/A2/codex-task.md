# codex 评审任务（M4.2：设计链架构门）—— 收口轮（复评第 2 轮的 6 条 + 全量对抗）

> **只读**：不得改文件、不得写账本、不得提交。仓库根 `F:\codist`，HEAD `eafb6cf`，全部未提交 WIP。
> 严重度：`P0` = 门不成立/会误放行；`P1` = 违反 REQ/AC 或产生错误状态；`P2` = 可维护性/口径/文档。
> **判据：P0=0 且 P1=0。** 如果本环境跑不了 `py -3`，以静态代码 + `dispatch/M4/A2/logs/` 收据为准，
> 但请明确写"未验证"，不要因为"没跑"判缺陷。

## 1. 上一轮（第 2 轮）6 条的处置与落点

**P0-1 派工没把目标图的模块集合传给 `check_hold`**
→ `dispatch._drawing_modules(root, drawing_id)` 读 `drawings/<id>.md` 的 `architecture.modules`，
`impact_gate` 把它传给 `check_hold(modules=…)`。无法确认（文件/机器块读不到、`architecture` 不是对象、
`modules` 不是数组、条目缺 `id`）返回 `None`；`check_hold` 在 `minor` 且受影响集合非空、而 `modules is None`
时**挡住**（"无法证明它不受影响"）。只有明确声明空数组才算"这张图没有模块"。
测试：`tests/test_impact_matrix.py::WiringTest::test_dispatch_minor_blocks_on_the_drawing_modules`、
`::test_dispatch_refuses_a_malformed_module_declaration`（四个畸形声明，全部走真实 `dispatch.once`）。

**P0-2 账本读失败在派工/收口 fail-open**
→ `dispatch.impact_gate` 改成 `DispatchError("io", "<CODE>: 账本不可读…拒绝派工")`；
`closure._impact_hold_findings` 把 `LedgerError` 转成带码 findings，`closure.confirm` 退 2 且不写产物。
读取面本身也换成 `Ledger.verified_events()`（验链 + payload），篡改 payload 不再能抹掉生效点。
测试：`test_impact_matrix.py::WiringTest::test_broken_ledger_refuses_dispatch`、
`::test_broken_ledger_refuses_milestone_close_entry`、
`::test_tampered_ledger_cannot_erase_the_adoption_point`。

**P0-3 `_previous_revision` 只看文件不看注册历史**
→ 新增 `_previous_registered(events, arch_id, rev)`；`verify_content(root, record, events)` 用**账本注册历史**
取前版 revision。正文/快照缺失，或正文 `content_digest` 与事件 `arch_hash` 不符 → `E_IMPACT_EVIDENCE`（按不合规）。
测试：`test_arch_impact_diff.py::ContentRecheckTest::test_registered_history_without_body_is_refused`。

**P0-4 同一 `(arch_id, revision)` 改内容后可再注册并覆盖旧快照**
→ `arch_register.register_file` 先按 `(id, rev)` 查账本：同内容 → `already` 且**不写快照**；
不同内容 → `E_ARCH_REVISION_REWRITTEN`（新码，§8.19），不追加事件、不覆盖快照。
测试：`test_arch_register.py::RegisterTest::test_same_revision_with_a_different_hash_is_refused`、
`::test_reregister_does_not_rewrite_the_snapshot`。

**P0-5 rev3 物化快照没有事件引用/hash 绑定**
→ `compute_diff(..., events=…)` 对两侧正文都核 `content_digest == 该 revision 的 arch_hash`，不符即 `(None, False)`；
`arch_snapshot.registry_document` 对 legacy 事件也核同名物化正文（**空文件/不可解析**同样 `E_ARCH_SNAPSHOT_HASH`）。
测试：`test_arch_impact_diff.py::ContentRecheckTest::test_tampered_legacy_body_makes_the_diff_unverifiable`、
`test_arch_snapshot.py::SnapshotTest::test_tampered_legacy_body_is_refused`、`::test_empty_legacy_body_is_refused`。

**P1-6 PRD 回滚没核对 `revert_of` 的注册关系与记录的 `prd_rev`**
→ `verify_revert(root, record, events)` 六步：① `revert_of` 必须是已注册 PRD revision；
② 记录 `pair.prd_rev` 必须等于最新已注册 PRD revision；③ `prd/<id>.md` 的 revision == `pair.prd_rev`、
`prd/<id>.rev<revert_of>.json` 的 `machine.revision` == `revert_of`；④ 两侧 `prd_hash(正文)` == 账本 `prd_hash`；
⑤ 语义内容（去掉 revision/confirmation）相同；⑥ 核验通过却判 `major` → 记录不合规。
测试：`test_arch_unblock.py::ChannelTest::test_channel_two_prd_revert`、
`::test_channel_two_requires_the_same_content`、`::test_channel_two_rejects_a_fake_body`、
`::test_revert_of_an_unregistered_revision_is_refused`、
`::test_channel_two_requires_the_record_to_bind_the_latest_prd`；
夹具统一改为 `tests/design_chain_support.py::write_prd_history`（注册真 `prd_hash` 的版本序列）。

**P2（要求补的对抗，全部有专门用例）**：坏账本拒派工/拒收口；同 revision 不同 hash 拒；
已注册旧 revision 缺正文 → `E_IMPACT_EVIDENCE`；无事件引用的物化正文被篡改 → 拒；
回滚指向未注册 revision → 拒；真实派工 `minor + affected.modules` 不漏挡。测试名见上。

## 2. 我声称的证据

- `py -3 -m unittest discover -s tests -t .` → **Ran 2018 tests OK**（基线 1809）。
- 定向复核（上一轮 6 条）：`tests.test_impact_matrix tests.test_arch_impact_diff tests.test_arch_register tests.test_arch_snapshot tests.test_arch_unblock tests.test_dispatch_events` → **Ran 107 tests OK**。
- 副本演练：`dispatch/M4/A2/logs/*.txt`，19 组全 `[exit] 0`；副本 172 条、真实 170 条。
- 真实账本 170；受保护文件零 diff；`git status` 只有本轮文件 + 督导外来改动（§4）。

## 3. 这一轮请重点判

1. 上面 6 条是否**真闭**（逐条对代码，不要只看测试名）。
2. 生产代码里**是否还有**"只验 seq 的 `events()`"喂给影响面/注册判定？请 grep 全部调用点并分类。
3. 空账本（没有 `ledger/` 目录）仍是零事件（不能把"没有账本"当"账本损坏"）；有账本但坏链必须拒——
   两条都要成立，`milestones confirm` 的半账本用例仍应退 2。
4. `verify_revert` 六步有没有顺序漏洞（例如 ③ 通过但 ④ 被跳过、或 `events=None` 时退回弱判据）？
5. `_drawing_modules` 返回 `None` 的两个使用点（stale 的受影响集合、hold 的模块级）是否都正确？
   只读 `prd_revision scan` 在"图纸模块声明畸形"时会不会漏报——如果漏，是 P1 还是可记账的 P2？
6. 最后一遍总核对：四个阻塞点 / 四条通道 / 三档 / 已完工豁免 + 复验债务；`arch@3`（11 点、造买、签字、
   回滚、层声明、快照、同版本改写）；`plan-milestones@2`；`impact@1`；`placeholder@1`；
   旧版本与历史事件只读兼容（170 条真实事件 `ledger verify --full` 仍 0）。

## 4. 工作树里的外来改动（不是本轮）

`dispatch/M4/dispatch.md`（+11 行）、`dispatch/M4/ROADMAP.md`、`dispatch/M4/operator-auth.md`、
`dispatch/M4/A2/verify/rehearse.py`、`dispatch/M4/{A3,A4,A5}/` 由督导会话写入，不属于 A2。
本轮授权引用：`operator@2026-11-05T23:52+08:00:authorize-M4.2#arch-rev4`。

## 5. 输出格式

按严重度分组：`P0/P1/P2` + 一句话 + `文件:行` + 复现/理由；没把握写"未验证"。最后一行 `P0=<n> P1=<n> P2=<n>`。
