# DRW-0048/T03 复审 r3（gpt-6.2-astra）——只核 r2 的 3 条 P1

`astra-r2.md` 判 **P0=0 / P1=3 / P2=0 / fail**，六问里四问已通过。图纸已升 **rev12**（写集 9 条，含 `ledger_store.py`），run5 逐条修。**只判这三条 + 有无新洞，不重开新议题。不跑测试、不改文件、不写 Git。**

## 事实

- 图纸 rev12；T03 交付物 D-01..D-09。
- 候选：`dispatch/DRW-0048/T03/code.diff`（10 绑定，`diff_hash b2682deb…`）+ `code-bundle.json`。
- 督导实测（全部我自己跑的）：重派 **12/12**、worker 入口 **27/27**、预检 **28/28**、适配器 **11/11**、`ledger_core` **17/17**、`event_payload_shapes` **18/18**、`supervisor_converge` **14/14**、`worker_contract` **182/182**（1 既有 skip）；`drawing check` 退出 0；写集恰为九条声明路径。

## 必答问题

1. **[P1-1] 重派与档四一致**：`_dispatch_route` 是否复用了档四守卫的同一判据（不是第二套）？「合法 `@2/BLOCK_NO_ROUTE` → `task.activated`（无 `task.unblocked`）→ 清单项」这条序列是否**拒派**且零探测、零进程、零新增事件？`unblocked` 之后是否又能正常重派（别修成一律拒）？
2. **[P1-2] 无版本 task.blocked**：是否所有 task-scope 的 `task.blocked` 都按码表版本校验（无版本 = `@1` 八码）？「无版本 + loop-only 码」是否拒 `E_FIELD_OUT_OF_RANGE`、零新增事件？「写入端接受」与「回放端计入」是否同一判据？旧 @1 记录回放是否原样？
3. **[P1-3] 封套与码 scope**：`ledger_store` 写入前是否校验封套 kind 与码 scope 一致？「`@2/BLOCK_NO_ROUTE` payload + `object.kind='system'`」是否拒、零新增事件？「任务封套 + 第九码」正例是否仍可写入？
4. **新洞**：这三处改动有没有让既有 `E_SEGMENT_TAMPERED` 用例漂移、或让 `test_worker_contract` / `supervisor_converge` / `ledger_core` 的语义变化？

## 输出

```
P0: n
P1: n
P2: n

## 四问裁定
1.
2.
3.
4.

## Findings
- [P?] `file:line` — 问题、证据

## 结论
pass / fail
```
