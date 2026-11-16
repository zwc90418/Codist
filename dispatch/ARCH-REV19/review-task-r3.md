# 只读自评审 r3：ARCH-0001 rev19 补审记录 + 补审进入点/出口一致性

你是独立评审者，只读。**不要跑测试套件**（会挂死），不要修改任何文件，不要相信被评者的自述；
所有事实以仓库里的文件、账本与已落盘命令输出为准。允许运行不写盘、不落账的只读命令；若 `py`
启动器不可用，就用直接读文件、解析 JSON 与复算哈希完成核对，并在结论里写明哪些命令没跑。

## 背景与范围收敛（督导 2026-11-16T23:23+08:00）

r1 已审过 ARCH rev19；r2 以及后续自评审修掉了补审消费器的若干缺口。督导已收窄边界：

1. **本轮必须 0 P0/P1/P2 的只有两件**：
   - `reviews/ARCH-0001.rev19.review.json` 记录本身；
   - **本次补审判定的进入点与出口之间的一致性**：`reviews/<id>.rev<n>.review.json` →
     `codist.review_debt.check` / `validate` → `review_checks.gates` 的 closure
     （`legacy_debt_problems` / `retro_debt_problems`）。
2. 若发现的是 `review_debt` **既有收口链里与本补审无关的形状错误传播**（例如旧条目字段形状、
   历史 schema 迁移、CLI 与收口门口径差异的其它分支），**不要作为阻塞本轮的 P2**：
   在报告里列为“应另派”，说明复现与为什么另派；督导会另开 P2 债。
3. 已修的具体边界缺口（请逐条复核是否真的修好）：
   - 补审记录 `input.pins` 含 `kind` 四字段时不被丢弃；且是**严格集合**（多一个错 pin 也拒）。
   - `artifact` 缺失/为 `null`/`rev` 写成字符串/缺 `id`/`kind` 非法时，形状错误必须从
     `review_debt.check` 传到 `review_checks.gates` 的 closure；空 `items=[]` 的覆盖错误也要传。
   - 注册事实读取用 `Ledger.verified_events()`（哈希链），不是只检查结构连续性的 `events()`。
   - 当前和**上一版**注册快照都必须核验注册绑定：ARCH 用 `arch_hash`、PRD 用 `prd_hash`、
     图纸用 `drawing_hash`/`json_hash`；被改写但仍可解析的快照不能当 scope 或差分基线。
   - 合法 `@1` 记录位于标准 `reviews/<id>.rev<n>.review.json` 时，走“无 @2 → 证据路径”分支，
     不能因为“存在非 @2 文件”而误拒。

## 被评对象

### A. `reviews/ARCH-0001.rev19.review.json`

核对：schema/type/mode/stage（机器轴 `arch/delta/已完工`）；artifact 绑定
`arch/ARCH-0001.rev19.md` 的 90022 字节 / `d1bcb6e4…`；pin = 注册事件里的 PRD rev33
（`133accf1…`）；coverage 的 REQ/AC/task 为空（pin-only）、anchors 是实际核过的 15 个
M7 worker 锚点；16 项 materials 哈希；exits 的命令/退出码（`arch check` 有
`arch-check-exit.out` transcript；`review_debt check` 如实填 2）；brief ≤600 字且未提前宣称
r3 通过；findings=[] 只针对 ARCH，不把工具缺口写成 ARCH finding。

### B. 补审判定

核对 `src/codist/review_debt.py` 与 `tests/test_review_debt_retro.py`：

1. `@2` 记录：①注册快照字节 ②注册事件 pin（不是最新 pin）③注册事件 scope
   （arch 组件差集 / prd REQ+AC 差集 / drawing task_ids+traces；pin-only 空 scope 合法）
   ④结论 ∈ {pass, pass-with-notes}；任一条不成立 → `E_REVIEW_DEBT_UNCONSUMED`（block）。
2. 无 `@2`：`reason` 至少一个真实存在的 `reviews/…` / `dispatch/…` 证据路径；合法 `@1` 不误拒。
3. `status:"placeholder"` 必须指向合法占位；`status:"reviewed"` 只拿占位不成立。
4. 出口：`review_debt.check` 默认 `retro=True`；`review_checks.gates` 的 closure 通过
   `legacy_debt_problems` → `retro_debt_problems` 消费 UNCONSUMED / UNKNOWN / 可认条目 SHAPE /
   空清单 COVERAGE；上述阻塞不能在收口链被过滤掉。
5. 真实仓库的 12 条 2026-11-16 历史图纸记录仍必须被报出（不能为了变绿豁免）；
   本次 ARCH rev19 记录本身必须不在这些条目里。

## 输出格式

先给一句话结论（`pass` 或 `fail`），再给 findings 表：

| 级别 | 位置 | 问题 | 为什么（可核事实） | 建议改法 |
|---|---|---|---|---|

级别只用 `P0` / `P1` / `P2` / `P3`。**本轮目标 0/0/0**；若必须改 ARCH 内容，明确写「需要
ARCH rev20」。最后一行逐字写：

```
计数：P0=<n> P1=<n> P2=<n> P3=<n>
```
