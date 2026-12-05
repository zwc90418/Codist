# DRW-0048/T01 run4：修 astra-r2 的 4 条 P1（只读接缝的授权判定）

你是本仓施工 worker（codex，`gpt-6.2-sol`，effort high，`-s workspace-write`）。本班职责：在 **DRW-0048 rev2** 的 T01 写集内，修掉 astra-r2 的 4 条 P1 和 1 条 P3。**不要**改图纸、账本、评审、PRD、ARCH、计划、队列、Git。

## 事实（开工先复核）

- 评审：`dispatch/DRW-0048/T01/astra-r2.md`（**fail**，P0=0 / P1=4 / P2=1 / P3=1）。**先整篇读完**，它是本轮的验收清单。
- 草稿：`dispatch/DRW-0048/T01/draft.md`（`STATUS: draft`，run3 收尾）。
- 当前实测（督导直跑）：`tests.test_m10_grant` 10/10、`tests.test_event_payload_shapes` 18/18、`tests.test_arch_ratchet_anchor` 19/19。
- 环境：本机 `python` 是 WindowsApps 别名（退出 9009），**必须用 `py -X utf8`**，并设 `PYTHONPATH=src`。
- 写集（只许这四文件 + 本任务 `draft.md`/`run/`）：`src/codist/grant.py`、`src/codist/ledger_shapes.py`（只必要时）、`src/codist/arch_ratchet.py`、`tests/test_m10_grant.py`。**不得碰 `src/codist/supervisor_queue.py`、`src/codist/supervisor_judge.py`。**

## 要修的 4 条 P1

### P1-1 `src/codist/arch_ratchet.py:155` —— 非架构对象授权能通过分配门

astra 证据：`tests/test_m10_grant.py:180` 沿用 `_record` 默认的 `prd / PRD-0001`，`:182` 还把「对 PRD 对象的 headroom 授权有效」断言成绿。

要做的：
- `_active_grant` 的对象校验**恢复成原来的固定约束**：`{"kind": "arch", "id": ARCH_ID, "rev": identity["revision"]}`（即钉 `arch` + `ARCH_ID`，rev 用 payload 内的 revision 自洽）。撤销识别（`_revokes_grant`）保留。
- `allocation_valid` 因此对 `prd / PRD-0001`、其他 `arch` id、其他 `kind` 一律返回 `False`。
- 测试：把「旧引用兼容」用例改绑到合法的 `arch / ARCH-0001` 授权（`tests/test_m10_grant.py:177` 一带）；新增负例断言 `prd / PRD-0001`、`arch / ARCH-0002`、`kind="drawing"` 三种绑定的 `allocation_valid` 均为 `False`。**不许**把「对非架构对象有效」留在任何断言里。

### P1-2 `src/codist/arch_ratchet.py:156` —— 同一 `now` 下分配门与授权列表结论相反

astra 证据：`allocation_valid` 只比 `expires_at`，不比事件的 `at`；`Ledger.verified_events()` 是全量。后果：未来才记录的授权提前放行、未来才发生的撤销提前拒绝，而 `grant.py:82` 的 list 投影会排除这两类。

要做的：
- `allocation_valid` 先按 as-of 取可见事件：只认 `datetime.fromisoformat(event["at"]) <= now` 的 `grant.recorded` / `grant.revoked`；边界取等值可见（`at == now` 算可见）。
- 不可见的授权 → `False`；不可见的撤销 → 不影响判定（仍有效）。
- 测试三例：授权 `at` 晚于 `now` → `False`；撤销 `at` 晚于 `now` → 仍 `True`；`at == now` 的授权 → `True`。用固定时钟，不读墙钟。

### P1-3 `src/codist/arch_ratchet.py:148` —— 旧撤销在两个生产读侧解释不一致

astra 证据：旧事件 `grant_id = "grant.recorded#A"` 且 `cause_seq = B` 时，`arch_ratchet` 逐笔 `or` 让 A、B 同时失效；`grant.py:50` 的 list 投影只取 A。反过来「仅由旧授权串唯一命中」的撤销，list 认、分配门不认。

