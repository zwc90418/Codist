# DRW-0041/T01 施工要点（压栈 repair 图，单任务）

## 本班职责

只做一件事：**让改图预算只有一个权威读者，而且这个读者自己校验授权串**。

现在 `_effective_amend_budget` 只判 `capability_ref` 是非空字符串，而收敛守卫要求它匹配 `PRD_AUTHORIZATION`；
同一份账本、同一个 operator.override，两个入口读到不同预算。这不是「两边都要改」，而是**这套判定只能有一处实现**。

## 具体要做的事

1. 把 `_effective_amend_budget` 里的判据从「非空字符串」换成 `_is_valid_prd_auth`：有效 `operator@…` 串照常抬高预算，无效串绝不抬高。
2. 暴露一个公共读者（建议名 `effective_amend_budget(ordered, drawing_id)`），让调用方直接复用同一实现，不必各自扫一遍 operator.override。
3. 新建 `tests/test_supervisor_amend_budget.py`：先写红用例（无效授权串仍抬高预算 → 断言失败），跑出非零退出并存证据；改完实现后转绿；再补正例（有效授权串仍抬高）。
4. 跑既有 authority 套件与 converge、judge 两条跑道，证明零回归。

## 硬约束

- `supervisor_authority.py` 现在正好 400 行：**先腾再增**，不许为腾行删判据。
- 只许改本任务声明的文件；converge、supervisor、judge 三个模块一行不动（它们属于 DRW-0029/T05）。
- 不放宽四禁区、冻结字段与预算拦截；不加任何「无效授权也放行」的例外。
- 红证要在首次改实现之前采集，mtime 早于实现文件，且原样保留。
- 评审必须带当前时刻的时区时间戳（`review run` 的 `--at` 参数），缺了会写成 unspecified 而被后续验收拒绝。
- 评审用一轮独立报告即可；报告只能在评审落盘后写。

## 只读引用

- src/codist/supervisor_authority.py
- src/codist/supervisor_converge.py
- tests/test_supervisor_authority.py
