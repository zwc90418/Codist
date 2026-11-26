# 本班职责：让代码评审报告能成为「放行依据」（coverage 与独立性缺省为空的病根）

## 现象（机器督导实跑，非猜测）

`DRW-0027/T01` 的 worker 跑完全流程、产出 `reviews/D-9f632927cd7644be98c81f615b585bde.json`，
`conclusion=pass-with-notes`、三栏 `accepted`、`P0=0/P1=0/P2=0/P3=1`，`codist.review check` 也返回 `records=ok`。
但督导验收时被自己的判据拒掉：

```
supervisor.wake.rejected  E_FIELD_MISSING: /coverage:
coverage 四个面全空：没有覆盖任何锚点/REQ/AC/task 的报告不能放行
```

同一份报告里还有第二个致命项：`reviewer.independence_declared = false`（同样令 `check_release_basis` 拒绝）。

## 根因（我已定位到行）

`src/codist/review.py` 组装这份报告时，把两个字段**写死成「不可放行」的值**：

- L1004 `"coverage": {field: [] for field in review_schema.COVERAGE_FIELDS}` —— 恒空；
- L1012 `"independence_declared": False` —— 恒假；
- L1019 的 brief 自己也写着「coverage 为空、未声明独立性，本报告不作为放行依据」。

而同一份报告 `rubric.lenses` 里其实**已经有**每个 lens 的 `coverage` 段（`review_lenses.py:241` 校验 `biz.coverage` 必填 `req,ac,assertion,evidence`），
通道证明 `reviewer.channel` 里也有 `read_only: "declared"` 与 `provider/model`。也就是说：**事实都在，只是没汇总到顶层。**

## 必须达成（可执行判据）

1. `--type code --task <DRW>/<Tx>` 成功跑完后，报告的顶层 `coverage` 从三栏 lens 的 `coverage` 段**汇总**得到：
   - `req_refs`、`ac_refs` 取各 lens 条目的并集（去重、稳定排序）；
   - `tasks` 至少包含被评审的 `task_id`；
   - `anchors` 从该任务图纸 `traces` 能回指的 PRD 锚点取；取不到就留空，但**不许**因此把另外三个面也清空。
2. `independence_declared` 只有在**能证明独立**时才为 `true`：通道 `read_only` 为 `"declared"`、报告 `role=reviewer`、
   且评审通道的 `provider/model` 与该任务 worker 的通道不同。任一条件不满足就保持 `false`，并在 brief 里写清缺哪一条。
3. `brief` 不再无条件写「不作为放行依据」：改为按实际汇总结果陈述（有几个面、覆盖了哪些 REQ/AC、独立性成立与否）。
4. 复现命令必须让报告通过放行判定：

```
py -X utf8 -m codist.review run --type code --task DRW-0027/T01 \
  --report reviews/RELEASE-PROBE.json --dispatch-id RELEASE-PROBE --self-review-round 1
py -X utf8 -m codist.review check reviews/RELEASE-PROBE.json
```
   → 第二条必须报「可作为放行依据」/`records=ok` 且**不含** `E_FIELD_MISSING /coverage`、不含独立性拒绝。
   （探针跑完把 `reviews/RELEASE-PROBE.json` 删掉，别留脏文件。）

## 写集与行数（这次是硬约束，先看数）

- `src/codist/review.py`：**当前 2101 行，上限 2102**（只有 1 行余量）。你只能**等量替换**那三处写死值 → 改成调用新函数，
  **不许**在这个文件里长出新逻辑。
- `src/codist/review_schema.py`：889 行，上限 976（余量 87）。**新逻辑放这里**，纯函数、可单测：
  例如 `coverage_from_lenses(lenses) -> dict` 与 `independence_from_proof(proof, worker_channel) -> tuple[bool, str]`。
- `tests/test_review_schema.py`（或既有同类模块）加用例；`tests/test_review*.py` 既有断言一字不改。
- 禁改：`dispatch/**`、`drawings/**`、`ledger/**`、`prd/**`、`arch/**`、`docs/**`、`tests/test_layers.py`、`tests/support.py`、`run/**`。
- 需要新模块的话**停手 propose**（那要走 ARCH 增模块流程），先尝试放进 `review_schema.py`。

## 证据命令（落盘 `dispatch/M9/REVIEW-BASIS/run/`）

| id | 命令 | 期望 |
|---|---|---|
| C-01 | 上面那条 `RELEASE-PROBE` 两步 | run 退出 0；check **不含** `/coverage` 与独立性拒绝 |
| C-02 | `{python} -m unittest tests.test_review_schema tests.test_review_channel tests.test_review_debt` | 退出 0 |
| C-03 | `{python} -m unittest tests.test_worker_entry tests.test_code_capability_trace tests.test_capability_claim_binding` | 退出 0（能力基线别被新符号打破） |
| C-04 | `{python} dispatch/M9/gates.py --milestone M8 --no-suite` | 13 条全 `exit=0`，末行 `ALL GREEN` |
| C-05 | `{python} -m unittest discover -s tests -t .` | 全绿（基线 `Ran 3756 tests / OK (skipped=3)`），贴两行 |

## 硬约束

- **不许**为了让探针通过而把 `check_release_basis` 的条件放宽（那是权威判据）；要补的是「事实汇总」，不是「降低门槛」。
- **不许**无条件把 `independence_declared` 设 `true`；证明条件写不出来就保持 `false` 并如实报告。
- 既有评审报告与 `reviews/` 下其它文件一个字节都不要动（除你自己生成的探针）。
- 施工期间不写 Git；自评审 `scripts/review.py --model gpt-6.2-astra`，P0/P1/P2 清零再写报告。
- **注意**：上一轮同类修复的 worker 在 7200s 墙钟上超时（差 60 秒写报告）。全量套件约 24 分钟，
  请**先**把代码与靶向证据做完（C-01..C-04），再跑 C-05，最后立即写 `report.md`；不要把报告留到最后。

## 报告

`dispatch/M9/REVIEW-BASIS/report.md`：`STATUS / CHANGED / EVIDENCE(C-01..C-05，C-01 贴 check 输出) / RULING(四条判据) / REVIEW / NEXT`。
