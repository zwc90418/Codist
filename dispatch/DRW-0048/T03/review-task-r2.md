# DRW-0048/T03 复审（gpt-6.2-astra）——只核 r1 的 3 P1 + 2 P2

上一轮 `dispatch/DRW-0048/T03/astra-r1.md` 判 **P0=0 / P1=3 / P2=2 / fail**。图纸已升 **rev10**（写集 8 条，含 `ledger_core.py`），run3/run4 逐条修。本轮只判「五条是否真修掉」+「修过程中有没有新洞」。**不跑测试、不改文件、不写 Git。**

## 事实

- 图纸 rev10；T03 交付物 D-01..D-08；写集八条：`flow_model.py`、`supervisor_judge.py`、`worker.py`、`ledger_shapes.py`、`supervisor_converge.py`、`ledger_core.py`、`tests/test_m10_redispatch.py`、`dispatch/M9/redispatch-list.json`。
- 候选：`dispatch/DRW-0048/T03/code.diff`（9 绑定，`diff_hash 49f4bedd…`）+ `code-bundle.json`。
- 督导实测：重派 **9/9**、worker 入口 **27/27**、预检 **28/28**、适配器 **11/11**、`tests.test_ledger_core` **17/17**、`tests.test_event_payload_shapes` **18/18**、`tests.test_supervisor_converge` **14/14**、`drawing check` 退出 0（仅一条 wiring warning）；写集恰为八条声明路径。

## 必答问题

1. **[P1-1] 跨 revision 受理**：受理终态是否按 `(drawing, task)` 保留、只有激活授权绑 revision？「rev7 已 `task.accepted`、rev8 又 `task.activated`」是否被拒、且零通道零事件？
2. **[P1-2] 版本 + 码**：`ledger_shapes` 的 `block_code_table_violations` 是否覆盖缺版本/未知版本/`@1` 附第九码/非 task scope，且账本写入入口**只在这一类违规上**透出 `E_FIELD_OUT_OF_RANGE`？真篡改、未知键、混合错误是否仍 `E_SEGMENT_TAMPERED`（有没有被顺手放宽）？三个负例是否从账本入口走、断言零新增事件？
3. **[P1-3] 档四回放**：`active_block_codes` 是否按事件显式版本取子集、`@2/BLOCK_NO_ROUTE` 是否计入 `active_blocks`、守卫是否据此拒绝重派？旧八码行为是否不变？
4. **[P2-4] 清单整表校验**：是否校验整表（数组、三必含键、唯一、排序）而不是只校验被请求那一行？
5. **[P2-5] 简报归属**：是否只接受已核验事件（含解析出的 drawing/task/revision）、缺 `drawing_id` 时不再用调用方图号顶替？
6. **新洞**：`ledger_core` 改动有没有让其它路径的错误码漂移（去重、分段、写入顺序）？`supervisor_converge` 的改动有没有改变既有 14 例的语义？`worker.py` 的守卫与 T04 的 `--dispatch-target` 契约是否仍一致？

## 输出

```
P0: n
P1: n
P2: n

## 六问裁定
1.
2.
3.
4.
5.
6.

## Findings
- [P?] `file:line` — 问题、证据

## 结论
pass / fail
```
