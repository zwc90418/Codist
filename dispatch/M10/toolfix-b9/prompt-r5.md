# b9-r5：把注册能力收成唯一签发口，并锁死 payload 与候选的一致性

先读 `dispatch/M10/toolfix-b9/carbon-final.md`（36 行，M1/M3/M6 fail）。下面七条是**督导已逐条读码复核为真**的结论，不是转述。只修这七条，不要顺手重构别处。

## 硬约束（违反即整轮作废）

- 只许改 `src/codist/*.py`、`tests/*.py`。**禁碰**：`ledger/`、`arch/`、`drawings/*.md`（正本）、`.codist/`、`docs/plan.milestones.json`、`GRANT*.json`。
- 不许 git commit / add / stash；不许新建 `src/codist/*.py` 模块（会触发 ARCH 注册缺口）。
- 不许削弱任何断言：禁 `skipTest`、`expectedFailure`、删断言、把精确比对改成 `assertTrue`。
- 不许把判据换成白名单；本仓只许黑名单（REQ-161/AC-187）。
- 行数不得超棘轮基线。`supervisor_queue.py` 现 399 行、`drawing.py` 现 1655 行，这两个**只许不增加或减少**；新增逻辑放进 `registration_transaction.py`（189/400）、`grant.py`（255）、`drawing_rituals.py`（280）。
- 每条都要给**变异证据**：把该守卫临时改坏 → 对应测试必须变红，记录命令与红名，再改回。

## P0-1 许可签发没有绑定收据（M1）

事实：`registration_transaction.py:39` 的 `_append_with_permit` 是模块级函数，只要给它 ledger+head+参数就能签发账本认可的许可；`tests/registration_support.py:8` 正是这样直接调的，证明这条链**不需要** `tx.verify_receipt`。M2 记录的这个「测试入口」就是 M1 的洞。

修法（按此做，别换方向）：
1. 删掉模块级 `_append_with_permit`，把许可铸造封进 `_Transaction.append` 内部（私有方法 `_commit`）。唯一铸币条件：`self._approved` 非空且 `self._active` 且事件类型在 `REGISTRATION_EVENTS`。这样生产侧只剩一条路：`begin()` → `verify_receipt()` 拿到本次候选路径+字节+摘要 → `append()`。
2. `tests/registration_support.py` 改为**伪造历史字节**，不再借用生产铸币口：镜像 `Ledger.append` 的字段（seq/prev/at/type/actor/object/payload），用 `ledger_core.envelope_hash` 算哈希，先 `ledger_core.prepare_append_payload(...)` + `validate_payload(..., for_write=True)` 保证与真实 append 产出同形，再把 canonical JSONL 行追加进 `ledger/current.jsonl`（在 `ledger.locked()` 内），并按 `Ledger.append` 的既有写法更新 head（用现成 `_write_head`，不要发明新格式），使下一次真实 append 的 `prev` 正确、`python -m codist.ledger verify` 仍通过。
3. 保留原签名 `fixture_append(ledger, event_type, actor, obj, payload, *, at=None, locked=False, cause_seq=None)`；保留两条护栏：拒绝写本仓账本、actor 带 `registration_fixture: "true"`。
4. 新增两条测试（放 `tests/test_registration_transaction.py`）：
   - `assert not hasattr(registration_transaction, "_append_with_permit")`；
   - **源级唯一性**：扫描 `src/` 全部 `.py`，`_registration_permit.set(` 只允许出现在 `registration_transaction.py` 一个文件里（这是本仓在 Python 里可强制的真实边界；不要声称更强）。

判据：把 `_commit` 的 `self._approved is None` 判断临时删掉 → 上面第 2 条测试与既有「无收据拒写」测试必须变红。

## P0-2 收据没锁住事件 payload（M1）

事实：`registration_transaction.py:168` 的 `expected` 只比 `obj.kind/id/rev` 与 `payload[主摘要]`；payload 自己的 `drawing_id`/`revision`/`task_ids`/`json_hash` 完全没核。`supervisor_queue.py:124` 直接用 `payload["drawing_id"]` 建索引，所以「同一份批准 → 与候选矛盾的注册事实」可达。

修法：在 `_Transaction.append` 里按事件类型核身份字段，字段名单从 `ledger_core._validate_*_payload` 取（单一事实来源，别另抄一份字面量）：
- `drawing.validated`：`payload["drawing_id"] == obj["id"]`、`payload["revision"] == obj["rev"]`、`payload["drawing_hash"]` 必须等于已核摘要；且 `payload["task_ids"]`（若有）每个都必须是本次候选块 `tasks[*].task_id` 的子集——候选块在 `verify_receipt` 时已经解析过，就地保存，不要重读文件。
- `arch.registered` / `prd.registered` / `milestones.confirmed`：同样核 id / revision / 主摘要与已核值一致。
任一不符 → `_denied()`。

