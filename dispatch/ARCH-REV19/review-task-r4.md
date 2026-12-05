# 只读复核 r4：改后的补审判定 + 12 条历史记录的消费结果

你是独立评审者，只读。**不要跑测试套件**（会挂死），不要修改任何文件，不要相信被评者的自述；
所有事实以仓库里的文件、账本与已落盘命令输出为准。允许运行不写盘、不落账的只读命令；若 `py`
启动器不可用，就用直接读文件、解析 JSON 与复算哈希完成核对，并在结论里写明哪些命令没跑。

## 督导裁决（2026-11-17T00:00+08:00，优先于旧任务书）

补审记录证明的是「这一版**真的被评审过**」，不是「这一版通过了」：

1. `conclusion` 三值 `pass` / `pass-with-notes` / `fail` **都算已评审**；11 张历史图的 fail
   是真实结论，不能因此拒绝消费债务条目。
2. `pins`：**每个 pin** 都指向一个真实注册过的上游版本，且 `hash` 与该版本注册事件一致；
   **不再要求**等于该制品自己注册时的 pin（补审是现在做的，评审者看的是现在的 PRD/ARCH）。
3. 字节绑定：drawing 绑 `drawings/<id>.md` 工作稿字节（只要其机器块 `drawing_hash` 与注册事件
   一致）；arch 绑 `arch/<id>.rev<n>.md`；prd 绑 `prd/<id>.rev<n>.json`。
4. `coverage` 仍覆盖该版本注册事件的 scope：drawing = 全部 traces 的 REQ/AC + task_ids；
   arch = 组件并集（pin-only 无组件变更 → 空集合法）；prd = 全部 REQ/AC。
5. `review_debt check` 必须 **exit 0**，`outstanding` 不再有那 12 条；`REVIEW-DEBT` 25 条一条不删。
6. `ARCH-REV19-P2-01` 已按授权修复并关闭：`retro_debt_problems` / `legacy_debt_problems`
   把所有 SHAPE / COVERAGE / UNKNOWN / UNCONSUMED 传到 closure，不再过滤（仅保留“裸 owner/due
   占位表”这一既有历史兼容边界，见源码注释）。

## 本轮只核对

### A. 12 条历史记录（0 基索引）

`/items/2,3,4,5,11,12,13,14,16,20,23,24`：`DRW-0001 rev28`、`DRW-0002 rev25`、`DRW-0003 rev16`、
`DRW-0004 rev5`、`DRW-0011 rev1`、`DRW-0012 rev1`、`DRW-0013 rev1`、`DRW-0014 rev1`、
`DRW-0015 rev2`、`DRW-0018 rev3`、`DRW-0020 rev1`、`DRW-0021 rev1`。

逐条核对：
- `artifact.sha256` 等于 `drawings/<id>.md` 的字节 sha256；
- 该工作稿机器块的 `drawing_hash` 等于对应 `drawing.validated` 注册事件；
- 每个 pin 的 `(kind,id,rev)` 在已验证账本里有注册事件，且 `hash` 等于该事件内容哈希；
- `coverage` 覆盖注册事件的 task_ids 与全部 traces 的 REQ/AC；
- `conclusion` 是三个合法值之一（fail 也通过）；
- `review_debt.check(ROOT)` 为 `[]`、`outstanding(ROOT)` 为 `[]`、`review_debt check` exit 0；
- `REVIEW-DEBT.json` 仍是 25 条，未删条目。

### B. `ARCH-REV19-P2-01` 的修复

- `retro_debt_problems` / `legacy_debt_problems` 是否真的把所有 SHAPE/COVERAGE 传给
  `review_checks.gates` 的 closure（顶层 `/schema`、artifact 缺失/null/非对象、rev 字符串、
  非空 items 的 COVERAGE）；`tests/test_review_debt_retro.py` 是否有对应负例；
- `reviews/P2-DEBT.json` 的该条是否 `closed`，summary 是否写清修法与证据；没有删/关其它条目。

### C. `reviews/ARCH-0001.rev19.review.json` 记录本身

仍是 `codist/review@2` / arch / delta / 已完工；快照 90022 字节 / `d1bcb6e4…`；
pin = 注册事件 PRD rev33；coverage 的 REQ/AC/task 为空、anchors 15 个；materials 与 exits 真实。
注意：记录里的 `review_debt check` 退出码现在是 **0**（旧记录里曾写 2）；如果没更新，请指出。

## 输出格式

先给一句话结论（`pass` / `fail`），再给 findings 表：

| 级别 | 位置 | 问题 | 为什么（可核事实） | 建议改法 |
|---|---|---|---|---|

级别只用 `P0` / `P1` / `P2` / `P3`。本轮目标 **0/0/0**；若必须改 ARCH 内容，明确写「需要 ARCH rev20」。
最后一行逐字写：

```
计数：P0=<n> P1=<n> P2=<n> P3=<n>
```
