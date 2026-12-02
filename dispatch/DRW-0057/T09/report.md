STATUS: blocked

# DRW-0057 rev5 / T09 施工回执（`propose(repair)`：13 项自证全绿，独立评审 `gpt-6.2-astra` 报 6 P1 + 4 P2 触发写集与额度边界）

**结论：`propose(repair)`，当前不可受理。**

- **已交付且全绿**：已在 T09 写集与棘轮上限内完成 AC-211（c1–c6）与 D-44 债务消费的首轮全量实现、`tests/test_m10_waiver.py`（6 用例）及 4 个契约测试最小同步；合同 §5 全部 **13 项自证命令退出码均为 0**，`arch check` 退出 0，`arch headroom` 六文件均无负剩余。
- **阻塞来源（独立评审 `gpt-6.2-astra`）**：按合同 §7 发起独立评审（`dispatch/DRW-0057/T09/astra-r1.md`，模型 `gpt-6.2-astra`，`effort=high`，exit 0），结论 **`verdict: fail`**（**P0=0 / P1=6 / P2=4 / P3=0**）。
- **为何不自裁硬修**：按硬规矩「P0/P1/P2 修完再复审」「超出写集的改动先停下问，不许先改再报」「不许抬锚」，修复 6 条 P1 + 4 条 P2 触及三处写集/交付物硬边界：
  1. **卡在 `src/codist/ledger_store.py:239`（写集外）**：P1-1 要求在账本唯一写入口 `Ledger.append` 锁内校验 `evidence.waived` 的两步授权与独立评审前件及封套 `object`（与 `ratchet.allocated` / `arch.module.provisional` 同路径）。`ledger_store.py` 现有余量 138 行（407/545），但**不在 T09 `declarations.writes`**。
  2. **卡在 `drawings/DRW-0057.md:1895`（D-40 净增 ≤ 4 行）**：P2-4 指出 `src/codist/ledger_core.py` 虽在总上限内（1163/1170），但相对基线 1104 净增 **+59 行**，超出 D-40 明定的 **净增 ≤ 4 行**。
  3. **卡在其余四文件剩余余量仅合计 13 行**：`ledger_shapes.py` 剩 **1 行**（619/620）、`closure.py` 剩 **1 行**（1499/1500）、`closure_debt.py` 剩 **2 行**（398/400）、`drawing.py` 剩 **9 行**（1671/1680），无法容纳 P1-2…P1-6 + P2-1 的全部修复（需 ~60 行）同时把 `ledger_core.py` 退回 ≤ +4 行。

---

## 1. 阻塞项与独立评审 P1/P2 清单（`dispatch/DRW-0057/T09/astra-r1.md`）

| 级别 | 契约 / 规则 | 卡在哪个对象 | 评审发现摘要 | 为何当前写集/额度无法闭环 |
|---|---|---|---|---|
| **P1-1** | AC-211 c1/c6 | `src/codist/ledger_store.py:239`、`src/codist/ledger_core.py:475` | 通用 `Ledger.append` 仅验角色与 payload，不验授权/评审前件与封套 `object` | `src/codist/ledger_store.py` 不在 T09 写集内 |
| **P1-2** | AC-211 c1/c2/c4 | `src/codist/ledger_shapes.py:401`、`src/codist/ledger_core.py:631,646` | 第二笔 `grant.recorded` 未绑定 `review_id`/`review_digest`/`rerun_digest`；`decision_by` 仅验前缀；省略 `review_doc` 时未强读评审原件；P0/P1 计数缺失按零处理 | `ledger_shapes.py` 仅剩 1 行；`ledger_core.py` 须退回 D-40 ≤ +4 行 |
| **P1-3** | AC-211 c2–c4 / R18 | `src/codist/drawing.py:409,1153,1166,1245` | 写豁免/注册/关图校验调用方传入的 `rerun` 字典而非宿主当前树真实复跑收据，且未强读评审原件 | `drawing.py` 仅剩 9 行 |
| **P1-4** | AC-211 c2/c4/c5 | `src/codist/closure.py:912,1049,1055,1059` | 注册索引混入历史 revision 且未注册项未 fail-closed；`E_ARCH_RATCHET` 等 R1 限期债不在禁区可能被永久豁免替代 | `closure.py` 仅剩 1 行 |
| **P1-5** | AC-211 c4 / R18 | `src/codist/closure.py:1393,1407`、`src/codist/drawing.py:1167`、`src/codist/closure_debt.py:248` | `closure.confirm` 锁外算 digest、锁内未重验账本头/授权撤销（存在 TOCTOU 竞态）；且复核授权有效期仅用旧事件时间 | `closure.py` 仅剩 1 行；`closure_debt.py` 仅剩 2 行 |
| **P1-6** | D-44 / AC-223 | `src/codist/closure_debt.py:246` | 未从原债 `row` 强制派生完整制品绑定与 `finding_code`，可能拿可豁免代码绕过硬清单禁区 | `closure_debt.py` 仅剩 2 行 |
| **P2-1** | AC-211 c5 / D-42 | `src/codist/closure.py:1112,1116,1203` | R1 例外栏未进入 `evidence_digest`；文本报告仅打计数未列原 finding 与授权 | `closure.py` 仅剩 1 行 |
| **P2-2** | AC-211 c5 / R3 | `src/codist/closure_model.py:712,903` | `_is_verified_entry` 未复用 `command_passed` / `isolation_violation`，隔离拒退出码巧合匹配时可能同时入 gap 与 verified | 可在 `closure_model.py`（余 8 行）修，待同批修补重审 |
| **P2-3** | Pass 2 隔离与反例 | `tests/test_m10_waiver.py:530,730` | 需补真实文件变更漂移、注册入口、旧绿收据、评审原件消失与提交竞态反例；明确区分业务零写入与 `capability.denied` 审计留痕 | 待与 P1-1…P1-6 同批补齐并复审 |
| **P2-4** | R1 / D-40 | `drawings/DRW-0057.md:1895`、`src/codist/ledger_core.py` | `ledger_core.py` 1163 行（+59），符合总上限 1170 但超出 D-40「净增 ≤ 4 行」 | 需把纯验真逻辑迁出到独立 `domain` 模块 |