要做的：
- **抽一份共享的单目标解析**（建议放 `src/codist/grant.py`，例如 `revoke_target(revoke, recorded_index) -> int | None`），`grant.py` 的 list 投影与 `arch_ratchet` 的撤销判定**都调它**，只在 `grant.py` 一处定义语义：十进制 `grant_id` 只认自身；精确旧引用/`cause_seq` 优先；无精确目标时合并旧授权串命中，唯一命中才算；歧义返回 `None`（不得撤多份）。
- 测试两例：(a) 旧事件 `grant_id="grant.recorded#<A>"` 且 `cause_seq=<B>` → 只有 A 失效，B 仍 `True`，且与 `list` 的标记一致；(b) 仅由旧 `capability_ref` 唯一命中的撤销 → 分配门与 `list` 同时认这笔撤销。

### P1-4 `src/codist/grant.py:95` —— 旧歧义 fix 执行后 `list` 仍失败

astra 证据：每次重放都把同一旧事件重新加入 `ambiguous`；即使按提示精确撤销、甚至候选全撤完，`grant.py:166` 仍列冲突、CLI 仍退出 1。测试 `tests/test_m10_grant.py:264` 修复后只看授权行，不看冲突与退出码。

要做的：
- 区分**不可变的历史歧义**（原始事件缺失/多义，永久记录，只作提示）与**仍待处理的冲突**（还有未被撤销的候选）。全部候选都已撤销时：不再报冲突、退出 0；仍有未撤销候选时：报冲突并退出 1，提示里带按 seq 精确撤销的命令。
- 测试：修完之后断言 `list` **退出 0**、冲突行为空、被选中的授权仍在；再加一例「候选未撤完 → 仍退出 1」。

## P3（文字）

`dispatch/DRW-0048/T01/draft.md:15` 的「仅证明三条指定路径」改成「四条指定路径」，保留「不作为全工作区排他性证据」的限定。

## 明确不做的

- **P2（`drawings/DRW-0048.md:391` W-10 机器码与证据不一致）不归你**：图纸由督导修，**不许**为了迁就 `E_FIELD_OUT_OF_RANGE` 去改 `_authorize`/`_active_grant` 的抛码，也不许在测试里伪造该码。
- 不新增事件类型、不改历史基线/棘轮快照、不改 `ledger_core`。
- `supervisor_queue` / `supervisor_judge` 的十进制撤销消费不在写集。
- 不回退 run2/run3 已修的：旧授权串双字段唯一命中/歧义、`E_FIELD_OUT_OF_RANGE`（capability_ref 缺失/非法）、冲突 fix 的 `--actor-id`、目标筛选独立反例、C-02 真实读侧。

## 证据（全部要跑，退出码写进 draft.md）

```bat
py -X utf8 -m unittest tests.test_m10_grant -v
py -X utf8 -m unittest tests.test_m10_grant.Grant.test_expiry_listed_and_allocation_invalid -v
py -X utf8 -m unittest tests.test_m10_grant.Grant.test_allocation_invalid_after_revoke -v
py -X utf8 -m unittest tests.test_m10_grant.Grant.test_allocation_invalid_after_legacy_revoke -v
py -X utf8 -m unittest tests.test_m10_grant.Grant.test_revoke_targets_recorded_grant_id -v
py -X utf8 -m unittest tests.test_m10_grant.Grant.test_duplicate_grant_conflict -v
py -X utf8 -m unittest tests.test_m10_grant.Grant.test_capability_ref_required -v
py -X utf8 -m unittest tests.test_m10_grant.Grant.test_record_list_revoke -v
py -X utf8 -m unittest tests.test_m10_grant.Grant.test_non_supervisor_rejected_and_list_is_readonly -v
py -X utf8 -m unittest tests.test_m10_grant.Grant.test_ledger_rejects_unknown_scope_kind -v
py -X utf8 -m unittest tests.test_event_payload_shapes -v
py -X utf8 -m unittest tests.test_arch_ratchet_anchor -v
py -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
git status --porcelain -- src/codist/grant.py src/codist/ledger_shapes.py src/codist/arch_ratchet.py tests/test_m10_grant.py
```

预期全退出 0。若某条 P1 你认为按 astra 的修法会破坏上位契约，写 `blocked.md` 说清「哪个对象、哪条规则、为什么」，**不要**自行造替代事实。

## 回执

更新 `dispatch/DRW-0048/T01/draft.md`（首行 `STATUS: draft`）：新增「run4 修的 astra-r2 findings」一节，逐条 P1-1…P1-4 写 file:line、改法与对应新测试；evidence 表更新退出码与输出文件名；保留 run2/run3 各节。**不写 `report.md`**——等督导起 astra-r3。
