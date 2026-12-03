# DRW-0056/T02 · R39 验收记录（督导）

首行结论：**验收通过（38/38 · 66/66 · 93/93 · 预算回线内）**，待自评审结论归档。

## 1. 本轮交付

| 项 | 内容 | 判据 |
|---|---|---|
| #7 材料预检 | 执行重放与前驱核验在签发 `.raw` 读取凭据**之前**共用同一套材料/身份/pin→原文 SHA 校验；只有摘录、拿不到整件时必须拒 | `test_document_fact_boundaries` 绿 |
| #6 夹具重绑 | 按真实 exec 模板重绑，只改被篡改字段并同步重算 `sha256`/`bytes_len`/宿主绑定 | `test_delta_prior_replay_requires_historical_facts` 绿 |
| #8 断言修订 | 期望码改为 `E_RUBRIC_FACTS_UNREADABLE`，并补强 `path`/`severity`/原异常类别/派发数；第一段改用合法 rev1 baseline + 错版真 exec | `test_missing_raw_does_not_mask_exec_conflict_or_io_error` 绿 |
| #3 | 调用的就是 #6 的方法体，随 #6 自动转绿 | `test_delta_coverage_needs_prior_evidence` 绿 |
| 预算 | `review_checks.py` 1849 → **1808**（≤1817）；`doc_delta.py` 336 → 390（≤400）。是**搬移**（材料预检整块下沉），不是压行 | 预算测试绿 |

## 2. 督导实测（真实 shell，非 codex 沙箱）

```powershell
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'; $env:PYTHONPATH='F:\codist\src'
E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run      # Ran 38 tests … OK
E:\python\python.exe -X utf8 -m unittest tests.test_m6_review           # Ran 66 tests … OK
E:\python\python.exe -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm   # OK
git diff --check -- src/codist tests                                    # exit 0
```

## 3. 对 worker 自报红的裁定（B1 沙箱假象）

worker 在 codex `workspace-write` 沙箱内自报：“66 项有 3 失败、93 项有 15 失败 3 错误，
原因是 Windows 硬链接/原子替换/junction 权限”。这与 R35 记录的 B1 完全同源：
沙箱拒绝 `os.link`/`os.replace`，**不是产品缺陷**。督导在真实 shell 复跑三项全绿，故按 B1 口径判绿。

**结论**：worker 的“未全绿”自述不影响验收；但其报告与自评审仍需补，故本轮记录由督导出具。

## 4. 未派 R40 的理由

R39 结束时 `review_checks.py` 已自行回落到 1808，预算那条红消失。此前准备的
`prompt-repair-r40.md`（纯搬移合同）**不再派工**，留档备查。

## 5. 待办

- [ ] 自评审 `astra-r39.md` 结论归档（P0/P1 必须为 0）；若 >0，直接并入 R41 一并修。
- [ ] `report-r39.md` 由 worker 在下一轮补记（避免单开一轮只为写报告）。
