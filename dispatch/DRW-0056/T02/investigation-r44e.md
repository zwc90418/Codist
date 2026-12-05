# 独立调查报告：DRW-0056/T02 · 缺凭据报告为何在 `independence/reviewers` 被拒（R44e）

## ROOT_CAUSE

### 1. Q1 结论：被签发并被拒的是“本轮候选 `DRW-0001` rev3 自己的未执行失败收据”，而非“前驱 rev1 的收据”

在 3c（[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L5629-L5643)）中，有两次独立的签发调用，结果截然不同：

1. **前驱 `DRW-0001` rev1（`ares1`）在输入准备阶段已成功签发并通过重放**：
   - `ain3_miss = review_checks.document_receipt_inputs(aroot, "drawing", "drawings/DRW-0001.md", araw3, **self._prior_args(ares1, author))`（[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L5631)）将 `ares1` 作为 `p_rev = 1` 传入（[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1744-L1757)）。
   - `verify_node` → `_verify_prior_node`（[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1585-L1608)）调用 `_load_binding` → `seal_prior_bytes` 核验 `ares1`：由于 `drawings/archive/DRW-0001.rev1.md` 完好且 `ares1` 具备完整只读执行证明，**前驱 rev1 的 `SealedBytes` 签发成功**，`prior_findings == []`，`prior_check["ok"] == True`、`prior_check["receipt_verified"] == True`（[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1711-L1712)）。
