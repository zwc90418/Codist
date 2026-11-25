**评审结论：T02 r2 不宜验收。** 最重要的问题是：任务全为终态并不等于里程碑已进入 `close`；当前实现会在督导仍应待命时打开 L4 债表。另有旧版本任务事实提前放行、历史回放使用未来注册事件、损坏债表被当成空表等问题。以下均为静态复核路径；未修改文件，未运行测试套件。

**P1｜阶段门禁与漏债**

1. **任务终态被误当成里程碑可收口。** `src/codist/ledger_close.py:113`（`L4_STAGE_DERIVATION`、`W-03`、`AC-195/c2`）。复现：已确认计划把两个 REQ 分给 M9，已注册图只覆盖其一，图内任务全部受理。L4 遍历任务后直接返回 `close`；而 `src/codist/supervisor_queue.py:216` 只用已关闭图纸计算覆盖，缺一个 REQ 就返回 `standby`。正例夹具甚至没有 `drawing.closed`。**修复：**共享督导的收口资格判据，不以“已注册图没有待办”代替“已关闭图覆盖全部需求”；增加缺覆盖时退出 3、零债表读取的反例。

2. **未绑定已确认的计划，改工作文件即可切换收口对象。** `src/codist/ledger_close.py:86`（`W-03`、`W-05`、`R4`）。复现：已确认顺序是 M9、M10，M9 仍在施工，M10 的图内任务已终态；只交换计划文件里的顺序，不追加 `milestones.confirmed`。代码会选 M10，未比较事件中的 `plan_digest`。把 `milestones` 改成空数组还会进入“计划文件缺失”的回退。**修复：**有摘要就校验 canonical 计划摘要；区分文件缺失、合法历史计划和与确认事实冲突的计划，后者不能触发回退。

3. **没有激活记录时，旧版验收会通过新版门禁。** `src/codist/ledger_close.py:64`（`W-03`、`R5`、`R17`）。复现：注册 rev1，以带图号但不带 `rev` 的任务坐标受理 T01，再注册含同名 T01 的 rev2，全程没有 `drawing.activated`。`revisions` 只在激活时更新；`effective_rev=None` 没被拒绝，rev1 的验收于是算给 rev2。跨截止点的裸坐标还有相同风险：只重放过滤后的事件，会把原来属于另一激活图的任务重新归属。**修复：**先在完整验证链上解析事件当时的注册坐标，再检查该坐标在截止点是否可见；无法归属的事实不能证明终态。

4. **补审判定绕过 `at <= now`，未来注册能改变历史 L4。** `src/codist/ledger_close.py:238`（`AC-195/c2`、`R17`、`R22`）。复现：先固定收口时刻 T，再追加 `at>T` 的新图注册，不把新图加入当时的 `REVIEW-DEBT`。`review_debt.validate` 经 `src/codist/review_debt.py:326` 重读全账本，新图会参与覆盖判定，原本可生成的 T 时刻 L4 可因此报 `E_REVIEW_DEBT_COVERAGE`；`@2` 补审绑定也会重新建立全链索引。**修复：**把同一次加载所得的截止点制品集合和注册索引一起传给覆盖、补审两个判据，不在聚合中重新取链尾。

5. **其他版本的验收可以抹掉当前版本的 deferred。** `src/codist/ledger_close.py:319`（`AC-195/c2`、`R5`）。复现：rev2/T01 已 `skipped(deferred)`，随后到达显式标注 rev1/T01 的 `task.accepted`。阶段判定会忽略这条旧验收，但债表只按 `(drawing_id, task_id)` 执行 `pop`，于是 rev2 的任务仍为 skipped，未恢复清单却为空。**修复：**用已解析且可见的注册坐标核对验收版本后再销债；分别测试同版验收、旧版迟到验收、无 `resume_after` 的未恢复项。

6. **已存在但不可作为文件读取的债表被当成无债。** `src/codist/ledger_close.py:179`（`W-05`、`AC-195/c2`）。复现：在合法 close 夹具中，把 `drawings/RUN-DEBT.json` 或 `arch/clock-allowlist.json` 换成同名目录。`src/codist/run_debt.py:127` 和 `src/codist/plan_inputs.py:80` 都把 `not is_file()` 解释为“不存在”，L4 成功输出空类目。**修复：**只有路径确实不存在才能按空表处理；已存在但类型错误、不可读的输入必须返回对应表的错误码且不输出清单。

**P2｜债表、接线与测试**

7. **ARCH 表只验证到期值，不验证债务条目本身。** `src/codist/ledger_close.py:190`（`W-05`、`R1`）。复现：`layers-allowlist` 只留 `[{"due":"M10@2099-12-31"}]`；缺 `from/to/owner/reason` 仍可成功输出。`ratchet` 中值为 `{}` 的条目也因没有 `due` 被静默跳过，与合法的无期限存量基线混为一谈。**修复：**先复用三表各自的行形状校验，再做日期过滤；保留合法存量，不放过损坏行。

