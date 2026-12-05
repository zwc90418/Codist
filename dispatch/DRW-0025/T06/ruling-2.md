# 裁定 R2：放行执行器「无独立截止」+ 修正 T05 两条停滞断言 + 余项转债

三点逐条拍板。**这不是「你做得不对」，是三轮评审把范围越推越宽了**——先划边界：

**本单的验收面只有 AC-202 c1–c4**（配置轴解析 / 达限存活与 kill-extend / 失联三态 / 熔断两态）。`codex-r4.md` 里
P1 #1（快速完成与重启的 `dispatch.started` 幂等补账）、P1 #3（重启带旧包时的孤儿核验）、P2 #1（`.del` 恢复）、
P2 #2（`@1` 快照兼容）**都不在 AC-202 里**，属于加固项 → 转债，不在本单修。

## 1. 授权 `channel_adapter.py` + `process_tree.py`（只为 c3 的「无独立截止」）

同意你的判断：`2 * MAX_BUDGET_SECONDS + 86400` 是**假无限**，而 `wake_requested_at` 受 `tick_s` 与重启影响可以任意后移，
所以有限整数**证明不了**「物理截止晚于宽限」。受督导的执行器应当由 `TreeControl` 显式回收，不设自己的 deadline。

授权范围严格限定（超出即越权）：

- 只加一条**受督导模式**：调用方同时传入 `TreeControl` 且 `timeout=None` 时，执行器不设独立截止，只等进程退出或 `control.cancel()`；
- **默认路径逐字节不变**：没有 `control` 时 `timeout` 仍必须是正整数，`None` 一律 `E_FIELD_OUT_OF_RANGE`（沿用现有错误码，不新增）；
- `agy` 通道 `timeout is None` 时省略 `--print-timeout`（别拼出 `Nones`）；
- 补两条负例：①无 `control` 传 `None` → 拒绝；②有 `control` 传 `None` → 执行器不按时长杀、只在 `cancel()` 后回收；
- `supervisor_wake.py:393` 那个假无限值同步删掉，改传 `None`。

## 2. 拍板 2a：改 T05 的两条 `Stall` 断言

选 **2a**，理由写在前面让你照抄进报告：那两条断言（`tests/test_supervisor_wake.py:615-619`、`:653-659`）
是在 **T05 时还不存在 `soft_budget` 生产者**的前提下写的，断言「停滞回收后保留软预算包」。T06 引入生产者后，
这个行为变成「用一个对本轮已失效的包把下一 tick 顶住」，而 `kill`/`extend` 对已完结轮次都是空操作——**是坏行为，不是契约**。

授权修改这两处，改成 T06 语义：本地停滞回收前按本轮身份清理失效的 `soft_budget` 包。
同时**禁止**顺手改同文件其它 22 条断言；改完必须给「只这两处、其余逐字未动」的 diff 证据。

## 3. 行数：腾挪一处即可，不用新模块

- 放行把 `supervisor_wake.py:47-93`（47 行红步骤核验）迁进 `src/codist/worker_receipt.py`（现 340 行）；
  在 `supervisor_wake` 保留同名别名（`from .worker_receipt import ...`），**测试零改动**。
- `supervisor_budget.py` 的 98 行钉目录 IO **不迁、不新建模块**——本轮不需要那 20 行（P2 项已转债）。
- 目标：`supervisor_wake.py ≤ 400`、`supervisor_budget.py ≤ 400`、`worker_receipt.py ≤ 400`、`channel_adapter.py`／`process_tree.py` 只增不改语义。
- 仍不许去 `arch/**` 登记例外。

## 4. 自评审口径（这条同样重要）

下一轮只读评审（`codex-r5.md`）的提示词里必须写死：**findings 只有引用 AC-202 c1–c4 或 `drawings/DRW-0025.md` T06 的
`expect`/`must_not` 才算 P0/P1；其余一律 advisory**。P0/P1 必须清零，P2/P3 允许带 note。

## 收口要求（不变）

补齐证据后写 `report.md`：AC-202 c1–c4 各自证据（文件 + 行号 + sha256）、c3 三态逐条、`extend` 后循环不再按旧水位暂停、
`kill` 后进程树回收且 `status=="killed"`、熔断 `pause`/`continue` 两态；外加「已知残留」四条（P1 #1/#3、P2 #1/#2，
owner=supervisor、due=M9b）与一句「本次把常驻消费接线落进 `supervisor_wake`」（我要用它更正图纸的 `not_consumed`）。
