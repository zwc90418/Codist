# 施工：DRW-0056 / T02「文档执行与逐项证据」

你是施工 worker（agy `gemini-4-neon-high`，high，工作区 `F:\codist`）。图纸 **DRW-0056 rev1**，T02 已激活（本提示由督导在 T01 受理后发出）。

## 要做的事（一句话）

新建 `src/codist/doc_review.py`（service，硬顶 400，目标 200–320）：一次读入候选字节、登记快照身份，按类型把正文/确定性分片、上游材料与机器事实送进对应既有 rubric 的只读请求，取回结构化答卷；**宿主本地逐项判 coverage**（模型只答给定键/判断/理由/材料内证据位置），逐项证据分片、真实退出收据、失败落点与切换接缝。`review.py` 本任务**不写**（T03 接线）。

## 先读（只读）

1. `drawings/DRW-0056.md` 的 **T02** 块：`D-01…D-05`、4 个 step（C-01…C-04）与 `must_not`、`done_when`。
2. 散文 `dispatch/DRW-0056/DRW-0056.rev1.md` §T02 与 §回填与退役计划。
3. `prd/PRD-0001.md` 的 `REQ-208`/`AC-234` 原文（逐字）。
4. 现状：`src/codist/review_transport.py`（T01 交付的 `run_readonly`/`TransportIO`）、`src/codist/review_channel.py`（`review_once`/`readonly_transport`）、`src/codist/review_rubric.py`（四类文档 rubric 已存在）、`src/codist/review_model.py`、`src/codist/milestones.py`、`src/codist/review_checks.py`。
5. `dispatch/M10/investigation-doc-review.md`（最小改法与预算）。

## 关键约束（违反就退工）

1. **候选身份共用**：候选字节只读一次；scope/pins 与注册端共用同一解析（PRD 全量 REQ/AC；ARCH 变化范围与上游 pin；图纸任务/traces/pins；里程碑计划 REQ 并集与候选下一版）。`doc_review` **不得**反向 import 消费门（`review_checks`）；由调用者注入 scope/pins。
2. **逐项本地判**：模型只答给定项目键、判断、理由与**材料内**证据位置；宿主核对快照、证据位置与 rubric，逐项记 `covered`/`missing` 及原因；四个顶层覆盖数组**只投影 covered**。未知键、重复键、漏答、伪造位置、任一应审项未覆盖 → 拒绝。
3. **delta 继承**：只继承与自身快照匹配的前版独立收据、且项与相关输入未变的覆盖并保留来源；消费切片经验证等价时不得只因 pin 换版而拒。
4. **真实收据**：每次真实尝试记序号、通道、provider/model、请求哈希、终态、实际退出码、答卷哈希；**未取得退出码记 null 并写原因**，不补 0。主报告只绑定摘要与哈希且 ≤64 KB；超容量确定性分片并验证全部收据，不截断冒充全量。
5. **失败不冒充**：服务返回成功候选或 fail 及独立失败落点，**不发布正式报告**；提供只接受宿主受信生效状态的切换接缝（T03 接线）。
6. **行数**：`doc_review.py` ≤400；`review_model.py` ≤616、`milestones.py` ≤948、`review_checks.py` ≤1817（三者净增 ≤0）；`review.py` 零改动。超了停手报数。
7. 不新增事件类型、不写账本、不写 `arch/**`/`prd/**`/`drawings/**`/`reviews/**`/`dispatch/**`、不碰 `review_transport.py` 的既有导出语义（可加适配但不得改签名）、不碰并行图写集（`closure*`/`supervisor_*`）。

## 要新建/修改的测试

`tests/test_doc_review_run.py` 里补 4 条方法（逐字）：

- `test_scope_is_local_and_missing_one_ac_fails`
- `test_unknown_duplicate_or_forged_evidence_rejected`
- `test_delta_coverage_needs_prior_evidence`
- `test_sharded_receipts_rebuild_coverage_within_size`

离线、注入 runner 替身；覆盖：模型自报全覆盖但漏一项 → 只投影 covered 且注册门拒绝；重复/越界键与错引证据位置同拒；delta 继承两种反例；分片后主报告 ≤64 KB 且收据可重建全量。

## 写集

`src/codist/doc_review.py`（新）、`src/codist/review_model.py`、`src/codist/milestones.py`、`src/codist/review_checks.py`、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。

## 必须自证（命令 + 退出码 + 输出贴进 report）

```
py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_scope_is_local_and_missing_one_ac_fails       # C-01 -> 0
py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_unknown_duplicate_or_forged_evidence_rejected  # C-02 -> 0
py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_delta_coverage_needs_prior_evidence            # C-03 -> 0
py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_sharded_receipts_rebuild_coverage_within_size   # C-04 -> 0
py -X utf8 -m unittest tests.test_doc_review_run                                                                  # 四类文档 + 传输前置全部 -> 0
py -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path                                       # 回归 -> 0
py -X utf8 -m unittest tests.test_review_model tests.test_milestones                                               # 回归 -> 0（模块名若不匹配就换成实际存在的）
py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .                                                        # -> 0
py -X utf8 -m codist.arch headroom --root .                                                                       # 写集内无负剩余
(Get-Content src/codist/doc_review.py).Count   # ≤400
git diff --check
```

## 停止线

- 写集外文件 → 停手。
- 行数超顶 → 停手报数。
- 需要改 `review.py`、`review_transport.py` 导出语义或既有 rubric 才能绿 → 停手（T03 范围）。

## 评审与回执

- 自评审（只读、不跑套件）：`py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0056/T02/review-task-r1.md --out dispatch/DRW-0056/T02/astra-r1.md --model gpt-6.2-astra --effort high --timeout 2400`
- `verdict: pass` 之前只写 `dispatch/DRW-0056/T02/blocked.md`；pass 后写 `report.md`（首行 `STATUS: done`）：①结论 ②coverage 投影与分片/收据结构 ③C-01…C-04 与回归退出码 ④五个文件实测行数 ⑤剩余风险。
- 不要写账本、不要改图纸、不要 git commit。