2. **直接前驱 rev2 缺归档正文导致 `ain3_miss["ok"] = False`，触发本轮 rev3 跳过执行（`skip_exec = True`）**：
   - `document_receipt_inputs` 随后取直接前驱 `base_rev = max(prev_revs) = 2`（[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1760-L1771)），调用 `operation.verified_snapshot(("drawing", "DRW-0001", 2), {"role": "doc"})`。
   - 与 PRD（`rev2.json` 即正本）不同，图纸已删除 `drawings/archive/DRW-0001.rev2.md`（[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L5630)），`load_drawing` 拒绝拿注册投影 `DRW-0001.rev2.json` 冒充正文，返回 `(None, [])`（[doc_materials.py](file:///F:/codist/src/codist/doc_materials.py#L344-L345)）。
   - [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1770) 追加 `E_RUBRIC_FACTS_UNREADABLE`（`baseline_block = None`）；`_check_prior_inputs` 因 `baseline_block is None` 将全量 6 个应审项（含 `("tasks", "T01")`、`("tasks", "T02")`）打入 `delta_missing[pair] = "prior_evidence_unverifiable"`，`inherited = {}`、`delta_current = []`（[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1700)），返回 `ain3_miss["ok"] = False`。
   - `_run_and_verify_delta`（[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L5283)）把 `ain3_miss` 送进 `doc_review.run_document_review`：因 `inputs_bad = (receipt_inputs.get("ok") is False)` 为 `True`（[doc_review.py](file:///F:/codist/src/codist/doc_review.py#L292)），命中 `skip_exec = True`（[doc_review.py](file:///F:/codist/src/codist/doc_review.py#L321-L324)），跳过 `_execute_shards`（零派发 `adisp3_m == []`），组装出**本轮 rev3 的未执行失败包 `ares3_m`**。
3. **`_run_and_verify_delta` 第 5284 行默认以 `require_execution=True` 核验这份未执行的 rev3 报告**：
   - [test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L5284) 调用 `review_checks.verify_document_receipt(ares3_m.report, ain3_miss["artifact"], ain3_miss["scope"], ...)`（`require_execution` 默认值 `True`，见 [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1448)）。
   - 调用链：`verify_document_receipt`（[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1464)）→ `_load_binding`（[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1335-L1348)）→ `seal_prior_bytes`（[doc_receipt_binding.py](file:///F:/codist/src/codist/doc_receipt_binding.py#L225-L292)）→ `_answer_manifest`（[doc_receipt_binding.py](file:///F:/codist/src/codist/doc_receipt_binding.py#L119-L127)）。
   - 因为 `rec["content_shards"]` 有 1 片而 `rec["independence"]["reviewers"]` 为 `[]`，`len(reviewers) != len(shards)`（`0 != 1`）触发 `Rejected("/input/doc_receipt/independence/reviewers", "执行证明列表缺失或与正文分片数不一致")`，在 [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1465-L1466) 直接经 `_replay_failure` 返回单条 `E_REVIEW_RECORD_STALE`。

### 2. 3c 被签发对象的三份记录来源与字段形貌

| 对象 | 来源（生成点 → 读取点） | 关键字段实值（3c 本轮 `DRW-0001` rev3 失败包 `ares3_m`） |
|---|---|---|
| `report_input.doc_receipt` | 生成：[doc_review.py](file:///F:/codist/src/codist/doc_review.py#L260-L265)<br>读取：[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1336)、[doc_receipt_binding.py](file:///F:/codist/src/codist/doc_receipt_binding.py#L234) | `schema="codist/doc-review-receipt@1"`；`path`/`sha256`/`bytes_len` 指 `reviews/evidence/DRW-0001.rev3.<sha12>/receipts/<rec_sha>.json`；`exec_path`/`exec_sha256`/`exec_bytes_len` 指同根下 `exec/<exec_sha>.json`；`shard_count=1`、`covered_count=0`、`missing_count=6`、`attempt_count=0`。 |
| `rec` | 生成：[doc_review.py](file:///F:/codist/src/codist/doc_review.py#L241-L251)<br>读取：[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1340)、[doc_receipt_binding.py](file:///F:/codist/src/codist/doc_receipt_binding.py#L239) | `schema="codist/doc-review-receipt@1"`，`prompt_format="canonical-json-v2"`，`type="drawing"`，`mode="delta"`，`artifact={kind:"drawing", id:"DRW-0001", rev:3, path:"drawings/DRW-0001.md", sha256:..., bytes_len:...}`，`prior_source={artifact_rev:1, ...}`；**`content_shards=[{index:1, total:1, start_byte:0, end_byte:len(araw3), sha256:...}]`（1 片）**；**`exits=[]`**；**`answer_files=[]`**；**`independence={declared:False, note:"未声明独立性（缺真实外部通道执行）", reviewer:None, reviewers:[]}`**；`evidence_shards=[shard-001]`（含 `T01` 等 6 项 `status="missing", source="inherited", reason="prior_evidence_unverifiable"`）；`verdict="fail"`。 |
| `ex` | 生成：[doc_review.py](file:///F:/codist/src/codist/doc_review.py#L252-L258)<br>读取：[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1343)、[doc_receipt_binding.py](file:///F:/codist/src/codist/doc_receipt_binding.py#L239) | `schema="codist/doc-review-exec@1"`，`artifact` 同 `rec`，`prompt_format="canonical-json-v2"`，`facts_sha256` 匹配 `rec["facts_file"]["sha256"]`，`shard_method="utf8-prefix-v1"`，`delta_policy="s4-object-v1"`，`upstream_materials=[PRD rev1, ARCH rev1]`，`prior_source` 同 `rec`；**`content_shards` 同 `rec`（1 片）**；**`exits=[]`**；**`reviewers=[]`**。 |

> **关键同构事实**：由于 `_assemble_bundle`（[doc_review.py](file:///F:/codist/src/codist/doc_review.py#L262-L270)）只把 `host_findings` 写进 `failure_report`（`reviews/attempts/*.fail.json`）而不写进 `report` / `receipt` / `exec` / `shards`，3b（`ain3_bad`）产出的 `ares3_bad` 与 3c（`ain3_miss`）产出的 `ares3_m` 在 `report`、`receipt` 与全部 `files` 上**逐字节完全相等**。R27 旧代码之所以能同时过 `5640`（`E_REVIEW_RECORD_STALE`）与 `5643`（`E_FIELD_MISSING`），是因为 R44 前 `_verify_shard_executions` 记下 `independence/reviewers` 的 `stale` 后不中断、继续读分片；R44 曾靠在 `verify_document_receipt:1463` 从入参 `expected_missing` 凭空拼接覆盖 finding 维持假绿，被 [astra-r44.md](file:///F:/codist/dispatch/DRW-0056/T02/astra-r44.md#L21) 定为 **P2-1** 并在 R44c 删除，从而在 3b 与 3c 同步显露该旧断言耦合。

---

## DECISION（Q2 的 a/b 判定 + 理由）

**唯一判定：选（b）——在执行凭据签发边界（`require_execution=True` / `seal_prior_bytes`）上，“声明了正文分片、但 `exits`/`reviewers` 为空”是一份不具备执行证明、必须整份拒收的无凭据报告；明确拒绝（a）（不在生产端把无证明降级包放进 `require_execution=True` 签发或拒签后续读路径，而是按 3b 同一口径把 3c 的逐项缺口断言迁至专门的非执行重建入口 `require_execution=False`）。**

### 1. 生产端 `doc_review.run_document_review` 在 `ok=False` 时逐字段写了什么

`run_document_review`（[doc_review.py](file:///F:/codist/src/codist/doc_review.py#L286-L367)）在 `ok=False` 时共有三条分支，产出定位均为**不发布至正式 `reviews/<id>.rev<rev>.review.json` 的失败尝试诊断**（见 [DRW-0056.md](file:///F:/codist/drawings/DRW-0056.md#L15-L19) 与 [test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L7112-L7129)）：

1. **缺基础三轴/身份的早期失败**（[doc_review.py](file:///F:/codist/src/codist/doc_review.py#L299-L300) → `_early_input_failure` [doc_review.py](file:///F:/codist/src/codist/doc_review.py#L274-L279)）：`report={}`、`receipt={}`、`shards=()`、`files={}`，仅写 `failure_report`（`receipt=None, exits=[]`）。
2. **派发前阻断 `skip_exec=True`**（`inputs_bad` / `inh_findings` / `plan_findings` / `prior_failed`，[doc_review.py](file:///F:/codist/src/codist/doc_review.py#L321-L324)，3b 与 3c 均在此分支）：
   - `body_shards` 由 `shard_text` 切出（$\ge 1$ 片），故 `rec["content_shards"]` 与 `ex["content_shards"]` 非空；
   - 因未调用传输层：`rec["exits"] = ex["exits"] = []`，`rec["answer_files"] = []`，`rec["independence"] = {"declared": False, "note": "未声明独立性（缺真实外部通道执行）", "reviewer": None, "reviewers": []}`，`ex["reviewers"] = []`；
   - `rec["verdict"] = "fail"`，`report["conclusion"] = "fail"`，`report["findings"] = []`，`report["reviewer"] = {"by": "codist.doc_review", "role": "reviewer", "independence_declared": False}`（不含 `channel` 键，[doc_review.py](file:///F:/codist/src/codist/doc_review.py#L266)）；
   - `evidence_shards` 照常写出全量 `scope` 项的 `missing`（或已证 `inherited`）记录与 `reason`（[doc_review.py](file:///F:/codist/src/codist/doc_review.py#L328-L329)），`failure_report["findings"]` 汇总全部 `host_findings`（含 [doc_review.py](file:///F:/codist/src/codist/doc_review.py#L333) 生成的 `inherited` 未覆盖 `E_FIELD_MISSING`）。
3. **派发后传输/解码失败**（`skip_exec=False` 进入 `_execute_shards` [doc_review.py](file:///F:/codist/src/codist/doc_review.py#L202-L221)）：`content_shards` 为计划分片（$N \ge 1$），`exits` 记失败尝试（`ok=False`），但成功分片数 $< N$，故 `reviewers` 与 `answer_files` 长度 $< N$（全败时均为 `[]`），`verdict="fail"`，`independence.declared=False`。

### 2. 为什么选（b）而不选（a）

1. **诊断落盘产物 $\neq$ 可签发执行凭据**：生产端在 `skip_exec=True` 写 `receipt` + `evidence_shards`，是为了给尝试诊断（`failure_report`）和**非执行覆盖重建**（`verify_document_receipt(..., require_execution=False)`，[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1472-L1479)）保留可核对的分片记录。但当调用方显式要求 **`require_execution=True`** 时，询问的是“该包是否具备真实、只读、独立于作者的逐片执行凭据（`SealedBytes`）”。在 `require_execution=True` 契约下，有正文分片却无对应 `reviewers`/`exits` 就是无凭据，必须在 `seal_prior_bytes` 整份拒收。
2. **若选（a）在 `seal_prior_bytes` 放行空 `reviewers`，会同时破坏不变量 ①、打开 `ok=True` 漏洞并击穿 8 处既有测试**：
   - **违背不变量 ① 与凭据定义**：无执行证明的包若获发 `SealedBytes`（[doc_receipt_binding.py](file:///F:/codist/src/codist/doc_receipt_binding.py#L73-L90)），在缺 `.raw` 时会产生 `1` 次签发 + `1` 次 `.raw` 读取，且拒因从 `independence/reviewers` 漂移到 `snapshot`。
   - **打开“无证明也能验过”口子**：`_replay_document_receipt`（[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1575-L1583)）对 `conclusion == "fail"` 不重查模型结论；一旦候选 `expected_scope` 为空（如纯换钉 ARCH 或空需求草稿，`exp_set == set()`），`:1582` 不产生 `E_FIELD_MISSING`，未执行包在 `require_execution=True` 下会直接返回 **`ok=True`**。
   - **与单一核算架构及 3b 正面冲突**：若在 `_replay_document_receipt` 补报 `stale` 堵洞，等于把 `_answer_manifest` 拆回 `review_checks.py` 双处判定（违反 [DRW-0056.md](file:///F:/codist/drawings/DRW-0056.md#L15) rev5 约束）；若不补报 `stale`，`ver["code"]` 变为 `"E_FIELD_MISSING"`，立即打红 `5640` 及全文件其余 6 处 `skip_exec` 断言；且因 `ares3_bad == ares3_m` 逐字节相等，任何生产侧放宽都会把已按 [adjudication-r44c.md](file:///F:/codist/dispatch/DRW-0056/T02/adjudication-r44c.md#L19-L28) 落地的 3b（[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L5608)）重新打红。
3. **若选（a）保持 `seal_prior_bytes` 返回 `Rejected` 但在 `verify_document_receipt:1465` 拒签后续读分片或拼 finding**：
   - 从 `expected_missing` 拼 finding 即 R44 被判 **P2-1** 的原缺陷（已由 [test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L6705-L6722) 封死）；
   - 拒签后续读 `evidence_shards` 会在 `_check_materials`（`:297`）与 `check_evidence_shards`（`:300`）未核验前读取未鉴权分片，违反 `:6720`（拒签只读 `[receipt, exec]`）与 `_receipt_binding_matrix`（`:6514`），且同样因 `ares3_bad == ares3_m` 打红 3b。

---

## PATCH PLAN（Q3：逐处 file:line + 改法 + 行数增减估计）

### 1. 修改清单与行数估计

| 文件与行号 | 改法 | 行数增减估计 |
|---|---|---:|
| `src/codist/*.py`（全部生产模块） | **不修改**。保留 [doc_receipt_binding.py](file:///F:/codist/src/codist/doc_receipt_binding.py#L126-L127) 严格长度判据与 [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1465-L1466) 拒签即停返回。 | `0`（八文件硬顶余量不变） |
| [tests/test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L5643) | 将 3c 单行混合断言拆分为：① `aver3_m`（`require_execution=True`）锁定唯一绑定拒因 `/input/doc_receipt/independence/reviewers`；② 对同一 `ares3_m` 显式调用 `verify_document_receipt(..., require_execution=False)`（禁 `seal_prior_bytes`、核零 `.raw` 读），实读分片断言 `T01` 为 `status="missing", reason="prior_evidence_unverifiable"` 且重建产出 `E_FIELD_MISSING` + `/coverage/tasks` + `"T01"`；③ 同步断言宿主侧 `ares3_m.findings` 亦含 `/coverage/tasks` 的 `T01` 缺项。 | 删 `1` 行、增约 `19` 行（净 `+18` 行，测试文件无行数硬顶） |

### 2. [tests/test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L5636-L5643) 具体替换判据

保留 `:5630-5642` 原文不动，将 `:5643` 替换为：

```python
        self.assertTrue(any(f["code"] == "E_FIELD_MISSING" and f["path"] == "/coverage/tasks" and "T01" in f["message"] for f in ares3_m.findings), ares3_m.findings)
        self.assertEqual(len(aver3_m["findings"]), 1, aver3_m["findings"])
        miss_binding_finding, = aver3_m["findings"]
        self.assertEqual(miss_binding_finding["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(miss_binding_finding["path"], "/input/doc_receipt/independence/reviewers")

        miss_reads = []

        def read_miss_evidence(path):
            miss_reads.append(path)
            return ares3_m.files[path]

        with patch.object(review_checks, "seal_prior_bytes", side_effect=AssertionError("S4 3c 摘录重建不得签发凭据")):
            rebuilt_m = review_checks.verify_document_receipt(
                ares3_m.report, ain3_miss["artifact"], ain3_miss["scope"],
                file_reader=read_miss_evidence, raw=araw3, require_execution=False,
                upstream_excerpts=ain3_miss["upstream_excerpts"],
                expected_pins=ain3_miss["pins"], expected_materials=ain3_miss["materials"],
                expected_inherited=ain3_miss["inherited"], expected_missing=ain3_miss["delta_missing"],
            )
        self.assertEqual([path for path in miss_reads if path.endswith(".raw")], [])
        self.assertFalse(rebuilt_m["ok"])
        self.assertEqual(rebuilt_m["code"], "E_FIELD_MISSING")
        self.assertTrue(any(
            item["field"] == "tasks" and item["key"] == "T01"
            and item["status"] == "missing" and item["reason"] == "prior_evidence_unverifiable"
            for item in rebuilt_m["items"]
        ), rebuilt_m["items"])
        self.assertTrue(any(f["code"] == "E_FIELD_MISSING" and f["path"] == "/coverage/tasks" and "T01" in f["message"] for f in rebuilt_m["findings"]), rebuilt_m["findings"])
```

### 3. 为什么这既不违反两条不变量、不是放宽、也不会打开“无证明验过”口子

- **不变量 ① & ② 零削弱**：生产签发与首读代码一字未动，`seal_prior_bytes` 与 `read_checked_json` 原封保留全部 R44/R44c 保证。
- **绝无“无证明验过”口子**：`require_execution=True` 对缺执行证明报告仍 100% 拒签 `E_REVIEW_RECORD_STALE`；`require_execution=False` 本身在 [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1493) 固定 `bound=None`，既不签发 `SealedBytes` 也不授予前报继承资格（历史继承 `_verify_prior_node` 强制走 `_load_binding` 签发，[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1602)）。
- **比原单行断言严格更强**：原 `:5643` 只在混合列表里 `any(...)` 查 `T01`（既没锁拒因路径，又曾被 R44 P2-1 不读分片从 `expected_missing` 伪造绕过）；新判据同时锁死 ① 执行入口唯一拒因精确路径、② 宿主 `ares3_m.findings` 保留 `T01` 缺项、③ 非执行入口零签发 + 零 `.raw` 读 + 实读 `shard-001` 验证 `T01` 的 `status=="missing"` 与 `reason=="prior_evidence_unverifiable"` + 重建 `E_FIELD_MISSING`。

---

## ASSERTIONS（要保留 / 要新增 / 可删的实现耦合断言）

- **必须保留的断言**：
  1. **S4 3b 已迁移断言**（[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L5602-L5628)）：零派发、`aver3_bad` 唯一拒因 `/input/doc_receipt/independence/reviewers`、`require_execution=False` 零签发/零 `.raw` 读与 `T01` 缺项重建。
  2. **S4 3c 前置与拒签骨架断言**（[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L5632-L5642)）：`ain3_miss["code"] == "E_RUBRIC_FACTS_UNREADABLE"`、`delta_current == []`、`delta_missing[("tasks", "T01")] == "prior_evidence_unverifiable"`、`adisp3_m == []`、`aver3_m["code"] == "E_REVIEW_RECORD_STALE"`、`coverage["tasks"]` 不含 `T01`/`T02`。
  3. **R44 / R44c 全部结构与安全断言**：唯一 `SealedBytes` 构造点与唯一 `.raw` 读点（[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L6261-L6287)）、双入口单一矛盾矩阵（`:6411-6516`）、P1-1 元数据矛盾优于缺快照（`:6533-6609`）、P1-2 `bytearray` 复用不可变（`:6636-L6667`）、P1-3 `pins` 顺序（`:6669-L6693`）、P1-4 跨图注册表损坏（`:6694-L6704`）、P2-1 拒签不伪造覆盖（`:6705-L6722`）。
- **应当新增的断言**（均在 [test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L5643) 位置）：
  1. `ares3_m.findings` 宿主诊断含 `E_FIELD_MISSING` + `/coverage/tasks` + `"T01"`；
  2. `aver3_m["findings"]` 长度恰好为 `1`，且为 `E_REVIEW_RECORD_STALE` + `path == "/input/doc_receipt/independence/reviewers"`；
  3. `require_execution=False` 重建下 `seal_prior_bytes` 零调用、`.raw` 零读取、`rebuilt_m["items"]` 含 `T01`（`status="missing", reason="prior_evidence_unverifiable"`）且 `rebuilt_m["findings"]` 含 `E_FIELD_MISSING` + `/coverage/tasks` + `"T01"`。
- **可删除（被上述新增断言原位替代）的实现耦合断言**：
  - 仅 [test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L5643) 单行：`self.assertTrue(any(f["code"] == "E_FIELD_MISSING" and f["path"] == "/coverage/tasks" and "T01" in f["message"] for f in aver3_m["findings"]), aver3_m["findings"])`（耦合了 R44 前“无执行证明仍继续跑分片重建”或 R44 P2-1“拒签时从入参合成覆盖 finding”的旧内部行为）。

---

## RISKS（Q4 + 你判断的反例）

### 1. Q4 全仓检索：依赖 `doc_receipt_binding.py:126-127` 当前严格性的位置

全仓检索 `src/` 与 `tests/` 确认，**有多处生产代码与测试直接依赖 `:126-127`（及 `:1465` 拒签即停）的严格性**，变松即失守或标红：

1. **生产侧依赖（`src/codist/`）**：
   - [doc_receipt_binding.py](file:///F:/codist/src/codist/doc_receipt_binding.py#L170-L172)：`reviewer.get("channel") != reviewers[-1]` 直接索引末元素；`:126` 若放行空 `reviewers` 而不提前返回，此处立即抛 `IndexError`。
   - [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1575-L1583)：`_replay_document_receipt` 假定 `bound is not None` 即已证全分片真实执行，对 `conclusion == "fail"` 不再核对执行存在性；放宽 `:126` 会使空 `scope` 未执行包直接返回 `ok=True`。
   - [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1602-L1612)：`_verify_prior_node` 靠 `seal_prior_bytes` 在读 `.raw` 前拦截缺执行证明的前报；若对 `reviewers=[]` 放行（尤其若未先挡住伪造 `verdict="pass"`），缺 `.raw` 时会误入 `:1611` 记为可降级的 `missing_snapshot` 而非 `stale` 阻断。
2. **测试侧依赖（`tests/test_doc_review_run.py`）**：
   - **直接断言该路径或空分片/缺片拦截**：`:5608-5611`（3b `aver3_bad`，与 3c 包逐字节相同，放宽即红）、`:2069-2077`（缺中间分片退出 / 空 `content_shards`）、`:526-573` 与 `:7094-7111`（AC-235/c3 只探针与 `fake` 模拟通道不产生 `reviewers` 证明，不得获发执行凭据）。
   - **依赖 `skip_exec=True` 未执行包在 `verify_document_receipt` 返回 `code == "E_REVIEW_RECORD_STALE"` 的 7 处断言**：`:3329`（`ver_bs`）、`:4196`（`ac_ver`）、`:5560`（`ver3_bs`）、`:5572`（`ver3_be`）、`:5605`（`aver3_bad`）、`:5640`（`aver3_m`）、`:5704`（`ver2_mm`，其中 `T01` 为 `covered/inherited`、仅 `T02` `missing`）。这 7 份包除 `reviewers=[]` 外元数据均自洽，放宽 `:126-127` 不报 `stale` 会使它们的 `code` 全部退化为 `"E_FIELD_MISSING"` 而集体失败。
   - **依赖拒签即停、不额外读分片或拼覆盖 finding 的用例**：`:6705-6722`（`test_binding_rejection_does_not_claim_rebuilt_coverage`）、`:6411-6516`（`_receipt_binding_matrix`）、`:6533-6609`（`test_prior_metadata_conflicts_outrank_missing_snapshot`）。

### 2. 判断的三个反例

1. **反例 A（空 `scope` 未执行报告“无证明验过 `ok=True`”）**：构造 `expected_scope` 四栏皆空的候选（如仅换 `prd` pin 且组件 `req_refs=[]` 的 ARCH 草稿，或空 `requirements`/`acceptance` 的 PRD 草稿），经 `skip_exec=True`（或模拟 `fake` 通道）生成 `verdict="fail", conclusion="fail", content_shards=[1片], exits=[], reviewers=[], answer_files=[]`。若放宽 `:126-127` 签发 `SealedBytes`，`_replay_document_receipt` 因 `conclusion=="fail"` 跳过 `:1575`、因 `exp_set==set()` 在 `:1582` 零追加 finding，最终返回 **`{"ok": True, "code": "", "findings": []}`**。
2. **反例 B（无证明包叠加缺 `.raw` 击穿不变量 ①）**：取任意 `content_shards=[1片], exits=[], reviewers=[], answer_files=[]` 的包并从 `files` 删除 `snapshots/<sha>.raw`。当前严格判据下 `len(seals)==0, raw_reads==0`，报 `/input/doc_receipt/independence/reviewers`；一旦允许空 `reviewers` 签发，就会变成 `len(seals)==1, raw_reads==1`，改报 `/input/doc_receipt/snapshot`，直接破坏“签发前可知无凭据 + 缺 `.raw` ⇒ 零签发、零 `.raw` 读”。
3. **反例 C（3b 与 3c 证据包逐位同构反例）**：实测代码路径下 `ares3_bad.report == ares3_m.report` 且 `ares3_bad.files == ares3_m.files`（两者差异仅在 `DocReviewResult.findings` / `failure_report["findings"]` 首条是 `E_REVIEW_RECORD_STALE` 还是 `E_RUBRIC_FACTS_UNREADABLE`）。因此任何不偷看仓内无关历史归档文件的纯重放实现，都不可能让 3b 返回单条 `stale` 而让 3c 返回多条含 `E_FIELD_MISSING` 的结果；将 3b 与 3c 统一为“执行入口锁唯一拒因 + `require_execution=False` 锁分片缺项”是唯一自洽解。
