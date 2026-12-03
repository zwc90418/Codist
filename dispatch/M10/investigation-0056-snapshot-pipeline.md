# 调查四：T02 反复在入口旁路失败，是否应改为单一受信快照管线/拆任务

只读（`gpt-6.2-astra`，high）。读 `astra-r28.md`、`astra-r26.md`、`investigation-0056-conservative-rule-result.md`、`approval-s4.md`，看 `review_checks.py` 的 `_verified_pin_map`/`_reg_material`/`_slice_spans`/`_hops_preserve_item`/`document_receipt_inputs` 与 `doc_review.py` 的 `run_document_review`/`_execute_shards`。

## 事实

- 已批准 S4；R25 实现、R26 fail、R27 修、R28 仍 fail。
- 剩余 P1 都是入口/管线层，不是 S4 判据本身：① pin 内容哈希与展示取样两次读，中间可替换；② 输入 `stale` 仍派题；③ 已验前驱节点存在时 `baseline_block is None` 仍写 `missing`；④ 历史 `inherited` 边无条件按 S4；另有 P2/P3。
- 每轮修复都在给现有函数打补丁，行数已 1917/1920，没有空间再叠。

## 必须回答

1. 是否应把 T02 重构为**单一受信快照管线**：一次读字节 → 一次校验（注册哈希/pin/身份）→ 一份 block+text 索引 → 展示/归属/派题全部从这份快照派生；任何第二次读盘都禁止。给出最小结构（函数/数据）与行数估计（可删哪些现有函数）。
2. 入口拦截应放在哪一层：`document_receipt_inputs` 返回 `ok=False` 时，`run_document_review` 是否必须零派题、零 `ASSIGNED_KEYS`、零外部调用？是否需要在 `doc_review` 入口统一 `stale`/`missing`/`current` 的前置门？
3. 已验前驱 `baseline_block is None` 的正确三态：复用已验节点 vs `missing` vs `stale`；需要哪些受信绑定（原文 SHA/执行 SHA）才能复用。
4. 历史 `inherited` 边：如何按 `exec.delta_policy` 分流；旧策略收据的固定正例应包含哪两类（`current`、`inherited`）。
5. 是否应把 T02 拆成两个任务：T02a「S4 判据与对象身份」、T02b「入口单一快照与派题门」？评估对图纸 amend、T03 依赖、M10B 排期的影响；拆与不拆哪个副作用小。
6. 给最小实施顺序与验收判据（测试名/真实入口），并判断下一轮能否一次收口；若不能，指出剩余风险。

## 输出

`verdict: refactor-single-snapshot | split-task | keep-patching | other`，逐条回答，最后给最小实施清单。
