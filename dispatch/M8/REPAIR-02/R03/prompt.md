# REPAIR-02/R03：门禁全码三分类补齐（`test_c5`）

<!-- preflight: task=REPAIR-02/R03 order=dispatch/M8/REPAIR-02/R03/order.json stage=build write=tests/fixtures/emitted-codes.json -->

你是 `F:\codist`（施工链工具仓）的施工 worker。本单只改一个测试夹具：把 `test_gate_liveness.test_c5` 报出的**未分类码**逐条归入第三类（可编辑候选），让三分类并集重新等于 AST 扫描全集。**不改任何产品代码与测试逻辑。**

## 0. 硬规矩

1. **只写** `tests/fixtures/emitted-codes.json`；`src/**`、`tests/test_gate_liveness.py`、`tests/gate_remedies.py` 一个字都不许改。
2. **不写 Git**。
3. **红线**：只允许把「未分类码」加进 `codes` 数组；不许删任何既有码，不许改 `schema`/`note` 的语义，不许改动既有码的顺序。
4. 若你实测的未分类码清单与下表**不一致**（多或少），以实测为准，但在报告里逐条列出差异与原因；不许为了凑数把 `STATE_GATES` 里已有的码再塞进夹具。

## 1. 现状

`tests.test_gate_liveness.GateLiveness.test_c5` 红：

```
AssertionError: Items in the first set but not the second:
'BLOCK_WORKER_CONTEXT' ... 'W_AFFECTED_TEST_OUTSIDE_WRITES'
```

`tests/gate_remedies.scan_emitted_codes()` 扫 `src/codist/*.py` 得到的全集，必须恰好等于
`STATE_GATES`（状态门，有 remedy/verify）∪ `CORRUPT_ENV`（环境损坏）∪ `EDIT_CANDIDATE`
（`tests/fixtures/emitted-codes.json`，输入可编辑即恢复的拒绝码）三者的并集。

这 32 条是 M8 的 `codist.review`（@2 报告）与 rubric/预检新增的拒绝码，属于**输入可编辑即恢复**一类：报告/题面/prompt/配置改对就能过，不产生需要人工裁决的状态迁移。夹具里已有同族先例（`E_REVIEW_DEBT_*`、`E_RUBRIC_ANSWER_*`、`E_RUBRIC_ARCH_CANDIDATE_UNJUDGED`、`BLOCK_ROUTE_MISMATCH`），本单只是把新码补齐。

## 2. 要补的 32 条（升序插入 `codes` 数组）

```
BLOCK_WORKER_CONTEXT
E_CONFIG_WRITE_CONFLICT
E_LEDGER_VIEW
E_PREFLIGHT_HEADER_MISSING
E_PREFLIGHT_TEST_MISSING
E_PREFLIGHT_WRITE_UNAUTHORIZED
E_REVIEW_BLAST_UNREPORTED
E_REVIEW_CODE_UNKNOWN
E_REVIEW_DUP_FID
E_REVIEW_FILE_MISSING
E_REVIEW_FINDING_OUTSIDE_PASS
E_REVIEW_FORBIDDEN_HIT
E_REVIEW_LINE_NOT_JSON
E_REVIEW_LOCUS_INVALID
E_REVIEW_NO_END
E_REVIEW_NO_START
E_REVIEW_PACKAGE_MISMATCH
E_REVIEW_PASS_FIELD_MISSING
E_REVIEW_PASS_ORDER
E_REVIEW_PASS_UNCLOSED
E_REVIEW_SEQ_GAP
E_REVIEW_SEVERITY_INVALID
E_REVIEW_VERDICT_MISMATCH
E_RUBRIC_ARCH_CONFIG
E_RUBRIC_ARCH_DISTRIBUTED
E_RUBRIC_ARCH_LENS
E_RUBRIC_ARCH_NARROW
E_RUBRIC_ARCH_OVERLAP
E_RUBRIC_ARCH_REINVENT
E_RUBRIC_ARCH_SHARED_WRITE
E_RUBRIC_ARCH_SMOKE
W_AFFECTED_TEST_OUTSIDE_WRITES
```

## 3. 证据（追加到 `dispatch/M8/REPAIR-02/R03/evidence.log`）

```
py -X utf8 -m unittest tests.test_gate_liveness -v
py -X utf8 dispatch/M8/tools/run_gates.py
```

- `test_gate_liveness` 全绿（c1–c6 全过）；若只有 c5 变绿而别的 c 红，**停**并 propose，不要改别处。
- 12 道门禁必须全 `exit=0`，把最后 12 行贴进报告。
- 另跑一次并贴出：`py -X utf8 -c "from tests.gate_remedies import scan_emitted_codes; from tests.gate_remedies import STATE_GATES, CORRUPT_ENV, load_edit_candidate; s=scan_emitted_codes(); u=set(STATE_GATES)|set(CORRUPT_ENV)|set(load_edit_candidate()); print(len(s), s==u, sorted(s-u), sorted(u-s))"`，期望 `True [] []`。

## 4. 自评审（落盘后再写回执）

```
codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M8/REPAIR-02/R03/review-r1.md -
```

评审提示覆盖：① 是否只新增了未分类码、零删除零改序；② 新码是否确实属于「输入可编辑即恢复」（对照夹具里同族先例，逐族说明）；③ 三分类是否仍两两不相交；④ 有没有碰 `src/**` 或测试逻辑。P0/P1 修后复审到 pass。

## 5. 回执 `dispatch/M8/REPAIR-02/R03/report.md`

```
## 结论
## 改动
（夹具条数 363 → ?，新增码数，是否与 §2 完全一致）
## 证据
（test_gate_liveness 结果 + 三分类等式 + 12 行门禁）
## 自评审
（轮次 / P0 P1 P2 / 结论 / 修了什么）
## 风险与欠账
（没有就写「无」）
```
