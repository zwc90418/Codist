# DRW-0023 rev4 / T05：propose(repair)

**待督导裁定：AC-190/c1 的“当前任务尝试轮次”和“上轮失败摘要”缺少可核验的派发修订身份。独立复审 r4 = fail，不写通过回执。**

- 对象与规则：`src/codist/dispatch.py:252` 的 `requested_payload` 将 `drawing_id/drawing_revision` 只写进 `fingerprint` 的输入；`command/classify` 也只参与哈希，输出事件和 `src/codist/ledger_shapes.py` 的派发形状没有可读修订。相同目标 `DRW-0001/T01` 可以是多个已激活修订中的任一个；`activation.require_active` 不禁止向旧修订派发。请求序号不是修订证据，不能从不完整的指纹输入重建身份。
- 复现：`revision-proof.out` 以真实 `requested_payload` 和临时账本记录 rev2 激活之后的 rev1 派发，实际得到 `active_revision=2; projected_attempt=1; projected_failure=old-revision`；rev1/rev2 的请求均显示 `persisted_revision=None`。若直接丢掉所有歧义记录，同样会漏算真正属于 rev2 的轮次和失败，不能自行把它定义为通过。
- 请求：请授权修改并点名 `src/codist/dispatch.py` 与 `src/codist/ledger_shapes.py`，在派发事件中提供可核验的修订身份并说明历史歧义记录如何表示；或指定已有、对每笔请求都能验证修订的权威读入口及兼容口径。现有 C-04 的 T05/T07 两段裁定保持不变。
- 尚未关闭：`review-r4.json` 另有两项 P1，分别是模块回收批准重开后滚出、收口后裸任务使用有效图纸上下文；没有开始后续修复。未修改提案所点名的生产文件、其他越界文件或 Git。

## 已取得的证据（不是通过回执）

命令从仓库根运行，设置 `PYTHONPATH=src`。C-01 在创建实现和测试前执行，图纸允许该真红。C-02～C-04 为现有离线用例结果，不覆盖上面的歧义场景。

| Case | 命令 | 退出码 / 关键输出 |
| --- | --- | --- |
| C-01 | `py -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte` | 1；`ModuleNotFoundError` |
| C-02 | `py -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte` | 0；L1 587 字节、L2 756 字节，删除 HEAD 重算逐字节一致 |
| C-03 | `py -m unittest tests.test_ledger_view.LedgerView.test_excludes_closed_items_and_higher_tiers` | 0；闭项、失效项不入 L2，无 L3/L4 读取 |
| C-04 | `py -m unittest tests.test_ledger_view.LedgerView.test_dispatch_inlines_l1_and_only_active_l2` | 0；提供方 L1 515 字节、自审 2/4；L2 缺席→出现→缺席；W-06 非法 tier 退出 3，`E_FIELD_OUT_OF_RANGE` |

§5 CLI_PROOF：`py -m codist.ledger view --tier 1 --help` 退出 0；`py -m unittest tests.test_ledger_view.LedgerView` 退出 0（16 项），其中真实 CLI 临时账本的 tier 1 为 518 字节、tier 2 活跃输出 111 字节、空 tier 2 输出 0 字节。另有 88 项相邻回归退出 0。独立复算见 `byte-audit.out`。

`py -m codist.arch check arch/ARCH-0001.md` 退出 0；`W_ARCH_PLANNED_MATERIALIZED` 由 5 条变 6 条，只新增 `ledger_view.py`，原有 3 条 ratchet 与 1 条预算告警不变。r1–r4 的 JSON 已落盘，均为 fail；保留空 `report.md`。

本次施工文件：新增 `src/codist/ledger_view.py`、`tests/test_ledger_view.py`，修改 `src/codist/ledger.py`。图纸未列的新增物仅为本派工目录内的取证文件（`C-01.out`～`C-04.out`、`arch-before.out`、`arch-after.out`、`byte-audit.out`、`cli-help.out`、`ledger-view-tests.out`、`regression.out`、`revision-proof.out`）、`review-task.md`、四轮评审 JSON/attempt 日志和本提案。未修改 `dispatch.py`、权威文件或 Git。
