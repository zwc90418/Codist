# DRW-0048/T01 run5：按调查裁定收口 REQ-184 只读接缝

你是本仓施工 worker（codex，`gpt-6.2-sol`，effort high，`-s workspace-write`）。本班职责：按 `drawings/DRW-0048.md` **rev3** 与独立调查 `dispatch/DRW-0048/T01/investigation-r1.md` 的裁定，把 T01 的 REQ-184 只读接缝一次修死。**不改图纸、账本、评审、PRD、ARCH、计划、队列，不写 Git。**

## 开工先读（按顺序）

1. `dispatch/DRW-0048/T01/investigation-r1.md` —— 本轮契约来源，**Q5 决定清单 2/3/4 就是你的验收清单**。
2. `drawings/DRW-0048.md` rev3（`drawing_hash 938c3685…` 已注册并激活：`drawing.validated` seq 1316、`task.activated` seq 1317、`drawing.activated` seq 1318）：看 T01 `D-04` 的 shape、`steps[n=2]`/`steps[n=6]` 的 do/expect、`wiring[W-10]`（`error_code` 已改为 `E_ARCH_RATCHET_GROWTH`）。
3. `dispatch/DRW-0048/T01/astra-r3.md` —— 4 条 P1 的原始反例。
4. 现状：`tests.test_m10_grant` 15/15、`tests.test_event_payload_shapes` 18/18、`tests.test_arch_ratchet_anchor` 19/19 全绿，但覆盖不到 r3 的反例。

环境：本机 `python` 是 WindowsApps 别名（退出 9009），**必须 `py -X utf8`** + `PYTHONPATH=src`。

写集：`src/codist/grant.py`、`src/codist/arch_ratchet.py`、`tests/test_m10_grant.py`；`src/codist/ledger_shapes.py` 只在你确需时改（默认沿用现状）。**不得碰** `src/codist/supervisor_queue.py`、`src/codist/supervisor_judge.py`。

## 要做的四件事

### 1. 对象与版本严格化（r3 P1-1）
- `_active_grant` 现行 `event["object"] == {kind, id, rev: identity["revision"]}` 依赖 Python 宽松相等（`True == 1`）。改成显式判断：封套 `kind == "arch"`、`id == ARCH_ID`、**`type(rev) is int`** 且 `rev == payload["object"]["revision"]`（payload 的 revision 也要求是整数）。
- 补证（经临时真实账本追加并读回）：`rev: true` + payload `revision: 1` → `allocation_valid` 为 `False`；同样内容换成整数 `1` → `True`（对照）。
- 补证（独立反例）：合法 `arch / ARCH-0001`、未过期、未撤销、**只有 `scope.kind` 错**的授权 → `allocation_valid` 为 `False`。现有 `tests/test_m10_grant.py:153` 的样本同时是 `prd/PRD-0002`，不能证明 scope 检查。

### 2. 旧撤销目标固定（r3 P1-2）
- 旧授权串（非十进制的 `grant_id` / 仅 `capability_ref` 命中）的候选集**必须固定在撤销发生的时刻**：`record.seq < revoke.seq` **且** `record.at <= revoke.at`。查询 `now` 只控制「哪些事件可见」，**不得重新选目标**。
- 补证：按 seq 依次写 A、未来生效的同串 B，再补一条 `at` 落在两者之间的旧式撤销 R；分别在 `R.at` 与 `B.at` 两个查询时刻判定——两次都必须 `A` 被 R 撤销、A 的分配为 `False`；`B` 从不可见变为可用；不得把 R 变成歧义、不得让 A 复活。
- 补证（真实形状夹具，同 `ledger/current.jsonl` 的 389→388、1136→1135）：各只撤指定一笔；尤其「与 388 共用同一授权串的另一笔」不得被误撤。
- 保留 `tests/test_m10_grant.py:332` 的歧义修复退出码回归（剩一笔退出 1、全撤退出 0）。

### 3. 旧注册门隔离（r3 P1-3 + P1-4）
- `_authorize` 回到**改动前的本地判据**（逐候选：精确引用 / `cause_seq` 命中即否决），只额外承认「十进制 `grant_id == str(seq)`」；**不要**让它消费新读侧的单目标解析结果。原版可读：`git show 539d95c7:src/codist/arch_ratchet.py`（只读，别写 Git）。
- 差分补证：让 B 成为唯一满足本次注册对象/父锚/`reason` 的授权，另建 A，写一条 `grant_id=grant.recorded#A`、`cause_seq=B` 的旧撤销——**注册门必须拒绝 B**；而 `list` 与 `allocation_valid` 只把 A 标成已撤（两处都要断言，不能只测一个）。
- 去掉「捕获 `GrantError` 就清空索引」的兜底（`arch_ratchet.py:184` 一带）：无关历史异常不得让当前 ARCH 授权失效。补证：有效 ARCH 授权 + **另一对象**的异常十进制撤销并存 → 注册通过，不得报 `E_ARCH_RATCHET_GROWTH`；正对照：合法十进制撤销直接指向该 ARCH 授权 → 注册被拒。
- 拒绝不得靠吞 `E_GRANT_HISTORY` 或清空索引实现。

### 4. 不要做的事
- 不新增事件类型、不写 `ratchet.allocated`、不算额度/结算、不改历史基线或棘轮快照。
- 不为迁就 W-10 去伪造错误码：`allocation_valid` 仍返回布尔；`E_ARCH_RATCHET_GROWTH` 只由旧注册门抛出。
- 不回退 run2–run4 已修的：旧授权串双字段唯一命中/歧义、`E_FIELD_OUT_OF_RANGE`、冲突 fix `--actor-id`、C-02 真实读侧、C-06 精确 seq。
- 不删、不放宽现有 15 条用例；只许新增或加强。

## 证据（全部要跑，退出码写进 draft.md）

```bat
py -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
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
git status --porcelain -- src/codist/grant.py src/codist/ledger_shapes.py src/codist/arch_ratchet.py tests/test_m10_grant.py
```

## 回执

更新 `dispatch/DRW-0048/T01/draft.md`（首行 `STATUS: draft`）：新增「run5 按调查裁定收口」一节，逐条写 1/2/3 的 file:line、改法与新增测试名；evidence 表更新退出码与输出文件名（`run/run5-*.out`）；保留 run2–run4 各节。**不写 `report.md`**——等督导起 astra-r4。若某条你认为按裁定做不到，写 `blocked.md` 说明「哪个对象、哪条规则、缺什么」，不要自造替代事实。
