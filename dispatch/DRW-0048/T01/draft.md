STATUS: draft

**run5：按 DRW-0048 rev3 与独立调查裁定修复，指定的 14 条证据命令与 Q5 合跑均退出 0，待督导安排 astra-r4。** 正本机器块重算、图纸确认与 `ledger/current.jsonl:1316` 一致：`drawing_hash=fbfb0ce202033c1193163cce6b7e0d1c4bf90cfc31b2a53275637c8bdd3e0b44`（派工中的 `938c3685…` 不符）；两条 rev3 激活核对为 seq 1317、1318。

DRW-0048 rev2 / M10A / T01（REQ-201、AC-227；REQ-184 最窄接缝）。run3 开工门禁通过；核对 rev2 注册 seq 1313、T01 激活 seq 1314、图级激活 seq 1315（2026-11-30，UTC+08:00）。**run4 修复 astra-r2 的 4 条 P1 和 1 条 P3，14 条证据命令均退出 0，待督导安排 astra-r3。**

## 改动
- `src/codist/grant.py:31` → `record/list/revoke`；只由 supervisor 经 `Ledger.append` 写授权事件；新撤销只接受目标 `grant.recorded` 的十进制 seq。`list` 提供只读快照、到期/撤销过滤和冲突修复提示；本轮不实现独立 inbox。
- `src/codist/ledger_shapes.py:365` → run1 的三个可选扩展权威形状表，run2 未改此文件。旧必填集与 `ledger_core` 入口不变。scope 使用 `milestone/req_ids`、可选 `milestone`（无则只受外层到期时间约束）、`drawing_ids`、`artifact/finding_hash`。basis 分别使用 `task_id/accepted_seq`、`skipped_seqs/accepted_seq`、`drawing_validated_seq/milestone_closed_seq/grant_seq`；显式码表只接受 `BLOCK_CODE_TABLE@1` / `@2`。
- `tests/test_m10_grant.py:30` → 临时账本、固定时钟，覆盖授权生命周期及三个扩展的拒绝路径。C-02 保留到期、筛选和撤销状态检查，并改用生产分配读侧。

## run2 修的 astra findings
- **P1 #2**：`src/codist/grant.py:50` 保留精确旧引用和 `cause_seq` 优先级；无精确目标时合并 `grant_id` / `capability_ref` 的旧授权串命中，按 seq 去重。唯一命中才撤；多命中不撤，`list` 退出 1 并列出候选及按 seq 明确撤销的命令，原事件不可改。十进制引用不回退。`tests/test_m10_grant.py:238` 覆盖两字段唯一/歧义、未知十进制不回退，并经 CLI 执行歧义修复命令。
- **P1 #4**：`src/codist/grant.py:31` 的 `record/revoke` 对缺失或非法 `operator@…` 返回 `E_FIELD_OUT_OF_RANGE`，不改账本角色校验。`tests/test_m10_grant.py:201` 逐项验证异常码、CLI 错误码和账本字节零变化。
- **P2 #1**：`src/codist/grant.py:45` 的撤销修复命令补齐 `--actor-id`、`--grant-id`、`--capability-ref`、`--reason`。`tests/test_m10_grant.py:188` 从提示填值，经 CLI 解析执行，复查冲突消失且保留选定授权。
- **P2 #2**：`tests/test_m10_grant.py:114` 在 C-01 中加入同 kind、同为 active 的异对象和异 revision 反例，分别验证两个独立筛选及组合筛选；未改 C-02。
- **P2 #3（收据边界）**：下方路径限定的 `git status` 仅证明四条指定路径的当前状态，不作为全工作区排他性证据。
- **P1 #1 / #3（run2 时未动）**：run3 补齐 REQ-184 / C-02 的最窄生产接缝；supervisor 的 queue / judge 消费端仍由督导另行裁决。

