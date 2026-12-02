# DRW-0057 / T03 r2 施工合同：把"自己说自己合格"全部换成"可信来源说合格"（AC-223）

**r1 结论：独立评审 fail，P0=1、P1=6。** 不是风格问题，是**判据可被提交者自己伪造**：销账靠提交者写的 JSON、授权靠自报 `by="operator"`、裁决靠处置自己声明的 `artifact`、豁免靠"字段非空"、缺账本时把"判不了"当"未到期"，而测试本身又从实现常量生成夹具、把 `_frozen` 和 `verified_events` 整个替换掉——实现漏做那件事，测试照样绿。

本班职责：**只改 T03 的四个文件**，按下面的逐条修法把判据钉到可信来源上，并补**能杀死对应变异**的反例。做完覆盖 `dispatch/DRW-0057/T03/report-r2.md`。不碰 T01/T02/T04/T05，不改图纸，不写账本，不注册。

## 0. 允许写（越界即废）

- `src/codist/closure_debt.py`（当前 332 行）
- `tests/test_m10_debt.py`（当前 239 行）
- `docs/M10A-debt-reconciliation.md`（当前 51 行）
- `dispatch/DRW-0057/T03/report-r2.md`（新建）

`src/codist/plan_inputs.py` 保持 230 行、净 0，**不要再动**。既有测试、真实账本、`reviews/REVIEW-DEBT.json`、`docs/prd-contract-baseline.json` 只读。

**不许**：`skip` / `expectedFailure` / 弱化既有断言 / 把断言降级成"键存在" / 在测试里整体替换 `_frozen`、`verified_events`、Git 读取这类"被判定的事实来源"。

## 1. 逐条修法（评审行号是 r1 的，先自己复核）

### P0 — `closure_debt.py:196`：没跑过检查也能 `cleared`

现在从处置 JSON 读 `outcome` / `exit_code` / `check`，对 `source` 只验字节哈希，不核内容与签发来源；`tests/test_m10_debt.py:119` 手写 `offline command: exit 0` 就能销账。

**改成**：`cleared` 只接受**可信执行器**或**已受理验收**产出的 `codist/debt-clearance@1` 收据，并且

- 收据绑定本债的 ID 与 `debt_sha256`；
- `outcome=settled`、`exit_code=0`、`check` 与债的检查口径一致；
- `source` 指向的**原件**要能被解析：能被解析且自相矛盾（例如原件里 exit 非 0、或输出里出现拒绝码）→ 拒绝。

**反例（必须新增）**：给一份"引用哈希全部正确、但原件是失败输出"的收据，断言**总出口非零**。这条反例要能杀死"只验哈希"的变异。

### P1-1 — `closure_debt.py:178`：四份文件 ≠ 四份授权

`by="operator"` 或 `operator@` 前缀就放行；`tests/test_m10_debt.py:107` 没有任何操作员动作就生成了四份"授权"。

**改成**：授权必须绑定**有权主体**的签发，且逐笔绑死 `debt ID + 原行 hash + reason + target_milestone=M10`。权威来源在 M10A 现阶段只有账本里已核验的事件；**若契约未接通（无合法事件类型），就保持阻断**，并把"为什么阻断"写进输出——不要用"字段非空"顶替。

**反例**：同一提交者改写四份、每份哈希都正确 → 必须拒绝。

### P1-2 — `closure_debt.py:205`：REQ-188 裁决没绑到本笔债实际触发的门禁与制品

现在拿事件与处置 JSON **自报**的 `artifact`、`code` 互比；`tests/test_m10_debt.py:125` 用 `{"fixture": key}` 当制品也能过。

**改成**：期望的制品/版本/哈希/门禁码**从债本身或原 finding 独立取得**，再与事件比对。

**反例（必须新增）**：另一笔债的有效裁决**首次**被用在本债 → 拒绝。不能只防"同一份重复使用"。

### P1-3 — `closure_debt.py:214`：REQ-185 豁免把"字段非空"当"独立评审"

`review_id`、`decided_by`、`capability_ref` 非空即认；`tests/test_m10_debt.py:56` 还整体替换了 `verified_events()`，让未过真实契约的豁免/`@2` 裁决进成功路径。

