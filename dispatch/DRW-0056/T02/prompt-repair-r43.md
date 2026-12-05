# DRW-0056/T02 · R43 施工合同（按 R42 独立调查一次性收敛六条 P1）

本班职责：把 **`dispatch/DRW-0056/T02/investigation-r42-result.md` §2 的“单一核算”** 落地成代码，
让“签发 `.raw` 读取凭据所需的全部事实”只在一处判定。**先通读该文件 §1–§6**，按它的顺序做。

图纸 `DRW-0056` **rev5**（已注册，交付物 D-11 = `src/codist/doc_receipt_binding.py`），
ARCH **rev70**（已注册，该模块已登记为 planned）。仓库根：`F:\codist`。工作树当前是干净的。

## 0. 环境（照抄）

```powershell
cd F:\codist
New-Item -ItemType Directory -Force -Path F:\codist\.tmp | Out-Null
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='src'
E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run
```

不设 `TEMP`/`TMP` 会看到成片 `PermissionError [WinError 5]`（沙箱拒绝 `os.link`/`os.replace`），
**不是产品缺陷**，不要修；这类红由督导在真实 shell 复跑判定。

## 1. 本轮只做调查方案的第 1、2 步

| 步骤 | 内容 | 出处 |
|---|---|---|
| **第 1 步** | 先在测试里用**真实生产包的副本**构造“单一矛盾”用例，分别对独立入口与前驱入口，分别记录：签发次数、规范 `.raw` 读数、finding 路径、派发数。新用例应先红。 | 调查 §5 步骤 1 |
| **第 2 步** | 新增 `src/codist/doc_receipt_binding.py`，把宿主绑定、三方身份（**含收据顶层 `type`**）、权威 pins、材料映射、规范快照地址的判定收进**一个**核算函数；两入口同批切换为“只取得成功对象或具体拒因”。 | 调查 §2、§5 步骤 2 |

**第 3 步（材料派生去重、调用方与历史迁移）不在本轮**，不要顺手做。

## 2. 硬性设计约束（来自调查，不要改大）

1. 新模块**不 import `review_checks`**、**不接收裸 reader**、**不做磁盘 I/O**；由调用方把事实传进来。
2. 返回值：只有全部必需事实明确且一致才返回私有构造的**不可变** `SealedBytes`；否则返回具体拒因
   （缺依据 / 绑定冲突 / 元数据不可读都阻断，执行重放对外仍用 `E_REVIEW_RECORD_STALE`）。
3. **不许**用可修改字典或外传的“已验”布尔量跳过签发；`.raw` 只能通过已签发对象读取。
4. 退役清单（同一次切换里删，不得留双路径）：`_prior_seal`、`seal_prior_bytes` 裸三元组工厂、
   `_preflight_exec_materials` 与 `_check_exec_binding` 里各自那套宿主/身份/材料判断、
   `_verify_prior_node` 里 1670 处的字典 reader 回灌。
5. 合法用例必须继续合法：无上游 PRD（空 pin 由 PRD 规则确证）、缺 PRD pin 的 ARCH **仍拒**、
   合法 baseline ARCH、只有摘录的非执行重建、缺 `.raw` 与 `.raw` 读故障的分流、
   历史多代继承。逐条见调查 §4。
6. P1-5：规范键由生产端命名函数推导（`reviews/evidence/{id}.rev{rev}.{sha[:12]}/snapshots/{sha}.raw`），
   生产与消费**共用同一个命名函数**；错地址即使字节相同也必须拒。
7. P1-3：无会话时“声明为空”不构成权威，必须从同版机器块/注册事实确证；确证不了就拒。

## 3. 授权范围（只有这些可以改测试）

1. **P1-1 的契约收紧**（调查 §4 末行判为“契约该收紧”）：允许把 `tests/test_doc_review_run.py`
   约 6667–6681 的正例改成**传入宿主独立保留的 exec 字节摘要**，并新增“省略/置坏/换错摘要 → 拒且 `.raw` 零读”用例。
   这是**收紧**，不是放宽；改完在报告里逐条列明改了哪几行。
