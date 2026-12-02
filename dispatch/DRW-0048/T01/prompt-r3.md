# DRW-0048/T01 run3：REQ-184 最窄接缝（rev2 扩权）

你是本仓施工 worker（codex，`gpt-6.2-sol`，effort high，`-s workspace-write`）。本班职责：在 **DRW-0048 rev2** 的 T01 写集内，补 REQ-184 最窄接缝，让 C-02 走**真实** `arch_ratchet.allocation_valid` 读侧；不伪造、不新增事件类型。

## 事实（开工先复核）

- 图纸已升 **rev2**（`drawings/DRW-0048.md`，`drawing.validated` 已注册；T01 `task.activated` rev2 + `drawing.activated` rev2 已落账）。rev2 新增：
  - 模块 `arch_ratchet`（service，`src/codist/arch_ratchet.py`）归 T01；handover 自 DRW-0010。
  - T01 交付 D-04：`src/codist/arch_ratchet.py` 的 `allocation_valid(events, allocation, now)`。
  - wiring W-10：`EP-01 → arch_ratchet#allocation_valid`，负例 `test_allocation_invalid_after_revoke`。
- run1/astra-r1：`fail`，P0=0 / P1=4 / P2=3；C-02 是真依赖阻塞。run2 正在修写集内 P1/P2（旧授权串、C-04 拒绝码、冲突 fix、筛选反例）。
- 本 run3 的写集：`src/codist/grant.py`、`src/codist/ledger_shapes.py`（仅必要时）、`tests/test_m10_grant.py`、**`src/codist/arch_ratchet.py`**。
- 不得碰 `src/codist/supervisor_queue.py`、`src/codist/supervisor_judge.py`（消费者另裁）、`drawings/`、`ledger/`、`prd/`、`arch/`、`reviews/`、`.git`。

## 要做的事

1. **开工门禁**：
   ```bat
   set PYTHONPATH=src
   python -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
   ```
   退出 0 才动代码。
2. **`src/codist/arch_ratchet.py`**：
   - 修 `_active_grant`：除了 `grant.recorded#<seq>` 与 `cause_seq`，还要把 `revoke.payload.grant_id == str(event["seq"])`（十进制 seq）视为有效撤销引用；旧路径仍只读兼容。
   - 新增 **真实生产读侧** `allocation_valid(events, allocation, now) -> bool`：
     - `allocation` 至少含 `grant_seq`（int 或十进制 str）、`file`、`from`、`to`、可选 `task`。
     - 按 `grant_seq` 找到 `grant.recorded`；要求 `scope.kind == "ratchet_headroom@1"`、`now < expires_at`、且未被撤销（十进制 `grant_id`、旧 `grant.recorded#seq`、`cause_seq` 三路都认）。
     - 授权有效则返回 `True`，过期/撤销/找不到/非 headroom 返回 `False`；不抛异常（W-10 负例断言 False）。
     - 不新增 `ratchet.allocated` 事件、不改 `ledger_core` 事件类型、不改历史基线/棘轮快照。
3. **`tests/test_m10_grant.py` 的 C-02 重写为真读侧**：
   - 先 record 一笔 `scope.kind=ratchet_headroom@1` 的 `grant.recorded`（绑定 ARCH rev 或测试对象），构造一笔绑定该 grant seq 的 allocation。
   - 撤销前 `arch_ratchet.allocation_valid(events, allocation, now)` **True**；用十进制 `grant_id` 撤销后同一 allocation **False**。
   - 新增 `Grant.test_allocation_invalid_after_revoke`（W-10 负例）：撤销后 False，且旧门 `arch_ratchet._authorize` 也抛 `E_ARCH_RATCHET_GROWTH`（证明消费者修复，不是只测 list）。
   - 保留 C-06 的旧授权串唯一命中/歧义两例；不得把十进制新格式回退成旧解析。
4. **run2 已修的 P1/P2 不要回退**：旧授权串 `capability_ref` 兼容、C-04 的 `E_FIELD_OUT_OF_RANGE`、冲突 fix 的 `--actor-id`、目标筛选独立反例。先读 `draft.md` 与当前树确认。
5. **收工写集核对**：
   ```bat
   git status --porcelain -- src/codist/grant.py src/codist/ledger_shapes.py src/codist/arch_ratchet.py tests/test_m10_grant.py
   ```
   只允许这四个路径（全仓已有其它未提交项，不许清理/覆盖）。

## 证据（全部要跑，退出码写进 draft.md）

```bat
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_expiry_listed_and_allocation_invalid -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_allocation_invalid_after_revoke -v
python -X utf8 -m unittest tests.test_m10_grant -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_revoke_targets_recorded_grant_id -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_capability_ref_required -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_duplicate_grant_conflict -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_record_list_revoke -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_non_supervisor_rejected_and_list_is_readonly -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_ledger_rejects_unknown_scope_kind -v
python -X utf8 -m unittest tests.test_event_payload_shapes -v
```

预期 `tests.test_m10_grant` 全绿（含 C-02/C-07）；若 C-02 仍红，写 `blocked.md` 说清缺哪条，不要用夹具报绿。

## 回执

更新 `dispatch/DRW-0048/T01/draft.md`（首行 `STATUS: draft`），evidence 表更新退出码/输出文件，并新增「run3 补的 REQ-184 接缝」一节：`allocation_valid` 的行号、C-02 的前后两次判定、W-10 负例、`_active_grant` 的十进制识别。**不写 `report.md`**——等督导起 astra-r2 复核后再决定。
