**复审结论：T02 r2 不宜验收。** 已逐项静态复核 Round 1 的 14 条 finding；未修改文件，未运行测试套件。最重要的两条反例是：督导仍有活跃图时，L4 可以打开债表；rev2 的 deferred 仍可被迟到的 rev1 事件清掉。以下均为源码可追踪的复现路径，不是实跑结果。

**P1｜阶段门禁与漏债**

1. **P1-1，未关闭：调用了耗尽判据，却没有证明队列已耗尽。** `src/codist/ledger_close.py:117`（`DRW-0026/W-03`、`AC-195/c2`）。让 M9 的关闭图覆盖全部 REQ，再激活一张 M10 图。真实督导在 `src/codist/supervisor_queue.py:355` 返回 `active`，不会调用 `exhaustion`；L4 却直接调用它，后续只排除属于 M9 的未关闭图，于是进入 M9 的债表读取。M10 图已入队但尚未激活时也有同样分歧。
2. **P1-1，另一条独立路径：无法判定里程碑的图被当成无关图。** `src/codist/ledger_close.py:130`、`src/codist/ledger_close.py:139`（`DRW-0026/W-03`、`R5`）。让图 A 独自覆盖 M9 全部 REQ；再注册同属 M9 的图 B，使用合法的旧版注册形状，不写可选 `milestone`，不激活也不关闭。即使 B 有可验的 M9 机器块，未激活图分支也只查注册字段，仍会放行。另一个反例是 B 已关闭但有非终态任务：只要 B 的机器块缺失或哈希不符，`block_for` 就返回 `{}`，第 139 行直接跳过全部任务。两种情况都不能证明“M9 各图已收完”。
3. **P1-2，部分修复：无摘要旧计划由工作文件给自己作证。** `src/codist/ledger_close.py:114`（`DRW-0026/W-03`、`R4`）。旧 `milestones.confirmed` 不带 `plan_digest`，但记有 `requirement_count=2`。从工作计划删去尚未覆盖的第二条 REQ，保留 PRD/ARCH pin。代码不核对确认事件的计数，反而把改后计划的摘要补入事件副本，再交给 `exhaustion`；L4 因此可放行，真实督导在 `src/codist/supervisor_queue.py:212` 则返回 `standby`。**有摘要时的篡改拒绝、空里程碑数组拒绝均已修复。**
4. **P1-3，部分修复：同一条历史裸 `skipped` 能证明任务终态，却不进入债表。** `src/codist/ledger_close.py:135`、`src/codist/ledger_close.py:330`（`AC-195/c2`、`R5`）。在旧验证链里，激活图 A 后出现 `object.id=T01`、payload 无 `drawing_id` 的 `task.skipped(deferred)`，随后关闭 A。阶段聚合按当时的激活图把 T01 判为 `skipped`；债表聚合却因 `lifecycle_owner` 为空跳过同一事件。结果是 L4 放行且不列该债。`src/codist/ledger_view.py:93` 对这种历史事实明确不计状态。**无激活的 rev1 验收串到 rev2，以及完整链与截止子集坐标不一致的问题，已见修复。**
5. **P1-4，部分修复：补审索引隔离了未来事件，但绑定模式仍由未来工作稿决定。** `src/codist/ledger_close.py:267`、`src/codist/review_debt.py:435`（`AC-195/c2`、`R17`、`R22`）。固定 T：rev1 有一份其余字段合法、但制品字节摘要不符的 `@2` 记录，此时应列为未消费。保留真实 rev1 归档与注册快照，在 T 后把**同一张图**升为 rev2，再回放 T。`known` 和 `event_index` 虽仍只含 rev1，`_binding_mode` 却读取当前工作稿，切到 `superseded`，不再比对原字节摘要，历史债可从清单消失。现有反例新增的是**另一张图**，未触发此分支。
6. **P1-5，部分修复：旧版验收不能再销债，但旧版 `skipped` 仍能。** `src/codist/ledger_close.py:330`（`AC-195/c2`、`R5`）。先记 rev2/T02 `skipped(deferred)`，再到达显式指向 rev1/T02 的 `skipped(superseded)`。第 337 行不比较版本就 `pop`，rev2 债消失；若迟到的是 rev1 `skipped(deferred)`，第 332 行则把债覆盖成 rev1。**原有迟到 `accepted`、新版验收销旧债、无 `resume_after` 三条路径已见修复。**