2. 步骤 1 允许新增用例。
3. 其余断言**一律不许改**。若发现某条断言与图纸/调查冲突，停手写 `blocked-r43.md` 交督导裁定。
4. 负例夹具若因新门提前失败而“假绿”，按调查 §6 重绑成真实生产命名/真实宿主锚，
   使预期篡改成为**唯一**矛盾；在报告里点名每个重绑的夹具与证明它到达目标点的方式。

## 4. 预算（复量，不许压行/删注释/抬上限）

| 文件 | 现状 | 上限 |
|---|---|---|
| `src/codist/doc_receipt_binding.py` | 新建 | **400** |
| `src/codist/review_checks.py` | 1808 | **1817**（净增 ≤0） |
| `src/codist/doc_delta.py` | 390 | 400 |
| `src/codist/doc_snapshot.py` | 372 | 400 |
| `src/codist/doc_review.py` | 367 | 400 |
| `src/codist/doc_facts.py` | 391 | 400 |
| `src/codist/doc_materials.py` | 399 | 400 |

净增不够就把退役段的删除量拿来抵。**禁止**一行多语句、禁止删解释性注释/文档串、禁止改预算断言或 `arch/ratchet.json`。

## 5. 硬规矩

1. 不动账本、图纸、ARCH、`reviews/`、`arch/REGISTRY.json`；不 commit；不跑 `arch register`。
2. 不碰 `src/codist/dispatch.py`、`submit.py`、`tests/test_m10_cross_dispatch.py`（0058 在途，已退基线）。
3. 不许跳过测试、标记 expected-failure、或加“只为过测试”的特判。
4. 每项最多试 2 次；不成就写 `blocked-r43.md`（哪条断言/哪个函数、试过什么、下一步）。
5. 不开宿主 Goal / Stop-Hook。

## 6. 收口判据

| 判据 | 要求 |
|---|---|
| 文档评审 | `tests.test_doc_review_run` → `Ran 38 tests … OK`（含新增用例） |
| m6 | `tests.test_m6_review` → 66 OK |
| 5 组回归 | `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` → 93 OK |
| 分层 | `E:\python\python.exe -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → exit 0（该模块 planned 落盘会出 `W_ARCH_PLANNED_MATERIALIZED` 告警，**告警可接受**，转正在下一轮） |
| 空白 | `git diff --check -- src/codist tests` → exit 0 |

## 7. 本轮自评审（全绿之后，不许跳过）

```powershell
E:\python\python.exe -X utf8 scripts/review.py --prompt-file dispatch\DRW-0056\T02\review-task-r43.md --out dispatch\DRW-0056\T02\astra-r43.md --model gpt-6.2-astra --effort high --repo .
```

自评审提示词由你写：说明改动范围、要审的点（是否真的只剩一处判定、有没有漏掉的绕过路径、
P1-1 的契约收紧是否只收不放、退役后有无双路径、预算是否靠压行达成）、“只读、不要跑测试套件”。
**P0/P1 必须修到 0**；P2 逐条说明。评审落盘后才写报告。

## 8. 报告（`dispatch/DRW-0056/T02/report-r43.md`，首行 `STATUS: done`）

1. 结论一行：38/66/93 是否全绿、评审 P0/P1/P2 计数。
2. 步骤 1 的新用例清单：每条“单一矛盾”是什么、期望 finding 路径、`.raw` 读数、签发次数。
3. 步骤 2 的核算接口：函数签名、入参事实来源、返回值、拒因分类；**逐条**对应调查 §4 的合法用例怎么走。
4. 退役清单：删了哪些函数/分支（行号），为什么这等于“无第二判定点”。
5. P1-1 契约收紧的具体改动（原断言 → 新断言）+ 新增的零读断言。
6. 预算复量（七个文件行数）+ 收口判据的命令尾部输出 + 自评审输出路径。
7. 明确：未改账本/图纸/ARCH/reviews、未 commit、未碰 0058 文件。
