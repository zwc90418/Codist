# DRW-0056 / T02 自评审复审（R12：回应 R11 全部 3 条 P1 + 3 条 P2）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，**不要运行测试套件或任何写入命令**）。
请逐条复核 DRW-0056 rev1 / T02 对 R11（`dispatch/DRW-0056/T02/astra-r11.md`）全部 **3 条 P1 + 3 条 P2** 的修复是否彻底、无新回归或绕路。

## 本任务写集与边界（请仅评写集，工作区中 0058/0059 改动不在范围）

- 写集：`src/codist/doc_review.py`（398/400）、`src/codist/review_model.py`（616/616）、`src/codist/milestones.py`（934/948，零改动）、`src/codist/review_checks.py`（1816/1817）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。
- **零改动约束**：`src/codist/review.py`、`src/codist/review_transport.py`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`ledger/**` 均未改；不新增事件类型。

## R11 全部 6 项修复对照（请逐项源码复核）

- **R11 P1-1（枚举引用行内 `quote` 的全部命中，每次命中都必须完整落入该项覆盖区间）**：
  - `review_checks._in_spans`（L1603–L1610）在保留逐行与 `ins` 相交检查的基础上，使用 `rj.find(quote, p + 1, le)` 枚举引用行 `[ls, le)` 内 `quote` 的全部出现区间 `(hs, he)`，要求 `bool(hits) and all(any(a <= hs and he <= b for a, b in ins) for hs, he in hits)`；横跨右边界的二次命中不再返回 `True`。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L3034–L3035）复现多行 `REQ-01` 末行 `"statement":"rule},next"},` 引 `},`，断言 `_in_spans == False`。
- **R11 P1-2（受信 `prior_source` 约束每条 `inherited_from` 行，禁止新包无 `prior_source` 却声明继承）**：
  - `review_checks._verify_prior_node` / `_verify_edge`（L1698–L1717）：在 `exp_mode == "delta"` 前初始化 `psrc: Mapping[str, Any] | None = None`；`_verify_edge`（L1710）要求有 `psrc` 时每条继承行的 `artifact_rev`/`report_sha256`/`receipt_sha256` 必须与 `psrc` 逐字段相等，且 `psrc is None` 时对新格式包（`prompt_format == PROMPT_FORMAT`）直接拒绝任何 `inherited` 行（老包保留向后兼容）；同时 `_verify_shard_executions`（L1323）严格要求 `exec_obj` 与 `receipt` 的 `prior_source` 存在性与值完全一致。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L3094）构造 rev3 受信 `exec.prior_source` 绑定 rev1 报告 A、同链存在合法 rev2 报告 B，篡改 rev3 分片将 `REQ-01` 的 `inherited_from` 改指 B 并重算分片/收据/主报告摘要；rev4 重放拒 `E_REVIEW_RECORD_STALE` 且 `inherited == {}`。
- **R11 P1-3（拒绝重复里程碑 ID，防止按 ID 建字典遮蔽悬空 `after`）**：
  - `review_checks._check_milestones_shape`（L1505–L1516）追踪 `seen_ids`，遇重复 ID 在第二次出现处返回 `E_FIELD_OUT_OF_RANGE`（`/milestones/{idx}/id`；说明：`review_checks.CODES` 闭集仅含 `E_FIELD_MISSING`/`E_FIELD_OUT_OF_RANGE`/`E_REVIEW_RECORD_STALE`/`E_TYPE_MISMATCH`）。
  - 纵深防御：`review_checks._milestone_delta_facts`（L1768–L1771）按原始行 `raw_ms`（而非按 ID 去重后的 `cand_s`）检查悬空 `after`，并在 `len(raw_ms) != len(cand_s)` 时直接追加重复 ID 阻断 gap。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2447）构造删除 `M1` 后保留两行 `M2`（首行 `after=["M1"]`、末行 `after=[]`），同时验证入口返回 `/milestones/1/id` `E_FIELD_OUT_OF_RANGE` 且直调 `_milestone_delta_facts` 返回 `provable=False`、非空 `gaps`/`blocking`。
- **R11 P2-1（里程碑 `req_refs` 与 `after` 拒绝只含空白的字符串元素）**：
  - `review_checks._check_milestones_shape`（L1513–L1515）要求元素满足 `isinstance(x, str) and bool(x.strip())`，空白元素在 `/milestones/{idx}/{fld}` 返回 `E_TYPE_MISMATCH`；合法 `after=[]` 继续通过。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2315–L2316）验证 `req_refs=[" "]` 被 `/milestones/0/req_refs` `E_TYPE_MISMATCH` 拦截。
- **R11 P2-2（ARCH 顶层数组及嵌套数组/ID 在首次消费前验形，`_slice_spans` 与 `_item_digests` 遇非法元素安全放弃/防 `TypeError`）**：
  - `review_checks.document_receipt_inputs`（L1788–L1789）校验 PRD `requirements`/`acceptance` 与 ARCH `components`/`modules`/`adrs`/`layers` 为数组且嵌套字段（`components.id`/`req_refs`、`modules.id`/`component`、`adrs.req_refs`/`components`/`modules`）类型合法，非法返回 `E_TYPE_MISMATCH`。
  - `review_checks._slice_spans`（L1550–L1551、L1569、L1587–L1591）通过 `sl()`/`sid()`/`arr_of()` 遇到任何非字符串数组元素、非字符串 ID 或非数组顶层节时置 `bad[0]=True` 并返回 `{}`（放弃归属且不抛 `TypeError`）；`_item_digests`（L1266、L1270–L1275）及 `_doc_scope_pins`（L1251）均做类型防御。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L3015–L3024）验证 ARCH `adrs[0].components=[{}]` 时 `_text_info` 返回空 spans `{}` 不抛异常，且 `document_receipt_inputs` 返回 `/adrs/0/components` `E_TYPE_MISMATCH`。
- **R11 P2-3（里程碑草案与确认投影的项摘要统一为确认投影口径，消除有无前报时 `previous_item_digests` 差异）**：
  - `review_checks._item_digests`（L1275–L1281）对里程碑统一通过 `rmap`（确认投影读 `requirement_milestone`，草案按 `milestones.plan_document` 同序建字典并去重排序）与 `has_rm` 区分 `scope`/`title` 字段，确保同一里程碑 revision 的草案（含重复 `req_refs`）与确认 `PLAN` 投影生成完全相同的项摘要；`_slice_spans`（L1578）同步区分草案与确认投影的哈希字段集。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2458–L2474）构造草案 `req_refs=["REQ-01", "REQ-01"]` 确认后下一版写 `["REQ-01"]`，断言有无前报时 `previous_item_digests` 完全相等且 `REQ-01` 可继承。

## 本轮已跑证据（供核对，无需重跑）

- `tests.test_doc_review_run`（16 tests）：exit 0
- `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review`（159 tests）：exit 0
- `git diff --check`：exit 0
- `codist.arch check arch/ARCH-0001.md --root .`：T02 四文件零 ratchet / 层级违规（仅有既有 0058/0059 未映射模块提示）
- 行数：`doc_review.py=398/400`、`review_model.py=616/616`、`milestones.py=934/948`、`review_checks.py=1816/1817`

## 请输出

请按 P0 / P1 / P2 / P3 给出问题（若存在，请给具体文件行号、反例路径与最小修法），并给出 R11 全部 6 项（3 P1 + 3 P2）修复的契约核对表与明确结论（首行或末行写 `verdict: pass` 或 `verdict: fail`）。
