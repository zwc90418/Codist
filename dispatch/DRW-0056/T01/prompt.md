# 施工：DRW-0056 / T01「抽取共享只读传输」

你是施工 worker（agy `gemini-4-neon-high`，high，工作区 `F:\codist`）。图纸 **DRW-0056 rev1 已注册**（`drawing_hash 8357e21b…`），本任务已激活（`task.activated` seq 1614），`review_transport` 已按 `arch.module.provisional` 挂到 `io`（seq 1616）。

## 要做的事（一句话）

把 `review_channel.py` 里的「选组 / 只读执行 / 回退 / 限量读取」抽成新模块 `src/codist/review_transport.py`，让既有 code 路径与 T02 的文档执行共用一份执行循环；**不改 code 三栏语义**，**T01 不写 `review.py`**。

## 先读（只读）

1. `drawings/DRW-0056.md` 的 **T01** 块：`D-01…D-03`、4 个 step（C-01…C-04）与 `must_not`。逐字按它做。
2. 散文 `dispatch/DRW-0056/DRW-0056.rev1.md` 的 §T01 与 §回填与退役计划。
3. `src/codist/review_channel.py`（1402 行，现状）、`src/codist/review.py`（2090 行，只看 `review_once` 的调用面，不改）、`dispatch/M10/investigation-doc-review.md`（断点与最小改法）。

## 关键约束（违反就退工）

1. `review_channel.py` **净减 25–50 行**（目标 1352–1377）：只迁出执行循环与限量读取，保留 code 包装与既有导出名；`review.py` **一字不改**（它继续经既有 `review_once` 调用）。
2. 新模块 `src/codist/review_transport.py` 目标 70–100 行、**硬顶 400**；分层 `io`；不得 import `service`/`cli`/`adapter`/`agent`（`E_LAYER_EDGE`）；不得反向 import `review_channel`。
3. **行为等价**：code 路径的选组、只读参数、回退顺序、输出限量、退出码语义全部保持；真实退出进版本化收据，**不改顶层 `exits[]` 的业务出口语义**。
4. 探针与真实执行分开：仅探针成功不得当作执行证据；无退出码不得补 0。
5. 不新增事件类型、不写账本、不写 `arch/**`/`prd/**`/`drawings/**`/`reviews/**`/`dispatch/**`、不动 `tests/test_review_channel.py` 既有断言（若必须改，先停手报数）。
6. 不手造 `reviewers.json`；不改既有 rubric；不开宿主 Goal。

## 要新建的测试

`tests/test_doc_review_run.py`，类 `DocReviewRun`，**四个方法名逐字**：

- `test_four_document_types_execute_then_register`
- `test_probe_only_or_empty_answer_fails`
- `test_fallback_records_actual_exits`
- `test_fallback_exhaustion_fails_without_fake_exit`

T01 只证明**传输接缝**（用原生适配器 runner 替身，不发真实外网请求）：实际执行收到只读参数与原题面、限量输出交给解码回调、按序保留多次尝试的真实退出码、无退出码记 null。T03 会把它们扩展到真实 CLI 与注册门；**T01 不得把"四类文档已审"写成通过**，测试文档字符串里写清"传输前置，端到端由 T03 验证"。

## 写集

`src/codist/review_transport.py`（新）、`src/codist/review_channel.py`、`tests/test_doc_review_run.py`（新）、`dispatch/DRW-0056/T01/**`。

禁止：其他 `src/**`、`tests/**`、`ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`、`.codist/**`、Git 写操作。

## 必须自证（命令 + 退出码 + 输出贴进 report）

```
py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_four_document_types_execute_then_register   # C-01 -> 0
py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_probe_only_or_empty_answer_fails            # C-02 -> 0
py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_fallback_records_actual_exits               # C-03 -> 0
py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_fallback_exhaustion_fails_without_fake_exit  # C-04 -> 0
py -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path                                    # 回归 -> 0
py -X utf8 -m unittest tests.test_review_bridge                                                                # 回归 -> 0
py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .                                                     # -> 0
py -X utf8 -m codist.arch headroom --root .                                                                    # 写集内无负剩余
(Get-Content src/codist/review_channel.py).Count   # 贴实测行数（须在 1352–1377）
(Get-Content src/codist/review_transport.py).Count # 贴实测行数（≤400）
git diff --check
```

若回归里有测试转红：先判断真回归还是夹具过期；真回归修实现；夹具过期在回执写清，只改最小处，**不许为了绿放宽断言**。

## 停止线

- 写集外文件 → 停手。
- `review_channel.py` 压不进 1377 → 停手报数（不要继续压行）。
- 需要改 `review.py` 或既有 rubric 才能让测试绿 → 停手（那是 T03 的范围）。

## 评审与回执

- 自评审（只读、不跑测试套件），自己发起：
  `py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0056/T01/review-task-r1.md --out dispatch/DRW-0056/T01/astra-r1.md --model gpt-6.2-astra --effort high --timeout 2400`
- `verdict: pass` 之前只写 `dispatch/DRW-0056/T01/blocked.md`（首行 `STATUS: blocked`）。
- 回执 `dispatch/DRW-0056/T01/report.md`：首行 `STATUS: done`；①结论 ②改了哪些文件与行数（迁出量、净减量）③C-01…C-04 与三组回归的退出码 ④两个模块实测行数 ⑤剩余风险。
- 不要写账本、不要改图纸、不要 git commit。