---

## 2. 本轮已交付实现对照表（c1–c6 + D-44）

> 注：下表记录当前工作树中已过 13 项自证的初版落点；上述 6 P1 + 4 P2 缺口将在督导批准 repair 写集后统一修齐并复审。

| 契约 | 改在哪一行 | 为什么满足契约（初版） | 哪条用例杀死变异 |
|---|---|---|---|
| **c6（事件与形状）** | `src/codist/ledger_core.py:26,84,137,427,474-476,1152-1153`；`src/codist/ledger_shapes.py:38-41,210-217,401,458-459,482-502,542-544,588-589` | `EVENT_TYPES` 登记 `evidence.waived`、`_CAPABILITIES` 仅给 `supervisor`、`validate_payload` 对该类统一报 `E_LEDGER_SCHEMA`；严格深形状校验 `finding_code`/`artifact{kind,id,rev,hash}`/`finding_hash`/`conclusion="discipline_only"`/`review_id`/`decision_by`/`review_grant_seq < authorization_seq`/`review_digest`/`rerun_digest`；显式拒绝 `expires_at` 与多余键；`review.waived` 到期必填未动 | `Waiver.test_waiver_has_no_expiry`（C-25）、`test_event_payload_shapes`（C-33）：允许 `expires_at` / 放行非 supervisor / 改坏 `review.waived` 均立刻变红 |
| **c1（两道授权）** | `src/codist/ledger_shapes.py:401,458-459`；`src/codist/ledger_core.py:617-661`；`src/codist/drawing.py:1145-1159` | `evidence_waiver@1` 增可选 `stage ∈ {"nature_review","waiver"}`；`verify_evidence_waiver` 要求第一步 `nature_review` 授权 → 独立 `review.received`（不同主体）→ 第二步 `waiver` 授权严格有序且互异 | `Waiver.test_waiver_requires_nature_review`（C-20）：复用第一步授权、无 `stage`、缺评审、顺序颠倒、同主体自审全部报 `E_LEDGER_SCHEMA` 且零副作用 |
| **c2（不可豁免）** | `src/codist/ledger_shapes.py:498-499`；`src/codist/ledger_core.py:474-475,603-613,629-635,654` | `conclusion="affects_project"` 在形状层与评审文档层双拒；`WAIVER_HARD_CHECKS` 逐项核验 8 类硬清单；`NON_WAIVABLE_CODES` 拦截完整性/签名/权限/伪造/篡改底层码 | `Waiver.test_affects_project_cannot_be_waived`（C-21）：放行 `affects_project`、任一硬清单项、含 P0/P1 评审或任一底层禁区码均立刻变红 |
| **c3（绿门仍在）** | `src/codist/ledger_core.py:610,631-632`；`src/codist/drawing.py:1160-1167,1235`；`src/codist/closure.py:1058,1084-1085` | `green_gate_ok=False` 以 `E_FIELD_OUT_OF_RANGE` 拒关图与落账；`closure._collect` 以当前树实跑的 `l1_green` 控制，绿门红时即使有合法 `discipline_only` 豁免也不得解除缺口或收口 | `Waiver.test_green_gate_still_required`（C-22）：放行绿门红的关图或收口立即变红，且断言零写入 |
| **c4（哈希绑定与漂移）** | `src/codist/ledger_core.py:614-660`；`src/codist/drawing.py:408,1152-1167,1235`；`src/codist/closure.py:1049-1056` | 绑定 `artifact{kind,id,rev,hash}`、`finding_hash`、`review_digest`、`rerun_digest` 与授权撤销/有效期；`drawing.check_file(register=True)` 与 `close_drawing` 在账本锁内复核 | `Waiver.test_waiver_bound_to_finding_hash`（C-23）：制品改 1 字节、finding 漂移、review/rerun 摘要漂移、授权撤销或过期均拒且零副作用 |
| **c5（报告三栏与 digest）** | `src/codist/closure_model.py:883-917`；`src/codist/closure.py:1041-1064,1096-1114,1148,1203-1204` | `summary_entries` 白名单纳入豁免字段；`three_column_report` 分立 `verified` / `waived`（保留原 finding、`review_id`、`decision_by`、`authorization_seq`）/ `ratchet_exceptions`（R1 限期例外）；豁免不进 `verified` 且不吞原 finding | `Waiver.test_report_has_three_columns`（C-24）：把豁免计入 `verified`、吞原 finding、或豁免变更不改 `digest` 均立即变红 |
| **D-44（债务消费）** | `src/codist/closure_debt.py:240-260` | 新增 `waive_decision()` 单一入口消费核验过的 `evidence.waived`；`_disposition` 的 `waived` 分支改调它；保留 `review.waived` 占位拒绝提示与 `cleared`/`adjudicated` 原语义 | `Waiver.test_waiver_requires_nature_review`（正例）、`Waiver.test_waiver_bound_to_finding_hash`（漂移拒）、`test_m10_debt`（C-34：占位拒、未登记 `E_SEGMENT_TAMPERED`、已登记畸形 `E_LEDGER_SCHEMA`） |

