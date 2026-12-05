# DRW-0057 / T09 施工合同：AC-211 性质豁免（`evidence.waived`）全量交付

**背景（2026-12-01T15:30 实测）**：T06 首轮 `propose(repair)`（`dispatch/DRW-0057/T06/report.md`）报了两个硬事实，督导已按账本落实：

1. **打红面**：登记 `evidence.waived` 会同时打红 4 个写集外契约测试——`tests/test_event_payload_shapes.py`（`GOOD` 正例表与畸形反例）、`tests/test_ledger_core_closure.py`（历史基线差集）、`tests/test_arch_schema_versions.py`（闭集计数 46）、`tests/test_m10_debt.py`（拿 `evidence.waived` 当“未登记类型”反例）。**这 4 个文件已经进你的写集**，但只许按“登记新增事件”的最小改动同步，不许改历史基线。
2. **棘轮余量**：督导已记 4 笔 `ratchet.allocated`（seq 1548–1551）：`ledger_shapes` 620、`closure` 1500、`drawing` 1680、`closure_model` 930；`ledger_core` 现有余量 66、`closure_debt` 默认上限 400。**额度就在这里，不许再抬**。

T09 承接 T06 的全部 AC-211 写权（T06 已冻结）。做完写 `dispatch/DRW-0057/T09/report.md`。

## 0. 先读

1. `drawings/DRW-0057.md`（rev5）的 T09 段：C-20…C-25、C-33、C-34、C-35、D-40…D-50、写集与 `must_not`。
2. `prd/PRD-0001.md` 的 **AC-211 c1–c6 原文** 与 **REQ-185**（`py -X utf8 run/m11/show_m10a_contracts.py` 可直接打印）。
3. `dispatch/DRW-0057/T06/report.md`：上一班实测的四条打红面与行数实情。
4. 现有实现：`ledger_core.EVENT_TYPES`/`allowed_roles()`、`ledger_shapes.SHAPES`、`ledger_store.append` 的 payload 校验路径、`closure.py` 的报告与 digest、`closure_model.summary_entries`/`evidence_digest`、`drawing.py` 的注册与关图门、`closure_debt._disposition`（`waived` 分支现在是明文硬拒）。
5. `tests/test_m10_debt.py`（T03 写的 AC-223 消费者）与 `tests/test_m10_waiver.py`（你要新建）。

## 1. 写集与行数上限（超上限即违例）

| 文件 | 当前 | 上限 |
|---|---:|---:|
| `src/codist/ledger_core.py` | 1104 | 1170（余 66） |
| `src/codist/ledger_shapes.py` | 580 | 620（额度 1548） |
| `src/codist/closure.py` | 1469 | 1500（额度 1549） |
| `src/codist/drawing.py` | 1648 | 1680（额度 1550） |
| `src/codist/closure_model.py` | 899 | 930（额度 1551） |
| `src/codist/closure_debt.py` | 389 | 400 |
| `tests/test_m10_waiver.py` | 新建 | 无上限 |
| `tests/test_event_payload_shapes.py` | — | 只加 `evidence.waived` 相关项 |
| `tests/test_ledger_core_closure.py` | — | 只加增量差集一项 |
| `tests/test_arch_schema_versions.py` | — | 只改计数与一条 assertIn |
| `tests/test_m10_debt.py` | — | 只改“未登记类型”那条反例 |

**不许动**：`review.waived` 到期必填语义、`finding.adjudicated` 的 v1 解释、真实账本、图纸、ARCH、`reviews/`、`docs/`、其它测试。

## 2. 要交付的行为（AC-211 c1–c6）

- **c6 事件与形状**：`EVENT_TYPES` 登记 `evidence.waived`；`allowed_roles` 只给 supervisor；`ledger_shapes` 登记严格深形状，至少含绑定（finding code + `artifact{kind,id,rev,hash}` + `finding_hash`）、`review_id`、`decision_by`、`authorization_seq`、评审与宿主复跑摘要；**拒绝 `expires_at`**、拒绝多余键、拒绝越权角色。
- **c1 两道授权**：性质评审授权 ≠ 豁免授权，缺任一步即拒；只给一步也拒。
- **c2 不可豁免**：`affects_project` 不可豁免；并逐一拒绝：绿门/AC 红、永久负例失效或拒绝码错、断言被跳过删改、P0/P1 未解、原证不可读或造假、无有权替代事件、继任未受理或未承接全部义务、账本/签名/权限完整性故障。
- **c3 绿门仍在**：即使 `discipline_only`，当前树绿门红也不得关图。
- **c4 哈希绑定与漂移**：绑定制品哈希 + `finding_hash` + 评审/宿主复跑摘要；锁内复核当前输入与授权，漂移即失效。
- **c5 报告单列**：`closure` 报告与 digest 三栏分立（verified / 豁免 / R1 限期棘轮例外）；豁免带原 finding、`review_id`、决定人、授权 seq，**不计 verified**；`closure_model.evidence_digest` 的白名单纳入这些字段（不吞原 finding）。
- **D-44 债务消费**：`closure_debt` 里新增 `waive_decision()` 作为豁免裁决的单一入口，`_disposition` 的 `waived` 分支改调它；`cleared`/`adjudicated` 分支语义不变。