## run3 补的 REQ-184 接缝
- **D-04**：`src/codist/arch_ratchet.py:163` 的 `allocation_valid` 从已验证事件中按整数或十进制字符串 seq 找到绑定的 `grant.recorded`，仅放行未到期、未撤销的 `ratchet_headroom@1`。
- **C-02**：`tests/test_m10_grant.py:142` 撤销前同一分配返回 `True`；`tests/test_m10_grant.py:151` 经真实十进制 seq 撤销后返回 `False`。另验到期等值边界、缺失授权和非 headroom 授权。
- **W-10**：`tests/test_m10_grant.py:155` 验证撤销后分配返回 `False`、同授权串的另一笔授权仍有效，而且旧门 `_authorize` 拒绝并报告 `E_ARCH_RATCHET_GROWTH`。
- **撤销引用**：`src/codist/arch_ratchet.py:151` 的 `_active_grant` 共用 `src/codist/arch_ratchet.py:142` 的精确匹配：十进制 `grant_id` 仅认绑定 seq，不回退到旧解析；非十进制保留 `grant.recorded#seq` 和 `cause_seq`，只读回归见 `tests/test_m10_grant.py:177`。

## run4 修的 astra-r2 findings
- **P1-1**：`src/codist/arch_ratchet.py:142` 固定 payload 和封套对象为 `arch / ARCH-0001`，封套 rev 必须与 payload revision 一致。`tests/test_m10_grant.py:185` 改绑合法架构对象；`tests/test_m10_grant.py:195` 独立拒绝 PRD、其他 ARCH id 和 drawing。
- **P1-2**：`src/codist/arch_ratchet.py:151` 与 `list` 同用 `src/codist/grant.py:87` 的时点投影，只重放 `at <= now` 的授权和撤销；旧注册门仍读全量事件。`tests/test_m10_grant.py:201` 用固定时钟比对授权、撤销的前一微秒和等值边界。
- **P1-3**：`src/codist/grant.py:61` 统一单目标解析，两处读侧都经同一投影：十进制只认自身；精确旧引用先于 `cause_seq`；无精确引用时按两字段的旧授权串去重，只有唯一命中才撤。`tests/test_m10_grant.py:224` 验证旧引用 A 与 `cause_seq=B` 时仅撤 A；`tests/test_m10_grant.py:232` 验证仅 `capability_ref` 唯一命中时两处读侧都识别撤销。
- **P1-4**：`src/codist/grant.py:174` 在 `historical_ambiguities` 保留原始多义或无匹配记录；只把尚未撤销的候选列入 `conflicts`，并给出按 seq 撤销的命令。`tests/test_m10_grant.py:332` 执行 CLI 修复：剩一个候选仍退出 1，候选全撤后退出 0、冲突为空、选定保留的独立授权仍有效，历史提示不变。
- **P3**：将 run2 收据范围改为四条路径，保留非全工作区排他性证据的限定。

## run4 证据
run4 在仓库根设置 `PYTHONPATH=src`，统一使用 `py -X utf8`。启动器未找到已安装的 Python 3.12，使用 `run/run4-python/` 下的离线虚拟环境令 `py` 选中本机 3.12.9，并启用系统包以读取已有时区数据。该本地环境不属于证据；run1–run3 原始日志保留。

| Case | 命令 | 退出码 | 输出文件 |
|---|---|---:|---|
| 图纸门禁 | `py -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md` | 0 | `dispatch/DRW-0048/T01/run/run4-00-drawing-check.out` |
| C-01 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_record_list_revoke -v` | 0 | `dispatch/DRW-0048/T01/run/run4-01-record-list-revoke.out` |
| C-02 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_expiry_listed_and_allocation_invalid -v` | 0 | `dispatch/DRW-0048/T01/run/run4-02-expiry-allocation.out` |
| C-03 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_duplicate_grant_conflict -v` | 0 | `dispatch/DRW-0048/T01/run/run4-03-conflict.out` |
| C-04 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_capability_ref_required -v` | 0 | `dispatch/DRW-0048/T01/run/run4-04-capability.out` |
| C-05 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_non_supervisor_rejected_and_list_is_readonly -v` | 0 | `dispatch/DRW-0048/T01/run/run4-05-role-readonly.out` |
| C-06 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_revoke_targets_recorded_grant_id -v` | 0 | `dispatch/DRW-0048/T01/run/run4-06-exact-seq.out` |
| C-07 | `py -X utf8 -m unittest tests.test_m10_grant -v` | 0 | `dispatch/DRW-0048/T01/run/run4-07-grant-suite.out` |
| C-08 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_ledger_rejects_unknown_scope_kind -v` | 0 | `dispatch/DRW-0048/T01/run/run4-08-ledger-scope.out` |
| 形状回归 | `py -X utf8 -m unittest tests.test_event_payload_shapes -v` | 0 | `dispatch/DRW-0048/T01/run/run4-09-payload-regression.out` |
| W-10 行为 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_allocation_invalid_after_revoke -v` | 0 | `dispatch/DRW-0048/T01/run/run4-10-w10-revoke.out` |
| 写集 | `git status --porcelain -- src/codist/grant.py src/codist/ledger_shapes.py src/codist/arch_ratchet.py tests/test_m10_grant.py` | 0 | `dispatch/DRW-0048/T01/run/run4-11-write-set.out` |
| 棘轮回归 | `py -X utf8 -m unittest tests.test_arch_ratchet_anchor -v` | 0 | `dispatch/DRW-0048/T01/run/run4-12-ratchet-anchor.out` |
| 旧引用回归 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_allocation_invalid_after_legacy_revoke -v` | 0 | `dispatch/DRW-0048/T01/run/run4-13-legacy-revoke.out` |

T01 授权套件 15/15、形状回归 18/18、既有棘轮回归 19/19 通过。未运行全仓套件。

## 写集
路径限定的 `git status` 原始状态行（全输出含沙箱拒读全局 ignore 的两条警告，见 `run4-11-write-set.out`）：

```text
 M src/codist/arch_ratchet.py
 M src/codist/ledger_shapes.py