---

## 3. 自证命令与退出码（合同 §5 全部 13 项，均以 `$env:PYTHONPATH='F:\codist\src'` 执行）

| # | 对应编号 | 命令 | 退出码 | 结果摘要 |
|---|---|---|---|---:|
| 1 | C-20 | `py -X utf8 -m unittest tests.test_m10_waiver.Waiver.test_waiver_requires_nature_review` | `0` | Ran 1 test in 0.195s — OK |
| 2 | C-21 | `py -X utf8 -m unittest tests.test_m10_waiver.Waiver.test_affects_project_cannot_be_waived` | `0` | Ran 1 test in 0.284s — OK |
| 3 | C-22 | `py -X utf8 -m unittest tests.test_m10_waiver.Waiver.test_green_gate_still_required` | `0` | Ran 1 test in 0.450s — OK |
| 4 | C-23 | `py -X utf8 -m unittest tests.test_m10_waiver.Waiver.test_waiver_bound_to_finding_hash` | `0` | Ran 1 test in 0.294s — OK |
| 5 | C-24 | `py -X utf8 -m unittest tests.test_m10_waiver.Waiver.test_report_has_three_columns` | `0` | Ran 1 test in 0.415s — OK |
| 6 | C-25 | `py -X utf8 -m unittest tests.test_m10_waiver.Waiver.test_waiver_has_no_expiry` | `0` | Ran 1 test in 0.115s — OK |
| 7 | C-33 | `py -X utf8 -m unittest tests.test_event_payload_shapes tests.test_ledger_core_closure tests.test_arch_schema_versions` | `0` | Ran 47 tests in 0.428s — OK |
| 8 | C-34 | `py -X utf8 -m unittest tests.test_m10_debt tests.test_m10_repair` | `0` | Ran 21 tests in 25.340s — OK |
| 9 | C-35 | `py -X utf8 -m unittest tests.test_m10_waiver` | `0` | Ran 6 tests in 1.457s — OK |
| 10 | 回归 | `py -X utf8 -m unittest tests.test_m10_rituals tests.test_m10_tolerance tests.test_gate_decoupling` | `0` | Ran 22 tests in 3.038s — OK |
| 11 | 图纸检 | `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` | `0` | `pass` |
| 12 | 架构检 | `py -X utf8 -m codist.arch check arch/ARCH-0001.md` | `0` | 仅 4 条既有告警，0 阻断 |
| 13 | 棘轮余量 | `py -X utf8 -m codist.arch headroom` | `0` | 六文件均 ≥ 0 剩余（见下） |
| 14 | 独立评审 | `py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0057/T09/review-task.md --out dispatch/DRW-0057/T09/astra-r1.md --model gpt-6.2-astra --effort high --timeout 300 --retries 2` | `0` | `verdict: fail`（6 P1 + 4 P2，288s，6041 字节） |