判据：临时把 drawing 的 `task_ids` 子集检查换成恒真 → 新测试（构造一个带外来 task_id 的 payload，期望 `E_CAPABILITY /registration`）必须变红。

## P1-1 drawing 的 `legacy_required` 由调用者决定（M3）

`registration_transaction.py:149` 对 milestones 自己算、对 drawing 直接信入参；`drawing_arch_pin.py:505` 才是真正的计算处。修法：在事务内对 drawing 用本次已解析的机器块 + 锁内事件自行计算（`drawing_arch_pin.schema_version`、`arch_pin_of`、`arch_impact.adoption_seq`），取 `调用方值 or 计算值`——调用方只能更严，不能放宽。

## P1-2 代签漏认 `grant.recorded#N` 撤销（M3）

`grant.py:21` 有 `_OLD_SEQ`，`grant.py:50` 起能解析 `grant.recorded#<seq>`；`supervisor_queue.py:230` 的 `_revokes_grant` 只认十进制与 `cause_seq`，两套实现已分叉。修法：在 `grant.py` 里加**唯一**解析函数（输入 revocation，输出它能撤销的 seq 集合与授权引用集合），`supervisor_queue._revokes_grant` 改为调用它。注意 `supervisor_queue.py` 不许增行，净增 ≤0。

判据：`tests/test_m10_grant.py` 加一例——仅用 `grant.recorded#<seq>` 格式撤销，`stage_grant` / 代签入口必须拿不到该 grant；把 `_OLD_SEQ` 分支注掉 → 该例变红。

## P1-3 授权过期后不能精确重放（M3）

`drawing_rituals.py:141` 先按当前时点要 grant，`drawing_rituals.py:230` 才认「已完整落地」。修法：把「完整重放」判定提到 grant 检查之前——`recorded`（最新 validated 的 rev+hash+reason 与本次全等）、`materialized`、归档存在且字节相同、REGISTRY 有该条目、正本字节等于本次候选，全部成立即直接返回，不再要求当前授权（重放不写任何东西，能力只该管写入）。

判据：`tests/test_registration_r4.py:195` 附近加例——登记完整后把 grant 过期，再跑一次 `amend --apply`，仍返回成功且账本 seq 不变；把提前的短路去掉 → 该例变红。

## P1-4 归档与受评原文的派生关系靠回调自证（M3）

`drawing.py:367` 接受 `sign` 回调返回的整份归档字节；收据核的是 `source`，归档直接采用回调结果，两者只经一个不含正文与 `confirmation` 的机器块摘要关联。修法：在 `drawing_rituals.py` 新增派生校验，`drawing.py` 改为调用它（净增 ≤ +20），校验四件事：
1. 围栏外字节完全相同（`archive_source` 与 `source` 除去机器块后的部分逐字节相等）；
2. `archive_source` 机器块去掉 `confirmation` 后与 `source` 机器块相等；
3. `confirmation.drawing_hash == drawing_hash(source 块)`；
4. 回传的 `grant_seq` 必须等于本图本版那条被验证过的 grant 的 `seq`，且 `confirmation.capability_ref` 与之对应。

判据：加测试——回调返回「围栏外正文被改过」的归档，期望拒绝；把第 1 条检查注掉 → 变红。

## P2-1 注册表重建测试缩小了覆盖（M6）

`tests/test_drawing_registry_rebuild.py:62`、`:145` 现在只注册一张 rev1，导致「删除中间项后恢复」和「两次重建字节一致」退化成空索引恢复单条。恢复为：至少两张图、其中一张两版，删中间项后逐字节比对完整索引，并断言其他条目与顺序未变。

## 交回

- 报告写 `dispatch/M10/toolfix-b9/report-r5.md`（**不要**写到 `-o` 指定的文件，B21 已踩过两次）：七条逐条给「改了什么 / 判据命令 / 变异红名 / 改回」。
- 必须跑的套件与期望（只跑这些，不要跑全仓）：
  - `python -m unittest tests.test_registration_transaction tests.test_registration_r4 tests.test_cutover tests.test_arch_register tests.test_prd` → 全绿且数量 ≥ 当前
  - `python -m unittest tests.test_drawing_amend tests.test_drawing_lifecycle tests.test_drawing_e2e tests.test_drawing_rebuild tests.test_drawing_archive tests.test_drawing_reopen tests.test_drawing_arch_pin` → 110 OK
  - `python -m unittest tests.test_milestones tests.test_milestones_*`（四套）→ 50 OK
  - `python -m unittest tests.test_supervisor` 等八套 → 仍为 **26F+2E**，失败名集合与 `run/toolfix-b9-r3b/supervisor/E1-head.out` 逐条一致（这是既有红，不是回归；变化即回归）
  - `python -m codist.arch check` → 0；`python -m codist.drawing check --stage full` → pass；`git diff --check` → 0
- 结尾给 `STATUS: done | blocked`。若 blocked，只写「哪条规则挡住了哪个文件」，不要自行改判据。
