# DRW-0048/T01 run3 只读评审（gpt-6.2-astra）

你是独立只读评审。对象：`DRW-0048` **rev2** / T01（REQ-201 / AC-227，含 REQ-184 最窄接缝），run3 收尾草稿。
**不跑测试套件、不改任何文件、不写 Git**；只读代码与证据，输出 P0/P1/P2/P3 计数与逐条 finding。

## 事实

- 图纸：`drawings/DRW-0048.md`（rev2）T01 机器块；`D-04`（`L583` 起）、`W-10`（`L380` 起）、`C-02`（`L688` 起）、`reason`（`L646`）。
- 写集（T01 rev2 声明，四文件）：`src/codist/grant.py`（新建）、`src/codist/ledger_shapes.py`（修改）、`src/codist/arch_ratchet.py`（修改，run3 经 handover 自 DRW-0010 纳入）、`tests/test_m10_grant.py`（新建）。
- run3 草稿：`dispatch/DRW-0048/T01/draft.md`（`STATUS: draft`，无 `report.md`）。
- 证据：`dispatch/DRW-0048/T01/run/run3-*.out`；写集 `run3-11-write-set.out`。
- run1 评审结论：`dispatch/DRW-0048/T01/astra-r1.md`（fail，P0=0 / P1=4 / P2=3）。
- 督导实测（本轮直跑，非 worker 转述）：`tests.test_m10_grant` **10/10**、`tests.test_event_payload_shapes` **18/18**、`tests.test_arch_ratchet_anchor` **19/19**，均退出 0。

## 先判三件事

1. **C-02 是否真绿**：`tests/test_m10_grant.py:142`/`:151` 的 `arch_ratchet.allocation_valid(events, allocation, now)` 是否真的走生产读侧（不是测试内复制判定、不是只比 `list` 文案）？撤销前后两次判定是否针对**同一笔**分配、撤销是否经 `grant.revoke` 写真实 `grant.revoked`？
2. **REQ-184 接缝是否越界或造事实**：`allocation_valid` 有无新增 `ratchet.allocated` 事件、改 `ledger_core` 事件类型、改历史基线/棘轮快照？`D-04` 只读接缝的边界是否被守住？
3. **`_active_grant` 的改动是否过宽**：run3 把对象校验从固定 `ARCH_ID` 改成 `{"kind": identity["kind"], "id": identity["id"], "rev": identity["revision"]}`（`src/codist/arch_ratchet.py:151` 附近），即不再钉 ARCH-0001。请判这是否削弱了旧门授权范围（例如绑定到任意对象的 headroom 授权也能通过 `allocation_valid`），是否构成 P1，以及最小正确修法。

## 其余必读

- `src/codist/arch_ratchet.py`：`_revokes_grant`（十进制 `grant_id` 只认绑定 seq、非十进制保留 `grant.recorded#seq` 与 `cause_seq`）、`_active_grant`、`allocation_valid`（缺字段/非法 seq/非 `ratchet_headroom@1`/到期/撤销均返回 `False`，不抛异常）、`_authorize` 行为未变。
- `src/codist/grant.py`：run2 修的旧授权串唯一命中/歧义、`E_FIELD_OUT_OF_RANGE`、冲突 fix `--actor-id`、十进制新格式不回退。
- `tests/test_m10_grant.py`：C-01…C-08 与 AC-227 c1–c6 的对应；W-10 负例是否同时证明「撤销后 False」与「旧门 `_authorize` 抛 `E_ARCH_RATCHET_GROWTH`」；`test_allocation_invalid_after_legacy_revoke` 的旧引用兼容是否只读。
- `draft.md` 的写集声明与「未做」（完整 REQ-184 分配写侧、`supervisor_queue`/`supervisor_judge` 撤销消费不在写集）是否与实测一致；是否仍有假绿、漏断言、过强/过弱断言。

## 输出格式

```
P0: n
P1: n
P2: n
P3: n

## 三件事裁定
1. C-02 真绿？
2. REQ-184 接缝越界？
3. _active_grant 过宽？

## Findings
- [P?] `file:line` — 问题、证据、建议修法
...

## 结论
pass / fail
```

P0=不可复现/假绿；P1=真缺陷或验收不成立；P2=漂移/缺证据；P3=文字。只读，不跑套件。
