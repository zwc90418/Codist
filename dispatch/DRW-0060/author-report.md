# DRW-0060 rev1 起草回执

## 1. 结论先行

- 已完成 M10A repair 图纸候选 `dispatch/DRW-0060/DRW-0060.rev1.md`（未签名、未注册、不写账本，同构于 M8 `DRW-0055`，注册走操作员 `operator.override` + `arch.module.provisional`），机器块 `drawing_hash` 为 `ae96c24ec39071568bbf3e2bd9d23fb293ef5192a5125d355d6c8fe6abadc017`。
- 钉版精确匹配：`schema="codist/drawing@7"`、`drawing_id="DRW-0060"`、`revision=1`、`milestone="M10A"`、`entry="T01"`；`prd` 钉 `PRD-0001 rev52`（`8b10072bd2171fd01043e8e3a922247ba716b01545ec5fb5bbe186ac0dab97c7`）；`architecture.arch` 钉 `ARCH-0001 rev67`（`9006e740ed1d41a857faa2bce5ce052db52104061e7a653adf8da5de0d106133`）；`scope` 为 `REQ-197` / `AC-223`。
- `py -X utf8 -m codist.drawing check dispatch/DRW-0060/DRW-0060.rev1.md --root . --stage list`（exit 1）**只剩 1 条 `E_PLACEHOLDER_MISSING`**，其余零 finding、零 warning；只读核验 `ownership.check_registration` 为空列表 `[]`。
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` 当前返回 exit 1，**全部 12 条 finding 均来自共享工作树中并行施工图未提交的文件**（DRW-0056 的 `src/codist/review_transport.py` 与 DRW-0058 的 `src/codist/closure_policy.py`），本班零改动 `src/**` / `arch/**`，未产生任何 ARCH 违规。
- 本班仅新建两个文件：`dispatch/DRW-0060/DRW-0060.rev1.md` 与 `dispatch/DRW-0060/author-report.md`，其余仓内文件一律只读未动。

## 2. 四个任务各自的职责与写集

依赖图采用单一入口 `entry="T01"` 与串行合并链 `T01 → T02 → T03 → T04`（满足 `drawing_graph` 单一无依赖入口规则及共享文件 `src/codist/closure_debt.py` 串行合入、守 ≤428 行；其中 T03 的新模块 `closure_review_debt.py` 与离线测试无语义前驱，可在施工期与 T01 并行开发、接线串行合入）。`src/codist/review_debt.py` 保持**只读**（1985 → 1985），因为 `review_debt._retro_debt_findings` 已支持通过 `cache["event_index"]` 注入同一 `check_at` 的已验证事件索引，既不增行也不与 `forbidden` 中的 `src/codist/review*.py`（并行图 DRW-0056 写集）冲突。

| 任务 | 类型 / 依赖 | 职责 | 精确写集（`writes`） | 新建（`created`） | 修改（`modified`） |
| --- | --- | --- | --- | --- | --- |
| `T01` | `build` / `[]` | 单笔急债授权闭集 `debt_extension@1`（五键 payload、双层 `ac` 对象含冻结 rev48、七键 scope 闭集）与锁内唯一键 `(kind, debt)`（同内容返回原 seq、不同内容与撤销复活拒 `E_GRANT_CONFLICT`、撤销歧义拒 `E_GRANT_REVOKE_AMBIGUOUS`）；接 `ledger_shapes`/`ledger_store`，不改角色表与 `grant.py`。 | `src/codist/debt_extension.py`<br>`src/codist/ledger_shapes.py`<br>`src/codist/ledger_store.py`<br>`tests/test_debt_extension_contract.py` | `src/codist/debt_extension.py`<br>`tests/test_debt_extension_contract.py` | `src/codist/ledger_shapes.py`（≤605）<br>`src/codist/ledger_store.py`（≤423） |
| `T02` | `fix` / `["T01"]` | 授权消费接线：先按冻结原行 `old` 核 `_receipt` 与严格 7 键授权文件（索引引用禁多余键），再在同一份 `verified_events()` 上按带偏移 `check_at` 唯一定位 grant 并逐项精确比较双层对象/scope 全字段/顶层 `reason`/授权来源格式/原始字节 SHA/写权/撤销/`grant.at <= check_at < expires_at`；结构化错误码不被外层 `except ValueError` 覆盖；CLI 增只读重放 `--at`；原样回归 AC-223 4 条 case，仅替换 `tests/test_m10_debt.py` 第 ~454 行失效诊断断言。 | `src/codist/debt_extension.py`<br>`src/codist/closure_debt.py`<br>`tests/test_debt_extension_consumption.py`<br>`tests/test_m10_debt.py` | `tests/test_debt_extension_consumption.py` | `src/codist/debt_extension.py`（≤240）<br>`src/codist/closure_debt.py`（≤428）<br>`tests/test_m10_debt.py`（仅 ~454 行失效诊断） |
| `T03` | `build` / `["T02"]` | 评审债单笔检查：用原版本 `artifact{kind,id,rev,hash}`、真实 `@2` 报告、scope、pins 与同一 `check_at` 已验证注册事件做单行 retro（只读复用 `review_debt._retro_debt_findings`）；要求 `findings=[]` 且 binding 为 `verified`/`superseded`；对归档 superseded 图额外核实际送审归档原始字节摘要与执行收据绑定；`fail` 结论不得投影为制品 pass；在 `closure_debt._clearance` 建立共享分派点。 | `src/codist/closure_review_debt.py`<br>`src/codist/closure_debt.py`<br>`tests/test_closure_review_debt.py` | `src/codist/closure_review_debt.py`<br>`tests/test_closure_review_debt.py` | `src/codist/closure_debt.py`（≤428） |
| `T04` | `build` / `["T03"]` | 其余五表逐笔只读取证（`layers`/`clock`/`ratchet`/`capability`/`manual`）：共用 T03 分派点，各表按调查第四节可复用事实证明「原对象仍红 → 真修后绿 → 修邻项/捷径仍红」，无原债事实绑定分支保持 fail-closed 拒绝；不写仓、不执行收据任意命令、不替代生产七笔实证。 | `src/codist/closure_exception_checks.py`<br>`src/codist/closure_debt.py`<br>`tests/test_closure_exception_checks.py` | `src/codist/closure_exception_checks.py`<br>`tests/test_closure_exception_checks.py` | `src/codist/closure_debt.py`（≤428） |

## 3. AC-223 四条 case 与新增测试映射表

全图 `run.id` 从 `C-01` 到 `C-14` 连续编号，T02 原样包含 AC-223 全部 4 条回归命令且不放松任何一条断言：

| AC-223 / 能力面 | 步骤 `run.id` | 任务 | 测试命令（`{python} -m unittest ...`） | 角色 |
| --- | --- | --- | --- | --- |
| AC-223 / c1（PRD 绿时仍可 exit 2，分别核 ARCH 三表，缺表拒） | `C-04` | T02 | `tests.test_m10_debt.DebtClearance.test_prd_check_green_at_close` | 原样回归红控 |
| AC-223 / c2（逐表核到期债、伪凭证仍 blocked、46 条占位不动） | `C-05` | T02 | `tests.test_m10_debt.DebtClearance.test_each_due_debt_disposed` | 原样回归红控 |
| AC-223 / c3（对照冻结快照拒绝批量改 due） | `C-06` | T02 | `tests.test_m10_debt.DebtClearance.test_batch_due_shift_rejected` | 原样回归红控 |
| AC-223 / c4（四笔急债独立授权与清偿，无真 grant 仍 blocked） | `C-07` | T02 | `tests.test_m10_debt.DebtClearance.test_four_urgent_debts_require_separate_settlement` | 原样回归红控 |
| AC-223 / c4 既有诊断替换（~454 行） | `C-08` | T02 | `tests.test_m10_debt.DebtClearance.test_four_self_asserted_extensions_with_valid_hashes_are_rejected` | 仅换失效诊断文案 + 保留 `blocked/cleared` 双断言 |
| 授权闭集与旧 kind 兼容 | `C-01` | T01 | `tests.test_debt_extension_contract.DebtExtensionContract.test_golden_shape_and_legacy_kinds_compatible` | 新增正例（EP-01 / W-01 / W-02） |
| 授权严格形状与写权角色反例 | `C-02` | T01 | `tests.test_debt_extension_contract.DebtExtensionContract.test_strict_closed_shape_and_role_rejected` | 新增反例（W-02 negative） |
| 锁内 `(kind, debt)` 唯一性 / 幂等 / 并发 / 撤销禁复活 | `C-03` | T01 | `tests.test_debt_extension_contract.DebtExtensionContract.test_in_lock_uniqueness_idempotency_concurrency_and_revocation` | 新增正反例（W-01 negative） |
| 真 `GrantCli.record` → `verified_events()` → 消费者逐笔清偿与单笔撤销 | `C-09` | T02 | `tests.test_debt_extension_consumption.DebtExtensionConsumption.test_real_grant_end_to_end_and_single_revocation` | 新增真账本正例（EP-02 / W-03） |
| 授权与清偿全部反例边界与 6 类错误码透传 | `C-10` | T02 | `tests.test_debt_extension_consumption.DebtExtensionConsumption.test_authorization_and_settlement_negative_boundaries` | 新增反例（W-03 negative） |
| 评审债 `verified` + `superseded` 归档字节核验真消费链 | `C-11` | T03 | `tests.test_closure_review_debt.ClosureReviewDebt.test_verified_and_superseded_single_row_retro_clearance` | 新增正例（EP-03 / W-04） |
| 评审债全部反例边界与 `fail` 不投影为 `pass` | `C-12` | T03 | `tests.test_closure_review_debt.ClosureReviewDebt.test_review_debt_negative_boundaries_and_fail_not_pass` | 新增反例（W-04 negative） |
| ARCH 三表（`layers`/`clock`/`ratchet`）红 → 真修绿 → 邻项/捷径仍红 | `C-13` | T04 | `tests.test_closure_exception_checks.ClosureExceptionChecks.test_arch_three_tables_red_green_and_neighbor_controls` | 新增正反例（EP-04 / W-05） |
| `capability`/`manual` 红绿对照与无原债事实绑定 fail-closed | `C-14` | T04 | `tests.test_closure_exception_checks.ClosureExceptionChecks.test_capability_manual_and_unbound_fail_closed` | 新增正反例（W-05 negative） |

## 4. 错误码与反例到 Step 的逐项映射

| 错误码 / 反例类别 | 具体覆盖反例 | 落点 Step | Wiring 绑定 |
| --- | --- | --- | --- |
| `E_LEDGER_SCHEMA` | `debt_extension@1` 写前 payload/scope/object 缺键、多余键、类型错、列表/通配符、非 64 位小写 hex、非法日期/目标里程碑、批量对象 `milestone:M10`、未登记 `kind:"debt"` | `T01 / C-02` | `W-02` (`error_code: E_LEDGER_SCHEMA`) |
| `E_CAPABILITY` | `worker`/`reviewer`/`validator` 代写 `grant.recorded`（留痕 `capability.denied`）；消费端拒绝非 `allowed_roles` 的非法角色 grant | `T01 / C-02`、`T02 / C-10` | `W-02` / `W-03` |
| `E_FIELD_MISSING` | 缺必需原表（`C-04`）、缺逐笔处置（`C-05`）、四份无真 grant 自签文件（`C-08`）、缺匹配已验证 grant / 缺冻结原行 `old` / 缺授权字段 / 无 `@2` 原件 / 漏一笔 / 缺原债事实绑定 | `T01 / C-02`、`T02 / C-04,C-05,C-07,C-08,C-10`、`T03 / C-12`、`T04 / C-14` | `W-03` / `W-04` / `W-05` |
| `E_TYPE_MISMATCH` | payload/scope 字段类型错、授权文件含非字符串或多余键、索引条目引用含 `{path,sha256}` 之外多余键 | `T01 / C-02`、`T02 / C-10` | `W-02` / `W-03` |
| `E_FIELD_OUT_OF_RANGE` | 封套与 payload 对象错配（含低层 `Ledger.append`）、错冻结 PRD rev、错冻结行哈希、仅匹配现行行哈希、一票授四笔、对 AC 错规则、未来签发 `grant.at > check_at`、无时区 `check_at`/`--at`、`check_at == expires_at`；只退基线/修邻 AC/未注册 PRD/磁盘漂移/删 REQ/普通裁决/waiver 替真契约缺陷；后继版代原版/任务评审代图审/空答卷/仅 probe/手填覆盖/归档字节错配/`fail` 当 pass/删行与索引/改第 46 条历史占位；删模块或放宽层边/时钟挪行或删文件/ratchet 仅 headroom 或去 due/capability 删行或邻项/manual `due < today` 任何状态与 PRD 替代 | `T01 / C-02,C-03`、`T02 / C-06,C-10`、`T03 / C-12`、`T04 / C-13,C-14` | `W-01` / `W-03` / `W-04` / `W-05` (`error_code: E_FIELD_OUT_OF_RANGE`) |
| `E_GRANT_CONFLICT` | 写端锁内同债不同内容（含并发）、已撤销票再贴同债票（同内容或改内容均禁复活）；消费端同债存在两条冲突 grant（且不被外层 `except ValueError` 覆盖） | `T01 / C-03`、`T02 / C-10` | `W-01` / `W-03` |
| `E_GRANT_REVOKE_AMBIGUOUS` | 写端与消费端涉及本债/本票的未解决历史撤销歧义（且不被外层 `except ValueError` 覆盖） | `T01 / C-03`、`T02 / C-10` | `W-01` / `W-03` |

## 5. 行数预算表（实测物理行 `read_text().splitlines()`）

| 文件 | 现状行数 | rev67 基线 / 硬顶 | 目标行数 | 净增 | 归属 / 说明 |
| --- | ---: | --- | ---: | ---: | --- |
| `src/codist/closure_debt.py` | 428 | 428 | ≤ 428 | ≤ 0 | T02/T03/T04 串行薄接线，授权核验迁入 `debt_extension.py` |
| `src/codist/ledger_shapes.py` | 605 | 605 | ≤ 605 | ≤ 0 | T01 薄登记 `debt_extension@1` 并委托 `debt_extension.py` |
| `src/codist/ledger_store.py` | 423 | 423 | ≤ 423 | ≤ 0 | T01 锁内薄委托 `debt_extension.py` |
| `src/codist/review_debt.py` | 1985 | 1985 | 1985 | 0 | **只读不改**（T03 经 `cache["event_index"]` 只读复用） |
| `src/codist/ledger_core.py` | 1106* | 1102 | 只读不改 | 0 | 本图禁写（*实测 1106 系共享工作树并行图 DRW-0058 未提交改动，本班未动） |
| `src/codist/debt_extension.py` | 0（新建） | 通用 400 | T01 ≤160 / T02 ≤240 | 新建 ≤240 | `domain` 层纯模块（需先做 `arch.module.provisional`） |
| `src/codist/closure_review_debt.py` | 0（新建） | 通用 400 | ≤ 180 | 新建 ≤180 | `service` 层模块（需先做 `arch.module.provisional`） |
| `src/codist/closure_exception_checks.py` | 0（新建） | 通用 400 | ≤ 280 | 新建 ≤280 | `service` 层模块（需先做 `arch.module.provisional`） |
| `tests/test_debt_extension_contract.py` | 0（新建） | 测试不限行 | ≤ 240 | 新建 ≤240 | T01 契约离线测试 |
| `tests/test_debt_extension_consumption.py` | 0（新建） | 测试不限行 | ≤ 300 | 新建 ≤300 | T02 消费离线测试 |
| `tests/test_closure_review_debt.py` | 0（新建） | 测试不限行 | ≤ 300 | 新建 ≤300 | T03 评审债离线测试 |
| `tests/test_closure_exception_checks.py` | 0（新建） | 测试不限行 | ≤ 350 | 新建 ≤350 | T04 五表离线测试 |

## 6. 自证命令与实际输出

### 6.1 `drawing check`（目标：仅剩 1 条 `E_PLACEHOLDER_MISSING`）

命令：
```powershell
$env:PYTHONPATH='F:\codist\src'; py -X utf8 -m codist.drawing check dispatch/DRW-0060/DRW-0060.rev1.md --root . --stage list
```
退出码：`1`（预期：仅余 `E_PLACEHOLDER_MISSING` 一条，其余 0 finding、0 warning）

原样输出：
```text
E_PLACEHOLDER_MISSING /: DRW-0060 rev1 既没有占位（DRW-0060.rev1.placeholder.json）也没有评审记录（DRW-0060.rev1.review.json）：注册前必须落一条
  fix: 写 reviews/<id>.rev<n>.placeholder.json（用 codist.review_placeholder），或补该版本的评审记录
```

附加只读检查：`ownership.check_registration` 返回 `[]`（0 条冲突）；`drawing_hash` = `ae96c24ec39071568bbf3e2bd9d23fb293ef5192a5125d355d6c8fe6abadc017`。

### 6.2 `arch check`

命令：
```powershell
$env:PYTHONPATH='F:\codist\src'; py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .
```
退出码：`1`

原样输出：
```text
E_ARCH_MODULE_UNMAPPED /modules: src/codist/closure_policy.py 未映射为 existing
E_ARCH_MODULE_UNMAPPED /modules: src/codist/review_transport.py 未映射为 existing
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/closure_policy.py: src/codist/closure_policy.py 超过 400 行且不在基线
E_ARCH_LAYER_IMPORT_INPUT closure → closure_policy: src/codist/closure.py:27：模块未在 ARCH 归层：closure_policy
E_ARCH_LAYER_IMPORT_INPUT closure_model → closure_policy: src/codist/closure_model.py:26：模块未在 ARCH 归层：closure_policy
E_ARCH_LAYER_IMPORT_INPUT closure_policy → flow_model: src/codist/closure_policy.py:21：模块未在 ARCH 归层：closure_policy
E_ARCH_LAYER_IMPORT_INPUT ledger_core → closure_policy: src/codist/ledger_core.py:18：模块未在 ARCH 归层：closure_policy
E_ARCH_LAYER_IMPORT_INPUT review_channel → review_transport: src/codist/review_channel.py:10：模块未在 ARCH 归层：review_transport
E_ARCH_LAYER_IMPORT_INPUT review_transport → channel_adapter: src/codist/review_transport.py:146：模块未在 ARCH 归层：review_transport
E_ARCH_LAYER_IMPORT_INPUT review_transport → channel_probe: src/codist/review_transport.py:12：模块未在 ARCH 归层：review_transport
E_ARCH_LAYER_IMPORT_INPUT review_transport → review_lenses: src/codist/review_transport.py:12：模块未在 ARCH 归层：review_transport
E_ARCH_LAYER_IMPORT_INPUT submit → closure_policy: src/codist/submit.py:11：模块未在 ARCH 归层：closure_policy
arch.line_limit: 400
W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
```

> 透明说明：以上 12 条 error 全部指向并行图施工期间共享工作树里的未提交新模块 `src/codist/closure_policy.py`（DRW-0058）与 `src/codist/review_transport.py`（DRW-0056）。本班严格遵守只读边界，未改动任何生产文件或 ARCH 文件，亦未擅自清理他人改动；与 `DRW-0060` 相关的现有模块零 finding。

## 7. 「外部前置」一节内容摘要

`DRW-0060.rev1.md` 的「外部前置（本图不替代生产七笔实证）」一节明确写清：

1. **本图边界**：只交付 `debt_extension@1` 契约、授权消费与六类非 PRD 表只读取证，不写生产账本、不改 PRD 正文与基线、不补写 M10A 历史收口（seq 1610）。
2. **四笔急债（AC-40 / AC-43 / AC-46 / AC-47）转 `cleared` 的两项外部前件**：
   - 另一次经单独授权的 PRD 修订 + 精确退 `docs/prd-contract-baseline.json` 四行 + 全范围独立评审并 `prd register`；
   - 具权人员逐笔签发的 4 条 `debt_extension@1` grant（独立 `ac` 对象、冻结 rev48、各自理由与 `receipt_sha256`），禁止批量签发或以 `operator.override` 代签。
3. **三条评审债（`DRW-0048/1`、`DRW-0049/20`、`DRW-0057/1`）的外部前件**：三份针对原版本的真实图纸级独立 `codist/review@2` 评审（两条归档 rev1 走 `superseded` 并绑定归档字节摘要，正本 rev20 走 `verified`），仅更新 `reviews/REVIEW-DEBT.json` 对应三行 `status=reviewed` 与证据引用；REQ-207～209 文档评审执行面留 M10B，本图零写集。
4. **缺前件守则**：缺任何外部前件时，对应债项保持 `blocked`，不得伪造凭据或改写历史收口。

## 8. `git status --porcelain` 核对

命令：`git status --porcelain`（退出码 `0`）：
```text
 M src/codist/closure.py
 M src/codist/closure_model.py
 M src/codist/ledger_core.py
 M src/codist/ledger_shapes.py
 M src/codist/review_channel.py
 M src/codist/submit.py
?? dispatch/DRW-0056/T01/blocked.md
?? dispatch/DRW-0059/T01/
?? dispatch/DRW-0060/DRW-0060.rev1.md
?? dispatch/DRW-0060/author-report.md
?? drawings/DRW-0056.rev1.json
?? drawings/archive/DRW-0056.rev1.md
?? src/codist/closure_policy.py
?? src/codist/review_transport.py
?? tests/test_doc_review_run.py
```

本班写集精确核对（`git status --porcelain -- dispatch/DRW-0060`）：
```text
?? dispatch/DRW-0060/DRW-0060.rev1.md
?? dispatch/DRW-0060/author-report.md
```
- 本班只新建了上述两个文件，零修改仓内其余任何文件；上述其余条目均为共享工作树中并行施工图（DRW-0056 / DRW-0058 / DRW-0059）产生的未提交改动，本班未触碰亦未清理。
