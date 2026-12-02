# DRW-0048/T01 run2：只修 astra-r1 的写集内 P1/P2

你是本仓施工 worker（codex，`gpt-6.2-sol`，effort high，`-s workspace-write`）。本班职责：在 **T01 写集内**修 `astra-r1.md` 的 P1/P2；**不碰 C-02 / REQ-184 / supervisor_queue / supervisor_judge**，不让 C-02/C-07 变绿。

## 上下文

- run1 草稿：`dispatch/DRW-0048/T01/draft.md`（`STATUS: draft`）。
- 评审：`dispatch/DRW-0048/T01/astra-r1.md`，结论 **fail**，P0=0 / P1=4 / P2=3。
- 写集：只 `src/codist/grant.py`、`src/codist/ledger_shapes.py`（仅在必要时）、`tests/test_m10_grant.py`。
- **C-02 与 C-07 保持红**：C-02 依赖尚未实现的 REQ-184 未结算分配读侧，已由督导升级裁决；本轮的 `tests.test_m10_grant` 仍会是 7/8（C-02 红）。不要用夹具/探针把它报绿，不要写 `report.md`。

## 本轮必须修的

1. **P1（`src/codist/grant.py:52`，旧授权串兼容漏读法）**：无精确引用、无 `cause_seq` 时，旧消费者也会把授权串放在 `capability_ref`。旧格式分支应在 `grant_id` 与 `capability_ref` 两个字段里找旧 `authorization`，**唯一命中才撤**；歧义/多命中拒绝并给可执行 fix；十进制新格式（`grant_id` 是目标 `grant.recorded` 的 seq 十进制串）不得回退到旧解析。补两例：唯一命中、歧义。
2. **P1（`tests/test_m10_grant.py:151`，C-04 拒绝码）**：`drawings/DRW-0048.md` 的 W-01 指定 `E_FIELD_OUT_OF_RANGE`，当前入口抛 `E_CAPABILITY`。让 `grant record/revoke` 在缺/非法 `operator@…` capability_ref 时以 `E_FIELD_OUT_OF_RANGE` 拒绝（账本零新增），测试逐项断言 `exception.code`；不要放宽 `ledger_store` 的角色校验。
3. **P2（`src/codist/grant.py:151`，冲突 fix 缺必填参数）**：冲突提示里的撤销命令要能直接执行，补 `--actor-id` 及实际必填参数；测试按提示经 CLI 执行一次，断言冲突消失（不要只查子串后绕 CLI）。
4. **P2（`tests/test_m10_grant.py:110`，目标筛选缺独立反例）**：加同 kind、同为 active、但对象或 revision 不同的干扰记录；分别证明 `object_id` / `revision` 过滤真的生效。

## 明确不做

- 不改 C-02 的判据，不新增/伪造 `ratchet.allocated`，不改 `arch_ratchet.py`、`supervisor_queue.py`、`supervisor_judge.py`（P1 #1/#3 由督导另裁决）。
- 不改图纸、账本、PRD、ARCH、评审、队列；不 Git。
- 不跑全量套件；不写 `report.md`；不建宿主 Goal。

## 证据（全部要跑，退出码写进 draft.md）

在仓库根、`PYTHONPATH=src` 下：

```bat
python -X utf8 -m unittest tests.test_m10_grant -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_expiry_listed_and_allocation_invalid -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_revoke_targets_recorded_grant_id -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_capability_ref_required -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_duplicate_grant_conflict -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_record_list_revoke -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_non_supervisor_rejected_and_list_is_readonly -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_ledger_rejects_unknown_scope_kind -v
python -X utf8 -m unittest tests.test_event_payload_shapes -v
git status --porcelain -- src/codist/grant.py src/codist/ledger_shapes.py tests/test_m10_grant.py
```

`tests.test_m10_grant` 预期仍 7/8（C-02 红）；如果 C-02 变绿，说明你改了判据或伪造了读侧，必须回退并说明。

## 回执

更新 `dispatch/DRW-0048/T01/draft.md`（仍首行 `STATUS: draft`），在 evidence 表里更新每条命令的退出码与输出文件，并新增一节「run2 修的 astra findings」逐条对应 P1/P2 编号；明确 C-02/C-07 仍红、P1 #1/#3 未动。不要创建 `report.md`。
