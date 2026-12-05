# REVIEW-BASIS 完工报告

## STATUS

`DONE` — 代码评审报告（`codist.review run --type code --task <DRW>/<Tx>`）已从三栏 lens、图纸 PRD pin 与账本 `dispatch.started` 真实事实汇总顶层 `coverage`、`reviewer.independence_declared`、`conclusion` 与 `brief`，未放宽 `check_release_basis`，C-01..C-05 全部实跑全绿，独立自评审（`gpt-6.2-astra`）r4 `P0=0 P1=0 P2=0 P3=0 VERDICT=pass`，探针文件已清理。

## CHANGED

| 文件 | 变更摘要 | 行数 / 上限 |
|---|---|---:|
| `src/codist/review.py` | 仅将 `run()` / `_run_report()` 传 `events` 并把原 3 处写死值（`coverage`、`independence_declared`、`brief`）与 `conclusion` 等量替换为调用 `review_schema` 与 `review_inputs`；未新增本地逻辑。 | 2099 / 2102 |
| `src/codist/review_schema.py` | 收紧既有注释/换行格式（不改任何既有逻辑、错误码或消息）；新增纯函数 `coverage_from_lenses`、`worker_channel_from_context`、`conclusion_from_findings`、`independence_from_proof`、`run_brief`。 | 974 / 976 |
| `src/codist/review_inputs.py` | io 层新增 `trace_anchors` 与 `_read_prd_block` / `_safe_repo_file`：严格绑定 `drawing.prd`（含重算 `prd_hash`、正整数 `rev`、逐级 reparse-point 检查与严格数组/字符串类型校验）解析 PRD `source_refs` 锚点，任一缺口返回 `()` 且不清空其余三面。 | 136 / 400 |
| `src/codist/review_report.py` | 提取 `_same_run_receipt` 同时用于 `verify_run_evidence` 与 `latest_completed_round`：允许独立签字副本存在，但强制校验不可变运行字段（`schema/type/stage/input/mode/rubric/findings`、`reviewer.channel`）且禁止签字副本将 `fail` 结论洗白为 `pass`/`pass-with-notes`。 | 399 / 400 |
| `tests/test_review_schema.py` | 新建 12 条离线单测与端到端集成测试，覆盖三栏汇总、实际 `dispatch.started` 通道、唯一 `run_id` 绑定、PRD 哈希与 reparse 边界、阻断 finding 自动 `fail` 与签字副本洗白拦截、超长 brief 保留缺失原因。 | 新建 |
| `tests/test_submit_review_report.py` | 仅 L59：因 `coverage` 已按要求汇总非空，`submit.accept_code` 对未声明独立性的原始运行报告的首个拒绝码按 `check_release_basis` 原顺序由 `E_FIELD_MISSING` 变为 `E_CAPABILITY`；`tests/test_review*.py` 既有断言一字未改。 | +1 / -1 |

> 未触碰禁改目录（`drawings/**`、`ledger/**`、`prd/**`、`arch/**`、`docs/**`、`tests/test_layers.py`、`tests/support.py`、`run/**`）及 `reviews/` 下既有报告；未执行 Git 写操作。

## EVIDENCE

| id | 命令 | 结果 | 收据文件与 SHA-256 |
|---|---|---|---|
| C-01 | `py -X utf8 -m codist.review run --type code --task DRW-0027/T01 --report reviews/RELEASE-PROBE.json --dispatch-id RELEASE-PROBE --self-review-round 1` + `py -X utf8 -m codist.review check reviews/RELEASE-PROBE.json` | `run_exit=0`、`check_exit=0`；`reviews/RELEASE-PROBE.json` 与 `dispatch/DRW-0027/T01/review-runs/RELEASE-PROBE` 已删除 | `dispatch/M9/REVIEW-BASIS/run/C-01.out` (`6f98462f898334e7f57aa9c5ab798fd61af3841d6be1b30d7c7f97abe15b0097`) |
| C-02 | `py -X utf8 -m unittest tests.test_review_schema tests.test_review_channel tests.test_review_debt` | `Ran 63 tests in 3.296s / OK` (`exit=0`) | `dispatch/M9/REVIEW-BASIS/run/C-02.out` (`88b63491ab6d7d7e0319662317a4763d3e52a67cdb5cf7a13055b9b50e4b9560`) |
| C-03 | `py -X utf8 -m unittest tests.test_worker_entry tests.test_code_capability_trace tests.test_capability_claim_binding` | `Ran 49 tests in 35.308s / OK` (`exit=0`) | `dispatch/M9/REVIEW-BASIS/run/C-03.out` (`0d9740f6a4278026426c088114a04e120fa1908f0e7ea7c81f2be27bc49b2cb2`) |
| C-04 | `py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite` | 13 条全 `exit=0`，末行 `ALL GREEN` | `dispatch/M9/REVIEW-BASIS/run/C-04.out` (`20cdc2f7ca1d31ab0cc32a4aa39ca5372aed150ab17a5d038e265a679add6395`) |
| C-05 | `py -X utf8 -m unittest discover -s tests -t .` | `Ran 3768 tests in 1695.605s` / `OK (skipped=3)` (`exit=0`) | `dispatch/M9/REVIEW-BASIS/run/C-05.out` (`154515ea5cd911def160746e918d77dd3aeb495c71308fe2b5edd9faa3378e53`) |

### C-01 实跑与 check 输出摘录