?? src/codist/grant.py
?? tests/test_m10_grant.py
```

run4 只改 `src/codist/grant.py`、`src/codist/arch_ratchet.py`、`tests/test_m10_grant.py` 和本任务的 `draft.md`、`run/`；`ledger_shapes.py` 的既有改动保持不变。未新增事件类型，未改图纸、账本、PRD、ARCH、计划、评审或督导队列/裁决模块。未做 Git 写操作，未生成 `report.md`。

## 待督导复核
- 请督导安排 astra-r3。astra-r2 的 P2（W-10 图纸错误码）留给图纸属主；本轮未改旧注册门的 `E_ARCH_RATCHET_GROWTH`。完整 REQ-184 分配写侧和 `supervisor_queue` / `supervisor_judge` 的撤销消费均不在 run4 写集内。

## run5 按调查裁定收口

1. **对象与版本。** `src/codist/arch_ratchet.py:143` 显式检查 payload 与封套均为 `arch / ARCH-0001`，且 `revision` 与 `rev` 都是严格整数并相等；分配仍要求 headroom scope、未过期未撤销。新增 `test_allocation_requires_integer_envelope_revision`（`tests/test_m10_grant.py:245`，临时真实账本追加、验证读回后，`true / 1` 拒绝，`1 / 1` 通过）和 `test_allocation_requires_headroom_scope_for_valid_arch`（`tests/test_m10_grant.py:258`，合法 ARCH 仅换 scope 的反例与对照）。
2. **固定旧撤销目标。** `src/codist/grant.py:61` 用 `record.seq < revoke.seq` 且 `record.at <= revoke.at` 固定旧目标候选，保留原引用优先级；`src/codist/grant.py:89` 的 `now` 只筛可见事件。C-02 `test_expiry_listed_and_allocation_invalid`（`tests/test_m10_grant.py:177`）和 C-06 `test_revoke_targets_recorded_grant_id`（`tests/test_m10_grant.py:396`）分别补 `grant_id`、仅 `capability_ref` 两种时间反例（共用断言 `tests/test_m10_grant.py:86`）：在 R 生效和未来 B 生效时，A 均由 R 撤销且分配为 `False`，B 从不可见到可用，不新增歧义。新增 `test_legacy_revocation_shapes_from_ledger_target_only_exact_grants`（`tests/test_m10_grant.py:316`）：复现 `389→388` 的共串与 cause、`1136→1135` 的双精确引用且无 cause，只撤两笔指定授权，共串另一笔保留。`test_legacy_ambiguity_history_is_not_an_open_conflict`（`tests/test_m10_grant.py:439`）保留剩一笔退出 1、全撤退出 0。
3. **隔离旧注册门。** `src/codist/arch_ratchet.py:181`、`src/codist/arch_ratchet.py:193` 恢复按候选扫描全量事件的旧判据，旧精确引用或 `cause_seq` 各自可否决，新十进制仅匹配自身的 seq；不使用新读侧投影、不捕获 `GrantError` 后清空索引。加强 `test_legacy_exact_reference_beats_conflicting_cause_seq`（`tests/test_m10_grant.py:286`）：仅 B 满足对象、父锚与 `reason`；旧撤销精确指 A、cause 指 B 时，旧门拒绝 B，而 `list` 与 `allocation_valid` 均只判 A 已撤。新增 `test_registration_ignores_unrelated_malformed_decimal_revoke`（`tests/test_m10_grant.py:299`）：无关对象的异常十进制撤销仍由 `list` 报 `E_GRANT_HISTORY`，旧门通过；异对象十进制引用不回退到 cause，直接指向当前 ARCH 授权的合法十进制撤销则拒绝。W-10 保持布尔 `False` 与旧门 `E_ARCH_RATCHET_GROWTH` 两个独立断言。

未做：不新增事件、不写 `ratchet.allocated`、不算额度或结算、不重算历史基线或改快照、不迁移全仓撤销消费者。`ledger_shapes.py` 既有变更保留，未改督导队列／裁决、图纸、账本、评审、PRD、ARCH 或计划，未写 Git。这里只交草稿，未写 `report.md`，由督导启动 astra-r4。

### run5 证据

在仓库根设置 `PYTHONPATH=src`，用 `py -X utf8` 运行已安装的 Python 3.12.9；临时虚拟环境启用系统包读取已有 `tzdata`。输出文件相对于本草稿。改生产代码前，七项反例和对照合跑退出 1（4 个失败、1 个错误，见 `run/run5-red-counterexamples.out`）；下表均为修复后最终结果。

| Case | 命令 | 退出码 | 输出文件 |
|---|---|---:|---|
| 图纸门禁 | `py -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md` | 0 | `run/run5-00-drawing-check.out` |
| C-07 | `py -X utf8 -m unittest tests.test_m10_grant -v` | 0 | `run/run5-07-grant-suite.out` |
| 形状回归 | `py -X utf8 -m unittest tests.test_event_payload_shapes -v` | 0 | `run/run5-09-payload-regression.out` |
| 棘轮回归 | `py -X utf8 -m unittest tests.test_arch_ratchet_anchor -v` | 0 | `run/run5-12-ratchet-anchor.out` |
| Q5 合跑 | `py -X utf8 -m unittest -v tests.test_m10_grant tests.test_event_payload_shapes tests.test_arch_ratchet_anchor` | 0 | `run/run5-14-combined-q5.out` |
| 写集 | `git status --porcelain -- src/codist/grant.py src/codist/ledger_shapes.py src/codist/arch_ratchet.py tests/test_m10_grant.py` | 0 | `run/run5-11-write-set.out` |

| Case | 命令 | 退出码 | 输出文件 |
|---|---|---:|---|
| C-01 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_record_list_revoke -v` | 0 | `run/run5-01-record-list-revoke.out` |
| C-02 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_expiry_listed_and_allocation_invalid -v` | 0 | `run/run5-02-expiry-allocation.out` |
| C-03 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_duplicate_grant_conflict -v` | 0 | `run/run5-03-conflict.out` |
| C-04 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_capability_ref_required -v` | 0 | `run/run5-04-capability.out` |
| C-05 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_non_supervisor_rejected_and_list_is_readonly -v` | 0 | `run/run5-05-role-readonly.out` |
| C-06 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_revoke_targets_recorded_grant_id -v` | 0 | `run/run5-06-exact-seq.out` |
| C-08 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_ledger_rejects_unknown_scope_kind -v` | 0 | `run/run5-08-ledger-scope.out` |
| W-10 行为 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_allocation_invalid_after_revoke -v` | 0 | `run/run5-10-w10-revoke.out` |
| 旧引用回归 | `py -X utf8 -m unittest tests.test_m10_grant.Grant.test_allocation_invalid_after_legacy_revoke -v` | 0 | `run/run5-13-legacy-revoke.out` |

授权 19/19（原有 15 条全部保留，新增 4 条）、形状 18/18、棘轮 19/19；合跑 56/56。写集日志含既有 `ledger_shapes.py` 改动与沙箱拒读 Git 全局 ignore 的警告；路径限定输出不证明全工作区排他性。
