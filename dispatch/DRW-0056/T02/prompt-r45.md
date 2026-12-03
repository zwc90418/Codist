# DRW-0056/T02 · R45 施工合同（调查第 3 步：材料派生去重 + 调用方与历史迁移）

本班职责：完成图纸 rev5 对 T02 的最后一条约束——**「`review_checks` 与 `doc_delta` 只适配事实与错误路径，
不得各自决定『哪些事实必须取得』」**。第 1、2 步已在 R44/R44f 落地并全绿（43/66/93），本轮只做**去重与迁移**，
不新增语义、不改判据。

先读：`dispatch/DRW-0056/T02/investigation-r42-result.md` §3（退役清单）、§5 第 3 行（本步的行数与验收）、
§6（最可能误杀的报告）。当前树：HEAD `2ab9d3d6`（R46 已修 3 条 P1 + 1 条 P2），工作树应干净。

## 0. 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
```

## 1. 要做的事（按函数定位，行号会漂移）

| # | 目标 | 判据 |
|---|---|---|
| 1 | `_replay_upstream_lines` 与 `_verify_prior_node` 里**同一组上游被二次求值**的分支（读后重新推导 pins/材料/展示行） | 只保留一次求值：签发器给出的清单即权威，重放直接消费；删掉重复比较与兜底派生 |
| 2 | `_verify_prior_node` 的**字典 reader 回灌**（若有残留） | 删净；`read_prior_bytes` 是唯一实际读点 |
| 3 | `document_receipt_inputs` 里**从收据兜底取 pins** 的分支 | 改为从权威事实派生一次（同版机器块 / 注册事实 / 确认事件），兜底分支删除 |
| 4 | `_check_prior_inputs` 的 `node is None and not findings` 缺件推断 | 换成“已签发且规范键实读不存在”的结果，三种情形显式映射：**未供前报 / 前置拒绝 / 真缺件**，不许再靠“没 findings”推断 |
| 5 | `doc_delta` 中仍残留的 `same_exec_artifact` / `preflight_exec_materials` 之类**自报清单建字典**的派生 | 用权威快照生成应有行再严格比较；两套自报字典的代码删除 |

**不许**改判据、不许改错误码与 finding 路径（除 #4 中原本就靠推断的那三种情形需要**显式化**，其余一律不动）。

## 2. 预算（硬顶，不许压行/删注释/抬上限）

| 文件 | 现 | 硬顶 | 本轮要求 |
|---|---|---|---|
| `review_checks.py` | **1814** | **1817** | **只剩 3 行**：本轮必须净减（目标 −5～−15），任何新增都要先用删除抵扣 |
| `doc_receipt_binding.py` | **392** | 400 | 只剩 8 行；可承接搬入，但先算清楚 |
| `doc_materials.py` | 375 | 400 | +25 余量；R46 已搬出 27 行 |
| `doc_facts.py` | 391 | 400 | +0～+5（必需种类规则集中到这里） |
| `doc_delta.py` | 369 | 400 | Δ0 或净减 |
| `doc_snapshot.py` | 370 | 400 | Δ0 |
| `doc_review.py` | **400** | 400 | **Δ0**（只许等价改写） |

## 3. 收口判据（落 `run/r45/` 新证据）

| # | 命令 | 判据 | 证据 |
|---|---|---|---|
| C-1 | `-m unittest tests.test_doc_review_run` | 47 OK（本轮若新增断言则 ≥48） | `run/r45/01-doc.out` |
| C-2 | `-m unittest tests.test_m6_review` | 66 OK | `run/r45/02-m6.out` |
| C-3 | `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 93 OK | `run/r45/03-regression.out` |
| C-4 | `-m codist.arch check arch/ARCH-0001.md --root .` | exit 0（两条预期告警） | `run/r45/04-arch.out` |
| C-5 | `git diff --check -- src/codist tests` | exit 0 | `run/r45/05-diff-check.out` |
| C-6 | 八文件行数 | 全在硬顶内且满足 §2 | `run/r45/06-budgets.out` |

C-1 全文已覆盖调查 §5 第 3 行列出的那些用例（完整分片重放、确认里程碑、图纸投影、等价换钉、历史事实、
读取计数、缓存），**不需要**单独点名；但报告里要写清“哪些用例覆盖了哪一条迁移”。

## 4. 硬规矩

1. 不 commit、不动账本/图纸/ARCH/`reviews/`/`arch/REGISTRY.json`、不跑 `arch register`。
2. 不碰 `dispatch.py`/`submit.py`/`tests/test_m10_cross_dispatch.py`。
3. 新增/修改断言只允许在**等价迁移**处（断言跟到新所有者），不许放宽既有安全断言。
4. 先红后绿的证据：迁移前把“重复求值”的当前行为记进 `run/r45/00-before.out`（如读次数/签发次数）。
5. 每项最多试 2 次；不成就写 `blocked-r45.md`（哪一项、试过什么、你判断是判据问题还是实现问题）。
6. 不开宿主 Goal、不宣布“已通过评审”。

## 5. 报告（`dispatch/DRW-0056/T02/report-r45.md`，首行 `STATUS: done`）

1. 五项目标逐条：旧行为 → 删了什么（函数/分支）→ 谁接手 → 哪条用例证明等价。
2. 行数表（八文件）+ C-1…C-6 命令尾部输出。
3. **未做清单**：明确哪些重复派生**故意保留**及理由（例如“摘录重建仍需展示信息”）。
4. `## 自评审状态`：P0/P1 待评（审计通道由督导在 codex 额度恢复后以 `gpt-6.2-astra` 发起）；你没有跑评审。