```text
=== C-01 step 1: review run ===
review run: type=code artifact=dispatch/DRW-0027/T01/code-bundle.json sha256=aaaf46702bfa2f5bbdfbc2c2d001c7d42eec1264bed1862f8ab5e9b8eb500357 report=RELEASE-PROBE.json
run_exit=0
=== C-01 step 2: review check ===
review check: type=code root=. records=ok
check_exit=0
=== C-01 step 3: inspect release-basis facts ===
coverage: {"ac_refs": ["AC-196/c1", "AC-196/c2", "AC-196/c3"], "anchors": ["codist/2026-11-24-m8c-convergence#01"], "req_refs": ["REQ-170"], "tasks": ["DRW-0027/T01"]}
reviewer: {"by": "codist.review", "channel": {"group_index": 0, "model": "gpt-6.2-astra", "provider": "custom", "read_only": "declared"}, "independence_declared": true, "role": "reviewer"}
conclusion: pass-with-notes
brief: code 评审运行记录：mode=baseline stage=已完工；三透镜作答已校验，coverage 覆盖 4/4 面（REQ:REQ-170；AC:AC-196/c1,AC-196/c2,AC-196/c3），独立性已声明（read_only=declared，role=reviewer，评审 custom/gpt-6.2-astra≠worker），coverage 与独立性已满足（缺带时区 at 时点）。
check_release_basis(raw): [{"code": "E_FIELD_OUT_OF_RANGE", "severity": "block", "path": "/at", "message": "at='unspecified' 不是带时区时点（unspecified 只是运行记录）：不能放行"}]
check_release_basis(with_at): []
cleaned_probe_report=True cleaned_probe_run=True
```

### C-05 末两行

```text
Ran 3768 tests in 1695.605s
OK (skipped=3)
```

## RULING

1. **判据 1（顶层 `coverage` 汇总）**：**PASS**。`coverage_from_lenses` 仅从 `biz/break/arch` 三栏取 `req_refs`/`ac_refs` 并集去重排序，`tasks` 恒含被评 `task_id`，`anchors` 经 `review_inputs.trace_anchors` 绑定 `drawing.prd` 重算 `prd_hash` 后从 PRD `source_refs` 解析；取不到仅留空 `anchors`，不清空其余三面。C-01 实得四面全满。
2. **判据 2（可证独立性声明）**：**PASS**。`independence_from_proof` + `worker_channel_from_context` 要求只读证明（`declared`/`argv`）、`role == "reviewer"`，且经账本 `dispatch.started.runner`（显式 `dispatch_id` 或 `code_facts` 唯一 `run_id` 一对一绑定，`kind == "worker"`）证明评审通道 `(provider, model)` 与实际 worker 通道不同；任一条件缺失保持 `false` 并在 `brief` 逐条写清。
3. **判据 3（`brief` 按实陈述）**：**PASS**。`run_brief` 按实际汇总面数、REQ/AC、独立性与阻断发现陈述，并在长列表回退时完整保留独立性缺失原因且不超 `MAX_BRIEF_CHARS`（600）。
4. **判据 4（`RELEASE-PROBE` 复现与清理）**：**PASS**。`run` 与 `check` 均退出 0（`records=ok`），`check_release_basis` 不含 `/coverage` 与 `/reviewer/independence_declared` 拒绝（补入 `--at` 时返回 `[]`），且 `reviews/RELEASE-PROBE.json` 与 `dispatch/DRW-0027/T01/review-runs/RELEASE-PROBE` 已彻底清理。

## REVIEW

使用 `scripts/review.py --model gpt-6.2-astra`（只读独立通道）共 4 轮收敛清零：

| 轮次 | 收据 | 结果 | 处置 |
|---|---|---|---|
| r1 | `dispatch/M9/REVIEW-BASIS/review-r1.md` | `P0=0 P1=5 P2=3 P3=0` (`fail`) | 全改：改取 `dispatch.started.runner`；取消按任务名回退改为 `code_facts` 唯一 `run_id` 绑定；限定三栏且禁采纳未验证锚点；双路径重算 `prd_hash`；签字副本核对不可变运行字段；严格 PRD 类型校验、祖先 reparse 检查与短版 brief 保留缺失原因。 |
| r2 | `dispatch/M9/REVIEW-BASIS/review-r2.md` | `P0=0 P1=4 P2=1 P3=0` (`fail`) | 全改：新增 `conclusion_from_findings` 避免开放 P0–P2 写成可放行结论；显式要求 `kind == "worker"`；拦截仅 `started` 派发与缺失 `runner.run_id`；`trace_anchors` 强制以 `drawing.prd` 为唯一 pin；整组拒绝混合类型 `req_refs`/`req_id`。 |
| r3 | `dispatch/M9/REVIEW-BASIS/review-r3.md` | `P0=0 P1=2 P2=2 P3=0` (`fail`) | 全改：`_same_run_receipt` 禁止签字副本将 `fail` 洗为 `pass`；`_read_prd_block`/`trace_anchors` 强制正整数 `rev`、拦截显式 `traces["prd"]=None` 与浮点 `rev`；已清状态对齐 `cleared/closed/resolved/fixed`；修正混合 `req_refs` 单测夹具顺序。 |
| r4 | `dispatch/M9/REVIEW-BASIS/review-r4.md` | **`P0=0 P1=0 P2=0 P3=0` (`pass`)** | 全部清零通过。 |

## NEXT

- 请督导验收本报告与证据后按精确写集提交代码（`src/codist/review.py`、`src/codist/review_schema.py`、`src/codist/review_inputs.py`、`src/codist/review_report.py`、`tests/test_review_schema.py`、`tests/test_submit_review_report.py`），随后即可重跑或恢复 `DRW-0027/T01` 的验收闭环（注意 worker 调用 `codist.review run` 时传入带时区 `--at` 即可直接满足 `check_release_basis == []`）。
