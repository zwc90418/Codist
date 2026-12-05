# 独立调查：v2 冲击锥把 M10A 首图派工锁死，怎么合法解锁（gpt-6.2-astra）

你是**独立调查 worker**。本班职责：判定 M10A 首图派工被 `E_IMPACT_HOLD` / `E_ALIGNMENT_REQUIRED` 锁死的**根因与合法解锁路径**。**只读**：不改任何文件、不写 Git、不跑整套测试（可读代码/账本/测试，可跑只读查询）。
输出写到 `dispatch/M10/investigation-impact-r1.md`。

## 现场

- 常驻督导启动后第一个 tick 就被挡住，退出码 0 并落唤醒包 `run/supervisor/wake_packet.json`：
  `trigger=E_SUPERVISOR_WAKE_INVALID`、`stage=dispatch`、`reason=conflict: 派工被影响面 hold 挡住：E_IMPACT_HOLD /dispatch_request: 这些模块受影响：['drawing']（本图引用了它们）；E_ALIGNMENT_REQUIRED /dispatch_request: 目标引用了待对齐模块 ['closure','doctor','drawing','flow_model','ledger_shapes','worker']`。
- 目标：`DRW-0048/T01`，图纸 rev3，**已钉在当前 (PRD rev51, ARCH rev52) 对上**（我已实测 `alignment.pinned_at_head(reg_doc, pair) is True`）。
- 当前影响面记录：`arch/impacts/PRD-0001.rev51__ARCH-0001.rev52.json`，`schema=codist/impact@2`、`cone.status=complete`、`pair` = (PRD-0001 rev51, ARCH-0001 rev52)、`level=minor`，`channels` 里 ① 可用、②③④ 不可用。
- 锥：first_order = DRW-0001/0002/0021 + 5 个任务 + REQ-02/142/187/20 + AC-167/178/213 + 14 模块；second_order = 33 张图 + 24 个任务。`alignment.pending()` 实测**剩余 36 张图待对齐**，`pending.modules` 里含 `closure/doctor/drawing/flow_model/ledger_shapes/worker`。
- 我已用只读探针（`dispatch/M10/probe-*.py`）确认：同一份输入下
  `alignment.dispatch_conflicts(pend, drawing_id="DRW-0048", task="T01", modules=<本图 6 模块>, pin_block=已注册 rev3 文档, head_pair=pair)` = **`[]`**；
  但只要不传 `pin_block`，就返回 `['目标引用了待对齐模块 [...]']`。
- 生产调用链：`src/codist/dispatch.py:487 impact_gate()` → `arch_impact.check_hold(root,"dispatch_request", drawing_id=…, task=…, modules=…, now=…)`，**不传 `block=`**；而 `src/codist/arch_impact.py:1342` 只在 `record.get("schema") == SCHEMA`（`SCHEMA = "codist/impact@1"`，见 `arch_impact.py:44`）时把已注册图纸塞进 `pinned_docs[drawing_id]`。当前记录是 `impact@2`，因此 `pin_block` 为 `None` → `pinned_at_head` 永不成立 → 即使本图已钉在头部也照样被模块交集挡住。
- 既有测试 `tests/test_alignment_flow.py:866 test_dispatch_request_allowed_only_for_pinned_head` 是显式传 `block=`/`pinned=` 走的，因此覆盖不到上面这条「生产入口不传 block」的路径。

## 必须回答（逐条给结论 + 证据 file:line / seq）

### Q1 这是不是 bug
`arch_impact.py:1342` 的 `record.get("schema") == SCHEMA`（只认 impact@1）在 impact@2 生效后，是否使「派工请求」路径无法利用 `pinned_at_head`？请给：该行的引入时间（`git log -S` / `git blame` 只读）、v2 落地时的测试与设计要求（`reqdiscuss/codist/` 或 `docs/` 里影响面/对齐流的设计段、REQ-98/REQ-155/AC-181 相关）、以及「本图已钉头部就应放行常规 build」这条语义是否被明文要求。

### Q2 历史上 v2 锥下是怎么派工的
在 `ledger/current.jsonl` 里找**在 v2 记录生效之后**仍然通过影响面门的 `dispatch.requested`（给 seq、target、当时生效的 impact 记录 pair）。对至少一个样本，用当时的事件流复算 `point_verdict("dispatch_request", …)`，判定它当时是从哪条分支被放行的（`block=` 显式传入？grant？channel ②/③？`pending` 为空？`drawing_closed`？`reason=align`？）。**如果找不到任何样本**，明确说「v2 锥下从未有常规 build 派工成功」，并检查这是不是「v2 之后 M10 才开始用它」的结果。

### Q3 合法解锁路径（给出推荐 + 代价 + 风险）
逐条判可行性与代价：
- (a) 修 `arch_impact.py:1342`（或 `dispatch.impact_gate` 显式传 `block=`），让 v2 也能用 `pinned_at_head`；补一条走生产入口（不传 block）的回归测试。
- (b) 给锥内 36 张图逐张补 `kind: align` 任务并受理（`pending()` 的清零条件），评估工作量与是否真的必要。
- (c) 用 `impact-grant@1`（通道④）放行本任务：确认它是否只消 `E_IMPACT_HOLD`、**不消** `E_ALIGNMENT_REQUIRED`（我在 `alignment_gate` 里读到 `pol` 与 grant 无关），如果有反例请指出。
- (d) 重新登记 impact@2（新 revision）把 affected 收窄：有没有合法机制（`arch_impact` 的写入口/校验），会不会被判定为伪造影响面。
- 其它你认为合法且代价更低的路径。

### Q4 如果必须改代码，谁来改、怎么注册
- `src/codist/arch_impact.py`（或 `src/codist/dispatch.py`）当前归哪张图/哪个任务（`drawings/*.md` 的 modules 声明、`drawings/REGISTRY.json`、账本里最近的 `task.accepted`）。
- 该图如果在锥内，`drawing amend --reason repair` 会被 `check_drawing_policy` 挡住（「锥内图纸的新版本只能经 --reason align 注册」）；请判**新增 repair 任务**该怎么合法落：`--reason align` 加 repair 任务算不算「夹带普通任务增删改」？是否只能走新图 + handover？handover 是否也受锥限制？
- 给出**可执行的最小步骤序列**（命令级，含 `--reason`、写集、必须新增的回归测试、验收命令）。

### Q5 结论
≤6 条、每条可直接执行的决定；明确哪一条属于「必须操作员批准」（例如缩小影响面、豁免 align），其余由督导代决。

## 输出格式

```
## 结论（≤5 行）

## Q1 是不是 bug
判定 + 证据

## Q2 历史样本
表格（seq / target / 放行分支）或「无样本」

## Q3 解锁路径
| 路径 | 可行 | 代价 | 风险 | 依据 |

## Q4 归属与注册
判定 + 命令级步骤

## Q5 决定清单
1. ...
```

只引用你实际读到的 `file:line` 与账本 seq；不确定写「不确定」并说明缺什么证据。不要编。
