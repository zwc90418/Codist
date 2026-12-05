# DRW-0057 / T10 施工合同：AC-211 返工（把豁免验真收敛到 `evidence_waiver`）

**为什么有这一棒**：T09 交了实现、13 项自证全绿，但独立评审 `gpt-6.2-astra` 判 **fail**（`dispatch/DRW-0057/T09/astra-r1.md`：P0=0 / P1=6 / P2=4）。核心不是"再写一遍"，而是**把验真收进一个地方**并把写边界、锁内复核补齐。

**已由督导落实的前置**（不要重复做）：

- 新模块 `src/codist/evidence_waiver.py` 已按 `arch.module.provisional` 登记为 **domain** 层（ARCH rev60 已注册、`arch check` exit 0）。
- 图纸 rev6 新增 **T10**，写集见下；接线 `EP-10/W-10 → evidence_waiver#decide`。
- 额外棘轮额度：`ledger_shapes` 660、`closure` 1560、`drawing` 1720、`closure_model` 950、`closure_debt` 430（`ledger_store` 余 138、`ledger_core` 余 7）。

## 0. 先读

1. `dispatch/DRW-0057/T09/astra-r1.md`（6 条 P1 / 4 条 P2 的原文与行号）——**这是本班的修复清单**。
2. `dispatch/DRW-0057/T09/report.md` §5（上一班给出的可执行方案）。
3. `drawings/DRW-0057.md`（rev6）的 T10 段：C-36…C-39、D-51…D-59、写集、`must_not`。
4. `prd/PRD-0001.md` 的 AC-211 c1–c6 与 REQ-185（`py -X utf8 run/m11/show_m10a_contracts.py`）。
5. T09 现有实现：`ledger_core.py`（验真函数）、`ledger_shapes.py`、`closure.py`、`drawing.py`、`closure_debt.py`、`closure_model.py`、`tests/test_m10_waiver.py`。

## 1. 写集（越界即废）

| 文件 | 当前 | 上限 |
|---|---:|---:|
| `src/codist/evidence_waiver.py` | 新建 | ≤ 400 |
| `src/codist/ledger_store.py` | 407 | 545（净增 ≤ 8） |
| `src/codist/ledger_core.py` | 1163 | 1170（**必须把 T09 的 +59 收回，相对 1104 只许 +4**） |
| `src/codist/ledger_shapes.py` | 619 | 660 |
| `src/codist/closure.py` | 1499 | 1560 |
| `src/codist/drawing.py` | 1671 | 1720 |
| `src/codist/closure_debt.py` | 398 | 430 |
| `src/codist/closure_model.py` | 922 | 950 |
| `tests/test_m10_waiver.py` | 762 | 无上限 |

**不许动**：真实账本、图纸、ARCH、`reviews/`、`docs/`、其它测试、`review.waived` 到期语义、`finding.adjudicated` v1 解释。

## 2. 修复清单（r1 的 6 条 P1 + 4 条 P2，逐条闭环）

1. **P1-1 写边界**：`Ledger.append` 锁内为 `evidence.waived` 调 `evidence_waiver` 复核两步授权、独立评审前件与封套 `object`；不允许"有角色 + 形状合法"就能写。
2. **P1-2 授权绑定**：第二步 `grant.recorded` 必须钉住 `review_id`、评审摘要与宿主复跑摘要；`decision_by` 从授权派生而不是前缀校验；P0/P1 计数缺失**不得**按零处理；省略 `review_doc` 时必须强读评审原件。
3. **P1-3 图纸锁**：写豁免、注册与关图校验的必须是**宿主当前树**的复跑收据（锁内生成/校验），不是调用方塞进来的字典；评审原件必须真读。
4. **P1-4 跨版本**：匹配只认**当前制品完整身份 + 当前 finding + 已核验证据**；注册索引不得混历史 revision，未注册 fail-closed；R1 限期债码（`E_ARCH_RATCHET` 等）不得被永久豁免替代。
5. **P1-5 竞态**：`closure.confirm` 锁内重核账本头与输入快照，授权在"收集后、追加前"被撤销要重新判定；授权有效期不得用旧事件时间冒充提交时有效。
6. **P1-6 债务码**：`closure_debt` 从原债 `row` 强制派生完整制品绑定与 `finding_code` 后交给同一验真器；无法确定即拒。
7. **P2-1 报告/摘要同源**：文本、JSON、digest 消费同一份三栏数据；R1 例外栏也要进 digest。
8. **P2-2 verified 判据**：`_is_verified_entry` 复用 `command_passed` / `isolation_violation`，隔离拒绝不得同时入 gap 与 verified。
9. **P2-3 反例**：补"真实文件变化后重用旧参数"、"注册入口"、"旧绿收据"、"评审原件消失"、"提交竞态"五类反例；区分"零业务写入"与 `capability.denied` 审计留痕。
10. **P2-4 预算**：`ledger_core` 把验真迁出后**净增 ≤ +4**（相对 1104）；其余文件守上表。

## 3. 必须自证（命令 + 退出码贴进 report）

1. `{python} -m unittest tests.test_m10_waiver` → 0（C-36，AC-211 c1–c6）
2. `{python} -m unittest tests.test_event_payload_shapes tests.test_ledger_core_closure tests.test_arch_schema_versions` → 0（C-37）
3. `{python} -m unittest tests.test_m10_debt tests.test_m10_repair tests.test_m10_rituals tests.test_m10_tolerance` → 0（C-38）
4. `{python} -m unittest tests.test_m10_waiver.Waiver` → 0（C-39，整类）
5. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass
6. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0
7. `py -X utf8 -m codist.arch headroom` → 上表九行都不得负剩余；把六行贴进 report

**跑全量套件不是你的活**。

## 4. 硬约束

- 不许抬锚或改 `arch/ratchet.json`；不许改历史基线常量。
- 不许 `skip` / `expectedFailure` / 弱化既有断言；不许用自己新写的断言当唯一证据。
- 不许伪造证据文件、不许读真实账本、不许写 Git、不许注册。
- **超出写集的改动先停下问**，不许先改再报。
- 评审照旧自己发起（`py -X utf8 scripts/review.py ... --model gpt-6.2-astra --effort high`）；**必须把 r1 的 6 条 P1 逐条回应**（改在哪一行、哪条用例锁死它），复审到 `verdict: pass` 才写 `STATUS: ready`；通道故障只许标 `review: unavailable`。

## 5. 回执 `dispatch/DRW-0057/T10/report.md`

按 P1-1…P1-6、P2-1…P2-4 逐条写"原文位置 → 现在的实现 → 能杀死变异的那条用例"，附命令与退出码、行数表、未做的事。若某条确实做不到，写清卡在哪条规则的哪个对象，**不要**用"已缓解"糊过去。
