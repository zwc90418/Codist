**结论：暂不通过。** 正常账本上的投影符合 R1，真实账本收据也得到 `DRW-0027 / dispatch / T01`；但新投影对激活事件的采信与现有账本视图不一致，且 C-05 未达到裁定要求的全绿。本轮只读，未修改文件、未运行测试。

**P0: 0, P1: 0, P2: 3, P3: 1**

| 级别 | 位置 | 根因与修复建议 |
|---|---|---|
| P2 | `src/codist/next.py:75` | 激活只检查图 ID，不检查该修订是否已注册。若先注册 `A@1`、再注册 `B@1`，随后收到指向未注册 `A@2` 的激活，`next` 会改选 `A@1`；而 `DrawingContext` 会忽略该激活。该边界有真实账本写入用例，见 `tests/test_ledger_view.py:512`。建议只让**事件发生时已注册的 `(id, rev)`** 更新排序，并补双图回归；选中后仍按 R1 返回该 ID 最新的 validated payload。 |
| P2 | `src/codist/next.py:65` | 新增的激活、关闭、重开分支没有检查事件角色。`verified_events()` 校验角色属于已知集合，不校验它是否有权发出该类事件（`src/codist/ledger_core.py:958`）；同一次 `collect_facts` 中，`_current_task` 却按 `allowed_roles` 过滤（`src/codist/next.py:304`）。因此两份事实可能基于不同事件选图。建议在图纸投影入口复用同一角色规则，并断言无权角色的事件不改变选图。 |
| P2 | `dispatch/M9/QUEUE-PROJECTION/run/05-c05-full-suite.out:607` | C-05 实际为 8 fail、2 error、3 skip；`dispatch/M9/QUEUE-PROJECTION/ruling-1.md:55` 明确要求全绿。失败栈指向写集外，但所列收据没有同环境下未打补丁的 HEAD 对照，且“基线已红”不等于满足原判据。建议将 C-05 标为未通过；由写集外责任方恢复全绿，或凭基线差分取得明确豁免，不要在本单越界修复。 |
| P3 | `tests/test_next_stage.py:390` | 全闭兜底只有一张图，无法区分“最后 validated”与“最后 activated/closed”；三种实现都会绿。建议增加双图全闭例，让最后注册的是 B、最后激活并关闭的是 A，断言仍选 B；再关闭里程碑，断言 `close → done`。 |

**其余核对**
- `src/codist/next.py:66` 对重复 `seq` 用输入位置破平局；缺失或布尔 `seq` 用位置代替，不把 `True` 当作序号 1。该行为对固定输入确定；正式账本在 `src/codist/ledger_store.py:120` 已拒绝这些序号。布尔 validated `revision` 被排除，缺失或非字典的 `drawing` 在选图函数内被忽略。
- 完全未注册的 ID 不进入候选；指定里程碑时，其他里程碑的图不会挤掉本里程碑的图。关闭、重开按顺序生效；只要存在匹配的未闭候选就不会走兜底。三个 `collect_facts` 调用点的有参／无参语义兼容；`_preflight_authority` 实际调用在 `src/codist/next.py:493`，其输入已限定单一来源 ID，仍能取回注册记录。
- 差异确认：选图函数外只删注释和空行，未删校验、docstring 或 CLI 声明，不影响基于 AST 的 `enumerate_inventory`；既有测试断言未改。收据记录先红 3 个子例、后绿 15 项，定向 79 项、督导 39 项、13 道门禁均通过；行数为 UTF-8 641、默认 `Get-Content` 639。工作区另有写集外差异，未将其归因于本补丁。