**P2｜输入、证据与合同**

1. **P2-8：历史块校验已加，但同版本工作稿哈希不符时不尝试可信归档。** `src/codist/ledger_close.py:39`（`DRW-0026/W-03`、`R4`）。保留唯一覆盖 M9 的真实 rev1 归档，只改工作稿内容而不改 `revision`。L4 选择工作稿、哈希失败后返回 `None`，误拒合法 close；督导使用的 `src/codist/drawing_registry.py:423` 会继续尝试归档并找到匹配块。
2. **P2-8 的回归测试没有经过它声称保护的分支。** `tests/test_ledger_query.py:1124`（`AC-195/c2`、`R15`）。夹具在 `tests/test_ledger_query.py:785` 已给 rev1 注册写入 `milestone="M9"`，因此 `milestone_for` 在 `src/codist/ledger_close.py:315` 直接返回；最终断言保留的还是 rev2/T02。即使移除历史块哈希检查，篡改归档的断言仍可通过。有效反例需要保留一笔**未销的 rev1 债**，且其注册没有 `milestone`。
3. **补审聚合不认识已确认的里程碑计划。** `src/codist/ledger_close.py:21`（`AC-195/c2`、`R5`）。在合法 close 夹具中给 `REVIEW-DEBT` 添加 `kind="milestones"`、`id="PLAN"`、`rev` 对应可见确认事件的未评审条目。`review_debt.KINDS` 允许该种类，确认生产者也写入 `PLAN/rev`，但 `_REG_SPECS` 只有三种事件，`known["milestones"]` 恒空；投影以 `E_REVIEW_DEBT_UNKNOWN` 拒绝整份清单。
4. **损坏的补审记录仍可让 CLI 抛出未分类异常。** `src/codist/ledger_close.py:267`、`src/codist/review_debt.py:1053`（`DRW-0026/W-05`、`R6`）。给一个真实债务条目的 `.review.json` 写入 `{"schema":[]}`。成员检查把列表传给 `LEGACY_SCHEMAS` 这个 `frozenset`，产生 `TypeError`；CLI 不捕获它，得到 traceback 而不是结构化错误。此问题与已修的教学债 `status=[]` 不同。
5. **P2-7 的单行形状已修，但层级例外表仍接受权威解析器拒绝的重复边。** `src/codist/ledger_close.py:215`（`DRW-0026/W-05`、`R3`）。在 `layers-allowlist.json` 放两条字段均合法、同 `from/to`、均锚定 M9 的记录。L4 成功并重复计债；`src/codist/arch_layers.py:361` 明确以 `E_ARCH_LAYER_IMPORT_INPUT` 拒绝同一条边重复登记。
6. **P2-14，未关闭：W-05 仍有两套可观察的退出码。** `dispatch/M9/DRAW-M9B/DRW-0026.draft.md:343`、`tests/test_ledger_query.py:1413`（`DRW-0026/W-05`、`R6`）。在合法 close 中把 `REVIEW-DEBT` 写成非法 JSON：实现和测试要求表专属错误、退出 2、stdout 为空；图纸仍规定 `E_FIELD_OUT_OF_RANGE`、退出 3、不得读表。**这是督导侧合同遗留，不是要求 worker 越权改图。** 计划在报告中上报，不等于合同已经修订。

**其余上轮项已静态确认关闭：** P1-6（同名目录不再按缺表处理）、P2-9（保留阻塞债原 severity）、P2-10（统一上海业务日）、P2-11（教学债先验字符串）、P2-12（CLI 实经两个权威符号，仅加载一次验证链）、P2-13（真实事件引用禁读路径、收口 CLI 断言两个 P2 ID、删 HEAD 后检查未重建）。计数按独立复现路径，不按上轮编号去重。

P0=0, P1=6, P2=6, P3=0