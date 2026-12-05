# RUN6 收据（DRW-0001 rev4）

## 1. 逐条证据

| 命令（在 `E:\codist_run6` 下） | 退出码 | 摘要 |
|---|---|---|
| `codist drawing check drawings/DRW-0001.md --stage list`（rev1 首轮） | 2 | E_CHECKLIST_DANGLING / E_TRACE_REQ_UNCOVERED / E_TRACE_AC_UNCOVERED / E_WIRING_DANGLING / E_CONSUME_OUTSIDE_DEPENDENCY / E_AC_UNREACHABLE；原始完整输出未留存 |
| 同上（rev1 修正后） | 0 | pass |
| `codist drawing check drawings/DRW-0001.md`（rev1） | 0 | 写入 seq5 与 `drawings/DRW-0001.rev1.json`，hash `950e218e...` |
| `--stage list`（rev2 草稿） | 0 | 仅 `W_ORDER_DECLARED_ONLY`（T03→T02），补 consumes 后消失 |
| `--stage list`（rev2） | 0 | pass |
| full（rev2） | 0 | seq6，hash `72359853...` |
| `--stage list`（rev3 草稿） | 2 | `E_DECISION_REOPENED`（DEC-02 decision 被改写）；恢复原 decision 后重跑 |
| `--stage list`（rev3） | 0 | pass |
| full（rev3） | 0 | seq7，hash `e2956ce9...` |
| `--stage list`（rev4） | 0 | pass |
| full（rev4） | 0 | seq8，hash `6306d928...` |
| `codist next` | 0 | 阶段 `dispatch`，建议派工 DRW-0001/T01 |
| `codist ledger verify --full` | 0 | 无输出 |

- 门禁调用 11 次（10 次有补录行 + 1 次仅错误码注释），非零 2；辅助调用 2 次，均 0。
- 补录行都带 `appended-by-worker` / `not an invocation` 标识；插件入口不写 `run/gates.log`，时间戳是出图后补录，不等于工具自写。

## 2. 注册事实

- `drawings/REGISTRY.json`：DRW-0001 rev1 `950e218e...`、rev2 `72359853...`、rev3 `e2956ce9...`、rev4 `6306d928...`；当前 rev4。
- `ledger/HEAD.json`：`last_seq=8`；seq5–seq8 是四次 `drawing.validated`。
- 产物：`drawings/DRW-0001.rev1.json` … `rev4.json` 均存在；rev1 字节未改。
- 评审占位：`reviews/DRW-0001.rev1..rev4.placeholder.json`，各自 hash 与同版机器块匹配；它们是债务，不是评审通过。
- 干跑记录：`dispatch/DRW-0001/dry-run.md` 绑定 rev4 前 8 位 `6306d928`；它是作者自检，不是独立干跑。

## 3. 计数

- 范围：10 REQ（REQ-01..09、REQ-101）/ 13 AC（AC-01..09、AC-101、AC-106..108）/ 26 case。
- 图：7 tasks / 30 steps / 25 deliverables；entry=T01；唯一 integration=T07；schema=`codist/drawing@7`。
- 13 条 AC 各有且仅有一个任务认领（T01 AC-09；T02 AC-02/04/106；T03 AC-03；T04 AC-01；T05 AC-05/07/101/107；T06 AC-06/108；T07 AC-08）。

## 3.1 自评审（只读，作者发起）

| 轮次 | 结论计数 | 处置 |
|---|---|---|
| r1 | P0/P1/P2/P3 = 0/6/6/4 | 修可修项并升 rev2；red 合同缺口登记 |
| r2 | 0/5/7/3 | 收窄 do/expect、同步正文表、给 wiring 负例标注目标边并升 rev3 |
| r3 | 0/3/7/0 | 修 W-05/W-11 文案并升 rev4；剩余 3 条 P1 为 @7/skill 合同缺口 |

P3 记录：数量一致（7/30/13/26/25）、13 条 AC 认领唯一、“produces/infrastructure 二选一”与 created 覆盖两条规则本身在 skill 里没有漏写（问题在表达与 schema 限制）。

## 4. 改动清单

**手工写的（本轮）**

- `E:\codist_run6\drawings\DRW-0001.md`：唯一图纸产物，rev1→rev4。
- `E:\codist_run6\run\gates.log`：追加 10 条门禁补录行 + 1 条 rev1 失败注释 + 2 条辅助调用行（共 13 条 run6 行）；未改写旧行。
- `E:\codist_run6\docs\progress.md`：末尾 run6 阶段 4 记录。
- `E:\codist_run6\reviews\DRW-0001.rev1.placeholder.json` … `rev4.placeholder.json`：评审债务占位。
- `E:\codist_run6\dispatch\DRW-0001\dry-run.md`：作者只读核对记录（原文件是上一轮旧稿，已改写成 rev4 版本；此项超出派工给的“只应是”清单，理由：不更新会用旧 hash 的干跑记录冒充本稿）。

**工具写的（非手写）**

- `E:\codist_run6\drawings\DRW-0001.rev1.json` … `rev4.json`
- `E:\codist_run6\drawings\REGISTRY.json`
- `E:\codist_run6\ledger\current.jsonl`、`E:\codist_run6\ledger\HEAD.json`

**删除的临时物（非交付物）**

- `E:\codist_run6\docs\tmp-*.py`、`docs\tmp-*.txt`（一次性生成/评审提示脚本）。
- `E:\codist_run6\tool\src\codist\__pycache__`（裸 `py -3` 探针生成的字节码；删除后工具树恢复原状，未改 `tool\src` 源码、skill 或码表）。

## 5. 未能证明的事项

- 未创建 `src/`、`tests/`；30 个步骤一条都没有执行，green 只是计划收据，不声称测试通过。
- 无 operator 亲签、无独立无上下文干跑、无正式 `review.json`；`codex-r1/r2/r3` 是作者发起的只读文本评审，不是图纸终审。
- rev1 首轮 list 的原始 stdout 没有留存，只保留错误码注释；首轮失败条数无法逐条复算。
- `run/gates.log` 的 run6 调用行是出图后补录（插件入口无写手），不能当作自动审计流水。
- 剩余 2 条图纸侧 P1 未修：@7 red 必须点名并走到真实边，无法表达“测试先失败”的 red；wiring 负例只靠命令文本，无法静态证明触达内部边。另有 1 条 skill 侧 P1：skill 称 full 执行证据命令，冻结代码 `drawing.py` 不执行。