`codist.arch headroom` 实测输出（相关 6 行）：

```text
src/codist/closure.py: 1499 (remaining: 1, default_remaining: 200)
src/codist/closure_debt.py: 398
src/codist/closure_model.py: 922 (remaining: 8, default_remaining: 200)
src/codist/drawing.py: 1671 (remaining: 9, default_remaining: 200)
src/codist/ledger_core.py: 1163 (remaining: 7, default_remaining: 200)
src/codist/ledger_shapes.py: 619 (remaining: 1, default_remaining: 200)
```

---

## 4. 六个源码文件行数表

| 文件 | 本班前 | 本班后 | 净变化 | 棘轮上限 | 剩余 | 备注 |
|---|---:|---:|---:|---:|---:|---|
| `src/codist/ledger_core.py` | 1104 | 1163 | +59 | 1170 | 7 | **超出 D-40「净增 ≤ 4」**（P2-4） |
| `src/codist/ledger_shapes.py` | 580 | 619 | +39 | 620 | 1 | 仅剩 1 行，无法容纳 P1-2 |
| `src/codist/closure.py` | 1469 | 1499 | +30 | 1500 | 1 | 仅剩 1 行，无法容纳 P1-4/P1-5/P2-1 |
| `src/codist/drawing.py` | 1648 | 1671 | +23 | 1680 | 9 | 仅剩 9 行，无法容纳 P1-3 |
| `src/codist/closure_model.py` | 899 | 922 | +23 | 930 | 8 | 可容纳 P2-2 |
| `src/codist/closure_debt.py` | 389 | 398 | +9 | 400 | 2 | 仅剩 2 行，无法容纳 P1-6 |

---

## 5. 给督导的可执行 `propose(repair)` 方案

建议通过单次精确 repair 授权（同时清零全部 6 P1 + 4 P2，无须大抬存量文件锚点）：

1. **新增 1 个 `domain` 层纯模块 `src/codist/evidence_waiver.py`（≤ 400 行，走 `arch.module.provisional` 登记到 `domain` 层）**：
   - 因位于 `domain` 层，`ledger_store`（`io`）、`closure_model`（`domain`）、`closure`（`service`）、`drawing`/`closure_debt`（`cli`）均可合规依赖，零 R2 越层；
   - 集中承载：不可豁免硬清单（含 `E_ARCH_RATCHET` / `E_ARCH_LAYER_IMPORT_OVERDUE` / `E_ARCH_CLOCK_READ` 等 R1 限期债码）、第二步授权对 `review_id`/`review_digest`/`rerun_digest` 的强绑定、`decision_by` 自授权派生、P0/P1 计数必填零校验、最新已注册版本匹配（未注册 fail-closed）、原债 `row` 派生完整制品与 `finding_code`（清零 P1-2、P1-4、P1-6、P2-4，且把 `ledger_core.py` 退回 **≤ +4 行**）。
2. **把 `src/codist/ledger_store.py` 纳入写集**（现有余量 138 行，407/545，只需约 +6 行）：
   - 在 `Ledger.append` 锁内为 `evidence.waived` 加载 `predecessors` 并调用 `evidence_waiver` 复核两步授权、独立评审前件与封套 `object` 一致性（清零 P1-1）。
3. **小幅补充 `closure.py` / `drawing.py` / `ledger_shapes.py` 余量（可选，若新建 `evidence_waiver.py` 后各自只留薄接线则预计各只需 +10~15 行）**：
   - `drawing.py` 锁内执行宿主当前树绿门复跑 + 读取评审原件（清零 P1-3）；
   - `closure.py` 锁内重核账本头/授权撤销防 TOCTOU + 文本/JSON/digest 三栏统一（清零 P1-5、P2-1）；
   - `closure_model.py` 复用 `command_passed`/`isolation_violation`（清零 P2-2）；
   - `tests/test_m10_waiver.py` 补齐真实文件变更、注册入口、旧绿收据、评审原件消失与提交竞态反例（清零 P2-3），随后复跑全部 13 项自证与 `gpt-6.2-astra` 复审至 `verdict: pass`。

---

## 6. 未做的事

- 未修改 `src/codist/ledger_store.py` 或任何写集外文件；未新建未授权的 `src/codist/evidence_waiver.py`；
- 未改动 `review.waived` 到期必填语义或 `finding.adjudicated` v1 解释；未改动历史基线常量；
- 未触碰真实账本、图纸、ARCH、`reviews/`、`docs/`；未写 Git；未注册；
- 未在未解决 6 P1 + 4 P2 的情况下宣称完成或伪造复审通过。