8. **历史图纸未验哈希就能决定是否隐藏 deferred。** `src/codist/ledger_close.py:294`（`AC-195/c2`、`R4`）。复现：对没有 `milestone` 字段的历史注册，只把对应归档图纸里的里程碑改为已关闭的 M8，保持 revision 不动。代码取该值后在第 326 行跳过债务；缓存键虽含 `drawing_hash`，读取时却不核验。这里打开的是**归档图纸正文**，不是归档收据，两者应区分。**修复：**优先用已验证的注册元数据；若合同允许读取历史机器块，必须同时核对 id、rev、hash，无法证明归属时不能据此隐债。

9. **结构化清单漏掉同一评审债表中仍阻塞收口的 P0/P1。** `src/codist/ledger_close.py:132`（`AC-195/c2`、`R3`）。复现：`P2-DEBT.json` 只留一条合法的 `severity="p1", status="open"`。L4 评审债为空，但 `src/codist/review_debt.py:1556` 的真实收口门仍明确拒绝该条。**这不是自豁免**，而是呈给操作员的清单漏报。**修复：**复用收口门的阻塞级别集合，保留原 severity；不要把 P0/P1 改标成 P2。

10. **同一瞬间换个时区表示，到期结果就不同。** `src/codist/ledger_close.py:343`（T02 `declarations.time.tz`、`R22`）。复现：到期日为 `2026-11-25`，分别注入 `2026-11-25T16:30:00Z` 和 `2026-11-26T00:30:00+08:00`。二者是同一瞬间，但 `now.date()` 不同，P3、ARCH、RUN-DEBT 的过期结果会不同；CLI 实际注入 UTC。**修复：**按合同统一转为 `Asia/Shanghai` 后取业务日期，并断言两种表示输出逐字节一致。

11. **损坏教学债可以绕过结构化错误处理。** `src/codist/ledger_close.py:273`（`W-05`、`R6`）。复现：教学债行的 id、owner、due 均合法，仅设 `status=[]`。对 `frozenset` 做成员检查会抛 `TypeError`，CLI 不捕获该异常，结果是 traceback，而非形状错误码。**修复：**先验证 `status` 为字符串，再检查枚举；加入只损坏这一个字段的反例。

12. **图纸声明的生产接线没有发生。** `src/codist/ledger_view.py:323`（`W-03`、`W-05`、`R15`）。CLI 实际调用 `build_tier → ledger_close.build_tier4`，未经过 `CloseDebtProjection → CloseDebtLedger`。`tests/test_ledger_query.py:1075` 分别调用两套入口比较字节；即使 CLI 完全绕过两个合同符号，这个断言也会通过。**修复：**让 CLI 的薄转发实际经过声明的权威入口，且只加载一次验证链；从 CLI 侧验证消费者确实调用该入口。

13. **收据禁读与 P2 端到端阻塞断言都有假绿路径。** `tests/test_ledger_query.py:779`、`tests/test_ledger_query.py:1072`（`AC-195/c2`、`R15`）。归档收据哨兵只是在磁盘上创建，没有事件引用；实现即使打开所有**被引用的**收据也能通过。`closure.main` 只断言退出 2；夹具本来就有其他阻塞，纵使 closure 不再报告 P2，此处仍绿。另行调用 `closure_gate` 不能证明 CLI 消费了该结果。**修复：**让真实事件引用受保护的收据路径；解析 closure 的 JSON，断言具体 P2 ID 和阻塞码，并在删 `HEAD.json` 后核对缓存没有被重建。

14. **损坏输入的退出码与 W-05 原文冲突。** `tests/test_ledger_query.py:1171`（`W-05`、`R6`）。复现：close 夹具中的 `REVIEW-DEBT` 写成非法 JSON。测试要求表专属错误、退出 2；`dispatch/M9/DRAW-M9B/DRW-0026.draft.md:343` 字面上却把“债表损坏”也归入 `E_FIELD_OUT_OF_RANGE`、退出 3、不得读表。后者无法用来判定已打开文件的内容是否损坏。**修复：**修订合同，拆成“非 close：不读表、退出 3”和“close 且表损坏：无部分输出、按表报错退出 2”，再分别锁定断言。

**已核对且未见回归：**四个生产文件行数分别为 `ledger_close=378`、`ledger_view=398`、`ledger_query=392`、`ledger=143`；`ledger_query` 与能力基线无工作区差异，基线登记总数为 486。新增模块未见直接 `service → cli` 依赖、与 `ledger_view` 的导入环或直接墙钟调用；CLI 参数仍显式声明。`src/codist/worker.py:219` 的派发路径只请求 L1/L2。未发现 L4 写盘、修改债务状态或削弱真实 P2 收口门的生产路径。

P0=0, P1=6, P2=8, P3=0