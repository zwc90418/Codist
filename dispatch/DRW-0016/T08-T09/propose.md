# DRW-0016 / T08 + T09 提案：里程碑计划的不可变正文摘要（schema 变更）

状态：**待督导/operator 裁决**。本轮不实施，也不在 T08/T09 的可写文件面内。

## 1. 要解决什么

T09 的 `review_checks#bind_inputs` 要求“被评制品内容从注册事实复核，评审后改制品即
stale”。PRD / ARCH / 图纸都已闭合（内容哈希 + 账本事件 + 快照字节三处交叉核对）；
**里程碑计划还差一层**：

- 计划是单文件 `docs/plan.milestones.json`，没有 `.rev<n>` 产物；
- `milestones.confirmed` 的 payload 只有 `prd{id,rev,hash}`、`arch`、`milestone_count`、
  `requirement_count` 与 `scale_hint`，**没有计划正文摘要**；
- 于是 `review_store._milestone_content_hash` 只能核到“prd/arch pin + 两个计数”，
  保持计数不变、只改某个里程碑的 `after`/`to_state` 或把一条 `requirement_milestone`
  改挂到另一个里程碑，再重绑报告的字节哈希，仍能通过绑定。

r7 自评审把它列为唯一未关闭的 P1，并明确“这属于合同变更阻塞，不应在本轮直接改代码”。

## 2. 提案（最小变更）

给 `milestones.confirmed` 的 payload 增加一个可选键：

```json
"plan_digest": "<sha256(canonical_bytes(plan_document(block)))>"
```

- 生产者：`milestones.py` 的 confirm 路径写入（与 `plan.milestones.json` 的 canonical
  JSON 同源；文件本身是 pretty-print，不参与摘要）；
- 形状表：`ledger_shapes.py` 的 `milestones.confirmed` optional 加 `plan_digest=str`；
- 深校验：`ledger_core.py` 的 `_validate_plan_payload` 校验 64 位小写十六进制；
- 消费：`review_store._milestone_content_hash` 在有 `plan_digest` 时要求
  `sha256(canonical_bytes(plan)) == plan_digest`；历史事件（无该键）沿用 pin+计数
  的只读兼容，**不追溯判红**（REQ-37 的口径）；
- 不新增事件类型、不新增拒绝码、不改 CLI 子命令面。

## 3. 验收（实施时）

- 配对用例：合法计划绑定 `ok=True`；保持 prd/arch pin 与两个计数不变、只改正文
  （`after` / `to_state` / 一条 `requirement_milestone` 的归属），重绑报告字节哈希后
  仍判 `E_REVIEW_RECORD_STALE`；
- 历史事件（无 `plan_digest`）仍可 `check` / 绑定（只读兼容），但不因新键被回溯判红；
- `drawing check` / `prd check` / 账本全量 `verify` / 全量 `unittest` 保持绿。

## 4. 为什么不在本轮做

- 本任务硬规矩只允许写 `review_model.py` / `review_store.py` / `review_checks.py` /
  `review_schema.py` / `review.py` / 测试 / `dispatch/DRW-0016/T08*/`、`T09/`；
  `ledger_shapes.py`、`ledger_core.py`、`milestones.py` 都在允许面之外。
- 账本事件形状是跨任务合同（`tests/test_event_payload_shapes.py` 锁死），改动会影响
  真实账本的历史兼容与 `milestones.confirm` 的写路径，必须由督导/operator 决定
  归属任务（T10+ 或新图）。

## 5. 本轮已做到的边界（不声称已关闭）

- PRD / ARCH / 图纸：字节哈希 + 内容哈希 + 账本事件三处交叉核对，改内容后重绑会被拒
  （`ReviewInput.test_c1/c2`）。
- 里程碑：prd/arch pin + `milestone_count` / `requirement_count` 对账；等量正文修改
  仍无法由账本独立复核——这一层就是本提案要补的。