**改成**：消费**权威校验结果**（账本读者 + 事件形状校验），不自己解释字段；决定要真的解析出来（谁在什么能力下、对哪条 finding 的哪个哈希、给了什么性质豁免）。

**测试改法**：不要整体 mock `verified_events()`；用真实读者 + 离线夹具账本产出合法事件与非法事件两套，断言非法件被拒。契约未接通的那支**继续拒绝**，不要为了让测试绿而放行。

### P1-4 — `closure_debt.py:309`：缺整本账时"判不了"被当成"未到期"

真实读者对缺失账本返回空事件；随后 `closed` 为空、`arch_rev=None`，靠"已收口里程碑/旧 ARCH 版号"判到期的债被跳过 → 违反 c2"漏一项即拒"。

**改成**：到期判定需要**可验证的收口账本与必要的基准事件**；拿不到就 fail-closed（非零退出 + 明说缺什么）。

**反例**：删除账本后仍有此类原债的夹具 → 断言拒绝。

### P1-5 — `tests/test_m10_debt.py:55`：c3 全程替换 `_frozen`

实现哪怕改成"Git 对象读不到就拿活表顶替"，现有批量顺延测试仍绿。

**改成**：保留现有三表改期反例，另外补两条**走真实 `_frozen`** 的用例：

1. 固定对象可读 → 成功，且读到的是固定对象内容；
2. 对象缺失但活表齐全 → **必须非零退出**（不许回退活表）。

### P1-6 — `tests/test_m10_debt.py:178` / `:29` / `:219`：测试不独立，"逐条"不成立

现在只遍历实现自己返回的 `dispositions`；实现漏掉 manual 债也不会被发现。c4 又从生产常量生成急债夹具，再与同一常量比较。

**改成**：测试里**独立列出**应处置键与 `AC-40/43/46/47`（硬编码在测试里，不从生产常量取），先断言"集合完全相等"，再**逐笔移除凭证**，每次断言**总出口非零**。

## 2. 必须自证（命令 + 退出码贴进 report-r2.md）

1. 四条原 case：`tests.test_m10_debt.DebtClearance.test_prd_check_green_at_close` / `test_each_due_debt_disposed` / `test_batch_due_shift_rejected` / `test_four_urgent_debts_require_separate_settlement`，以及你新增的反例用例（逐条列名）。
2. 变异自检：对你新做的每个反例，说明**它杀死的是哪个变异**（改了实现里的哪一行会让它变红）。做不到的，就别声称它是反例。
3. 相邻套件：`tests.test_plan`、`tests.test_plan_report`、`tests.test_plan_segments`、`tests.test_gate_decoupling`、`tests.test_closure_replay_basis`（有红就报，**不要自行扩写集**；其中 `test_plan_segments` 与 `test_gate_decoupling` 各有一条已归因的既有红项，照原样报即可）。
4. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass。
5. 逐文件行数前后；`tests/test_m10_debt.py` 不计行限，`closure_debt.py` 仍须 ≤400。

## 3. 已归因、不要碰的既有红项

- `tests.test_plan_segments`：`src/codist/drawing_rituals.py:143` 的 `"current.jsonl"` 字面量（T01 遗留）。
- `tests.test_gate_decoupling`：`E_TEST_ISOLATION` 未登记进该测试的新码增量集合（T02 遗留）。

这轮会有 T05 专门修它们。你的写集不含那两个文件。

## 4. 硬约束

- **超出写集的改动先停下问**，不许先改再报。
- 真实账本、债表、图纸、ARCH 只读。
- 不写 Git。
- 如实写"未跑"；不得伪造结论。
- 报告只能在自评审/证据命令落盘后写。

## 5. 回执 `dispatch/DRW-0057/T03/report-r2.md`

逐条对应 7 个 finding：**改在哪一行 → 现在可信来源是什么 → 新反例名 → 它杀死的变异**。然后行数表、跑过的命令与退出码、未做的事、卡住就写清卡在哪条规则的哪个对象。
