# 只读自评审：ARCH-0001 rev19 补审记录 + 补审判定逻辑（r2）

你是独立评审者，只读。**不要跑测试套件**（会挂死），不要修改任何文件，不要相信被评者的自述；
所有事实以仓库里的文件、账本与命令输出为准。允许运行不写盘、不落账的只读命令；若 `py` 启动器不可用，
就用直接读文件、解析 JSON 与复算哈希完成核对，并在结论里写明哪些命令没跑。

## 背景

r1 已对 `arch/ARCH-0001.rev19.md` 做过一次只读评审：字节绑定、pin-only、账本 pin/哈希、
占位叙述均通过；r1 的唯一 1 条 P2 指向**补审消费器**（`_content_pin` 丢弃含 `kind` 的四字段 pin），
不指向 ARCH 内容，不需要 ARCH rev20。该 P2 已在本轮修复。记录当前**没有**提前宣称 r2 结论；
请按你实际看到的文件给结论。

按任务书，`dispatch/ARCH-REV19/report.md` 与 `receipt.md` 只能在评审落盘后写，本轮不存在是
**预期**，不要据此判 finding；`run/01`、`run/02`、`run/03`、`run/05` 已由 worker 真实执行并落盘。

## 本轮被评对象（两件，必须分开给结论）

### A. 补审记录 `reviews/ARCH-0001.rev19.review.json`

逐项核对：

1. `schema=codist/review@2`、`type=arch`、`mode=delta`、`stage=已完工` 是否与机器轴一致
   （`review_model.axes('.', 'arch', 'arch/ARCH-0001.rev19.md')`；`mode` 由已注册上一版决定，
   `stage` 从账本事件算，不是手填）。
2. `input.artifact`：`kind/id/rev/path` 指向 `arch/ARCH-0001.rev19.md`；`sha256` 必须是该文件
   实际字节的 sha256（`d1bcb6e4…`），`bytes_len=90022`；与账本 `arch.registered` rev19 的
   `snapshot.sha256` 一致。
3. `input.pins`：必须恰好是 `arch.registered` rev19 事件的 `payload.prd`
   （`PRD-0001 rev33 / 133accf1…`），不是最新 pin、不是 rev18 的 rev32。
4. `coverage`：pin-only 的 `req_refs`/`ac_refs`/`tasks` 为空是合法的（本版组件/模块/ADR 与
   rev18 逐字相同，scope 为空）；`anchors` 必须写**本次实际核过**的锚点，且不能是
   “借 rev18 的清单”而没有核对映射。核对 15 个锚点与 `reqdiscuss/codist/coverage.json`
   的 `target` 是否仍然成立。
5. `findings=[]` 是否说得通：r1 的 P2 是工具缺陷（已修），不是 ARCH finding；不要把工具
   finding 写成 ARCH 的 finding，也不要把 ARCH 的 finding 悄悄写进 brief 而不进 findings。
6. `exits[]` 是否逐条真实：命令与退出码必须能在报告/证据文件里对上；`review_debt check`
   若因历史 12 条记录返回 2，必须在 note 里如实说明，不能写成 0。
7. `conclusion=pass` 是否成立；`reviewer.independence_declared=true`；`at` 带时区；
   `brief` 不超过 600 字且没有宣称未验证的事实。

### B. 补审判定逻辑 `src/codist/review_debt.py`

逐项核对（与任务书 B 节一一对应）：

1. 对 `REVIEW-DEBT` 每个条目，若存在 `reviews/<id>.rev<rev>.review.json` 且是 `@2`：
   ① 绑定该 `(id,rev)` 注册快照字节（`arch/<id>.rev<n>.md`、`prd/...json`、`drawings/...json`）；
   ② `pins` == 该版本**注册事件**里的上游 pin（不是最新 pin）；
   ③ `coverage` 覆盖该版本注册事件的 scope；
   ④ 结论 ∈ `{pass, pass-with-notes}`。任一条不成立 → `E_REVIEW_DEBT_UNCONSUMED`（block）。
2. 没有 `@2` 记录：`reason` 至少有一个真实存在的 `reviews/…` 或 `dispatch/…` 证据路径，
   否则同码拒绝。
3. `status:"placeholder"` 必须指向合法 placeholder；`status:"reviewed"` 指向 placeholder
   视为不成立（但 successor 版本的真实评审记录仍可作为补偿证据）。
4. 补审判定是否真的被门消费：`review_checks.gates` 的 closure 通过 `legacy_debt_problems`
   取到 `retro_debt_problems`；`review_debt check` 默认 `retro=True`。
5. 是否为了变绿放宽判据：真实仓库仍有 12 条历史图纸记录被报出（绑工作稿/最新 pin/fail 结论），
   这些必须保留，不能被豁免；`tests/test_review_debt_retro.py` 覆盖 ①–⑥ 六条负例/正例。
6. 代码质量：读盘失败是否 fail-closed；`pins` 的 `kind` 字段是否被正确接受；是否重复了
   `review_schema` 的常量；是否有未登记的新事实来源。

## 输出格式（必须）

先给一句话结论（`pass` 或 `fail`），再给 findings 表：

| 级别 | 位置 | 问题 | 为什么（可核事实） | 建议改法 |
|---|---|---|---|---|

级别只用 `P0` / `P1` / `P2` / `P3`。**本轮目标是 0/0/0**：如果你认为必须改 ARCH 内容才能过，
请明确写「需要 ARCH rev20」；不要自己改文件。

最后单独一行逐字写计数：

```
计数：P0=<n> P1=<n> P2=<n> P3=<n>
```
