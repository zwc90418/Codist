# 图纸起草合同：DRW-0060 rev1（M10A repair：单笔急债授权与逐笔清偿接线）

本班职责：起草**一张可注册的图纸候选**。你**只**写两个文件：

- `dispatch/DRW-0060/DRW-0060.rev1.md`（图纸候选：散文 + 完整 `codist-drawing` 机器块）
- `dispatch/DRW-0060/author-report.md`（回执）

**其余一律只读**：不改 `src/**`、`tests/**`、`drawings/**`、`prd/**`、`arch/**`、`ledger/**`、`reviews/**`、`docs/**`、`dispatch/**` 下任何其它文件。不注册、不写账本、不签名。

## 0. 先读（全部只读，按顺序）

1. `dispatch/M10/investigation-debt-authorization.md` —— **本图的唯一设计依据**（独立调查，已由督导复核关键事实）。重点读：一（授权事件=复用 `grant.recorded` 的新 `scope.kind="debt_extension@1"`）、二（四笔急债只能真清偿、不能豁免）、三（三条评审债）、四（六类非 PRD 表）、五（AC-223 回归与四禁区）、以及最后的**任务拆分表**。
2. `prd/PRD-0001.md` 机器块里 `REQ-197` 与 `AC-223` 原文（逐字）。
3. `src/codist/closure_debt.py`（428 行，含 `_authorization` 的空壳与 `_clearance` 的两种现场复核）、`src/codist/grant.py`、`src/codist/ledger_shapes.py`（`GRANT_SCOPE_FIELDS` 与 `grant.recorded` 形状）、`src/codist/ledger_store.py`（`Ledger.append`/锁）、`src/codist/review_debt.py`（单行 retro）、`src/codist/arch_clock.py`、`arch_layers.py`、`arch_ratchet.py`、`checklist.py`（manual/capability）。
4. `drawings/DRW-0055.md` —— **M8 先例**：已收口里程碑上的 repair 图怎么写 milestone / prerequisite / confirmation（本图同构：M10A 已收口，注册走 `operator.override`）。
5. `drawings/DRW-0054.md`、`drawings/DRW-0057.md` —— 机器块格式模板（任务键、steps/run、deliverables、traces、touches、declarations、`architecture.entrypoints`/`wiring`）。
6. `arch/ARCH-0001.md` modules/layers 段、`arch/ratchet.json`（rev67 基线：`closure_debt.py` 428、`ledger_shapes.py` 605、`ledger_store.py` 423、`ledger_core.py` 1102、`review_debt.py` 1985；**净增必须为 0**，新逻辑进新文件）。

## 1. 图纸内容硬要求

- `schema:"codist/drawing@7"`、`drawing_id:"DRW-0060"`、`revision:1`、`milestone:"M10A"`、`entry:"T01"`。
- `prd` 钉 `{"id":"PRD-0001","rev":52,"hash":"8b10072bd2171fd01043e8e3a922247ba716b01545ec5fb5bbe186ac0dab97c7"}`；
  `architecture.arch` 钉 `{"arch_id":"ARCH-0001","revision":67,"hash":"9006e740ed1d41a857faa2bce5ce052db52104061e7a653adf8da5de0d106133"}`。
