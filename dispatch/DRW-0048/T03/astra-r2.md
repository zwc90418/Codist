P0: 0
P1: 3
P2: 0

## 六问裁定
1. **通过。** `task.accepted` 按 `(drawing, task)` 保留，后续 revision 的 `task.activated` 不会覆盖它。`tests/test_m10_redispatch.py:144` 明确构造 rev7 已受理、rev8 再激活，先确认 rev8 确为 current，再断言拒派、零探测、零执行、零进程、零新增事件。
2. **部分通过。** 第九码缺版本、未知版本、`@1` 附第九码三个负例都从账本入口写入，均断言 `E_FIELD_OUT_OF_RANGE` 和账本不变。未知键、形状与码表混合错误、读链篡改仍是 `E_SEGMENT_TAMPERED`。但非任务作用域仍有两条写入路径未封住，见 Findings。
3. **回放通过，实际重派未完全通过。** `active_block_codes` 按显式版本取任务码子集；无版本旧记录仍走原任务码集合。合法 `@2/BLOCK_NO_ROUTE` 会进入 `active_blocks`，`guard_dispatch` 会拒绝。但显式 worker 入口没有消费这项拒绝，后续一次激活就能使两条路径裁决相反。
4. **通过。** `src/codist/worker.py:222` 先验顶层数组，再逐行校验三个必含键、值类型及格式，并要求 `(drawing_id, task_id)` 严格递增；整表通过后才选目标行。未请求行缺键、重复或乱序也会拒绝。
5. **通过。** `src/codist/supervisor_judge.py:232` 先验事件链，再按指定 `seq`、角色、载荷中的图号和任务号，以及事件发生时解析出的注册 revision 核对归属。缺 `drawing_id` 不再用调用方图号补齐。
6. **未见去重、分段、写入顺序或既有收敛用例的语义漂移。** T04 的显式路由、开关互斥和先裁决后探通道仍在；缺口是该裁决与档四守卫不一致。候选九个 SHA-256 绑定均已核对；本轮未跑测试、未改文件、未写 Git。

## Findings
- [P1] `src/codist/worker.py:238` — 显式重派只调用 `judge_redispatch`。同图同任务依次出现合法 `@2/BLOCK_NO_ROUTE`、`task.activated`，中间没有合法 `task.unblocked` 时，`src/codist/supervisor_judge.py:293` 会用激活覆盖阻塞；`src/codist/supervisor_converge.py:370` 却仍按活动阻塞拒派。其余预检满足时，worker 可进入通道探测。现有用例只检查阻塞后立即重派，没有覆盖这条序列。
- [P1] `src/codist/ledger_shapes.py:510` — 无版本记录仅在 `code == BLOCK_NO_ROUTE` 时进入码表校验。因此无版本的 `task.blocked` 携带仅限 loop 的 `BLOCK_LEDGER_UNRECOVERABLE`，其余必填字段合法，即可新增到账本；回放却不把它计入任务阻塞。`tests/test_m10_redispatch.py:217` 的 loop-only 负例保留了 `@2`，没有覆盖这个写入分支。
- [P1] `src/codist/ledger_store.py:317` — 写入端只检查 `object.kind` 是否属于全局闭集，随后只把 payload 传给码表校验。合法的 `@2/BLOCK_NO_ROUTE` payload 配上 `object.kind="system"` 仍可写入；收敛回放又能从 payload 的图号、任务号建立活动阻塞。现有负例检查的是“任务封套配 loop-only 码”，不是“非任务封套配第九码”。

## 结论
fail