## 3. 测试（`tests/test_m10_waiver.py`）

类名必须是 `Waiver`，六个方法名逐字：

1. `test_waiver_requires_nature_review`（c1）
2. `test_affects_project_cannot_be_waived`（c2）
3. `test_green_gate_still_required`（c3）
4. `test_waiver_bound_to_finding_hash`（c4）
5. `test_report_has_three_columns`（c5）
6. `test_waiver_has_no_expiry`（c6）

每条都要：断言**具体拒绝码**、断言**零副作用**（事件数 / 段与 `HEAD.json` 字节不变），并给出能杀死“改坏了”的变异的断言（例如：把两步授权合并 → c1 红；把 `affects_project` 放行 → c2 红；豁免计入 verified → c5 红；允许 `expires_at` → c6 红）。

## 4. 四个契约测试怎么改（只许最小同步）

- `tests/test_event_payload_shapes.py`：`GOOD` 补 `evidence.waived` 最小合法正例；对“带 `expires_at` / 缺绑定”的畸形事件断言 `E_LEDGER_SCHEMA`；既有 46 类的一个字节不动。
- `tests/test_ledger_core_closure.py`：增量差集补 `"evidence.waived"`；`LEGACY_EVENT_TYPES` 一字不改。
- `tests/test_arch_schema_versions.py`：闭集计数 46 → 47，并追加 `assertIn("evidence.waived", EVENT_TYPES)`。
- `tests/test_m10_debt.py`：`test_unregistered_waiver_fails_real_reader` 改用真未登记类型（如 `evidence.unknown_waiver`）证明“未登记”；另加一条“已登记但畸形报 `E_LEDGER_SCHEMA`”。AC-223 的其它断言不动。

## 5. 必须自证（命令 + 退出码贴进 report）

1. `{python} -m unittest tests.test_m10_waiver.Waiver.test_waiver_requires_nature_review`（C-20）
2. `{python} -m unittest tests.test_m10_waiver.Waiver.test_affects_project_cannot_be_waived`（C-21）
3. `{python} -m unittest tests.test_m10_waiver.Waiver.test_green_gate_still_required`（C-22）
4. `{python} -m unittest tests.test_m10_waiver.Waiver.test_waiver_bound_to_finding_hash`（C-23）
5. `{python} -m unittest tests.test_m10_waiver.Waiver.test_report_has_three_columns`（C-24）
6. `{python} -m unittest tests.test_m10_waiver.Waiver.test_waiver_has_no_expiry`（C-25）
7. `{python} -m unittest tests.test_event_payload_shapes tests.test_ledger_core_closure tests.test_arch_schema_versions`（C-33）
8. `{python} -m unittest tests.test_m10_debt tests.test_m10_repair`（C-34）
9. `{python} -m unittest tests.test_m10_waiver`（C-35，整模块）
10. 回归不许红：`{python} -m unittest tests.test_m10_rituals tests.test_m10_tolerance tests.test_gate_decoupling`（AC-219 / 入口容差 / 码表的证人）
11. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass
12. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0
13. `py -X utf8 -m codist.arch headroom` → 上表六个文件都不得出现负剩余；把相关行贴进 report

**跑全量套件不是你的活**，督导会跑。

## 6. 硬约束

- 不许 `skip` / `expectedFailure` / 弱化既有断言；不许只断言“抛了异常”。
- 不许抬锚（额度已登记）；不许改历史基线常量。
- 不许伪造证据文件、不许读真实账本、不许写 Git、不许注册。
- **超出写集的改动先停下问**，不许先改再报。
- 证据纪律：每条结论指向可重跑命令与真实输出；评审起不来写 `review: unavailable (<错误摘要>)`，不许伪造结论。

## 7. 评审与回执

- 评审自己发起（`py -X utf8 scripts/review.py --prompt-file <review-task.md> --out <out.md> --model gpt-6.2-astra --effort high`）；通道故障只许标 unavailable。
- 回执 `dispatch/DRW-0057/T09/report.md`：按 c1–c6 + 债务消费逐条写“改在哪一行 → 为什么满足契约 → 哪条用例杀死变异”，再贴命令与退出码、六个文件的行数表、未做的事；卡住写清卡在哪条规则的哪个对象。