- `scope.req_refs`: `["REQ-197"]`；`scope.ac_refs`: `["AC-223"]`。
- 任务按调查的任务拆分表，四个：
  - `T01` `build`：**授权闭集**。新建 `src/codist/debt_extension.py`（≤160 行）：`debt_extension@1` 的严格形状（`payload` 五键、`object{kind:"ac",id,rev}` 双层一致、`scope{kind,debt,debt_sha256,from_due,due,target_milestone,receipt_sha256}` 闭集、禁多余键）；锁内唯一键 `(kind, debt)`（同内容重试返回原 seq、同债不同内容拒绝、撤销后不得复活）；接 `ledger_shapes`/`ledger_store`（两者**净增 ≤0**）。测试 `tests/test_debt_extension_contract.py`（≤240 行）。
  - `T02` `fix`（依赖 T01）：**消费**。`closure_debt._authorization` 改为：先按冻结原行核 `_receipt`（必须有 old）、再在同一份 `verified_events()` 上按可信时刻唯一定位 grant、精确比较双层对象/scope 全字段/顶层 reason/授权来源格式/文件 SHA/写权/撤销/`grant.at ≤ check_at < expires_at`；错误码按调查（`E_FIELD_MISSING`/`E_TYPE_MISMATCH`/`E_FIELD_OUT_OF_RANGE`/`E_CAPABILITY`/`E_GRANT_CONFLICT`/`E_GRANT_REVOKE_AMBIGUOUS`）且不得被外层 `except ValueError` 覆盖；`closure_debt.py` **≤428 行**（多出逻辑外移进 `debt_extension.py`）。测试 `tests/test_debt_extension_consumption.py`（≤300）；`tests/test_m10_debt.py` **只允许**替换第 ~454 行的失效诊断断言（改成「本笔缺匹配的已验证 grant」+ 精确错误码），**其它断言一字不改**。
  - `T03` `build`（可与 T01 并行）：**评审债单笔检查**。新建 `src/codist/closure_review_debt.py`（≤180）：对一条 review-debt 行，用它自己的原版本（`artifact{kind,id,rev,hash}`）、真实 `@2` 报告、scope、pins、同一 `check_at` 的已验证注册事件做单行 retro；要求 `findings=[]` 且 binding 为 `verified`/`superseded`；对归档 superseded 图额外核**实际送审归档字节摘要**。`review_debt.py` 如需公开纯接口，**≤1985 行**。测试 `tests/test_closure_review_debt.py`（≤300）。
  - `T04` `build`：**其余五表逐笔检查**（本图交付设计，不代替七笔实证）。新建 `src/codist/closure_exception_checks.py`（≤280）：layers/clock/ratchet/capability/manual 五表，各按调查第四节的可复用事实做「原对象仍红 → 真修后绿 → 修邻项仍红」的只读取证；没有原债事实绑定的分支保持拒绝。测试 `tests/test_closure_exception_checks.py`（≤350）。
- **回归步骤**：T02 的 steps 里必须原样包含 AC-223 的 4 条 case 命令（`tests.test_m10_debt.DebtClearance.*`），作为不可放松的红控；`run.id` 与其它步骤统一从 `C-01` 连续编号。
- `writes`/`touches`/`deliverables` 精确到文件；交付物带 `req_refs`。
- `forbidden` 写清：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`docs/**`、`dispatch/**`、`src/codist/review*.py`（并行图 DRW-0056 写集）、`src/codist/supervisor_*.py`（并行图 DRW-0059 写集）、`channel_adapter.py`、`worker.py`、`process_tree.py`。
- 边界（`must_not`/step `expect`）：① 不动 46 条冻结历史占位；② 不删任何既有断言、不删 AC 步骤、不收窄验收（唯一例外见 T02 的失效诊断替换）；③ 不为四笔急债编造理由/授权，不批量签发；④ 不碰 PRD 正文与基线退账（那是**另一次经授权的 PRD 修订**，不在本图）；⑤ 不以 `evidence.waived` 或 `finding.adjudicated` 代替真清偿；⑥ 不新增消账写入口。
- 必须有一节写**外部前置**：本图只交付机制与取证；四笔 `cleared` 还需要「PRD 修订 + 真实评审注册」与「具权人员逐笔签发的 4 条 grant」；三条评审债还需要三份真实图纸级 `@2` 评审。缺前件时该笔保持 `blocked`，不得补写历史收口。

## 2. 自证（命令与退出码原样写进回执）

在仓根 `F:\codist`（`$env:PYTHONPATH='F:\codist\src'`）：

1. `py -X utf8 -m codist.drawing check dispatch/DRW-0060/DRW-0060.rev1.md --root . --stage list`
   目标：**只剩一条** `E_PLACEHOLDER_MISSING`，其余零 finding。
2. `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → exit 0。
3. 量 `closure_debt.py`/`ledger_shapes.py`/`ledger_store.py`/`review_debt.py` 当前行数，回执给预算表（净增必须为 0 或负）。

## 3. 回执 `dispatch/DRW-0060/author-report.md`

结论先行 → 四个任务各自的职责与写集 → AC-223 4 条 case 与新增测试的映射表 → 每个错误码/反例落在哪个 step → 行数预算表（现状/目标/净增）→ `drawing check`/`arch check` 实际输出 → 外部前置一节写了什么 → `git status --porcelain` 只出现你写的两个文件。
