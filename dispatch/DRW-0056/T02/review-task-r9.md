# DRW-0056 / T02 自评审复审（R9：回应 R8 全部 4 条 P1 + 7 条 P2）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，**不要运行测试套件或任何写入命令**）。
请逐条复核 DRW-0056 rev1 / T02 对 R8（`dispatch/DRW-0056/T02/astra-r8.md`）全部 **4 条 P1 + 7 条 P2** 的修复是否彻底、无新回归或绕路。

## 本任务写集与边界（请仅评写集，工作区中 0058/0059 改动不在范围）

- 写集：`src/codist/doc_review.py`（396/400）、`src/codist/review_model.py`（614/616）、`src/codist/milestones.py`（934/948，零改动）、`src/codist/review_checks.py`（1815/1817）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。
- **零改动约束**：`src/codist/review.py`、`src/codist/review_transport.py`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`ledger/**` 均未改；不新增事件类型。

## R8 全部 11 项修复对照（请逐项源码复核）

- **R8 P1-1（历史重放与生成端一致：仅 `covered/clear` 前项允许正文变化例外，且 pin 不可核时同摘要项禁为 `current`）**：
  - `review_checks._verify_prior_node` 计算直接前驱已核节点的 `prev_clear`（仅 `status=="covered" and verdict=="clear"`），并结合 `_pins_status` 三态：当项摘要不变且 `prev_pin_st == "unverifiable"`，或 `prev_pin_st == "eq"` 但未满足 `prev_an is not None and p in prev_clear and _evidence_preserved(...) == "cur_changed"` 时，一律加入 `hist_dis_cur` 拒绝 `current`。
  - 测试：`test_delta_prior_replay_requires_historical_facts` 新增 `pass-with-notes` 前报（`REQ-01` 为非阻断 `P3` `verdict="finding"`）改正文后生成端标 `prior_item_not_clear`、伪造把该项移入 `current` 的 rev2 作为 rev3 前报（带 `prior_chain={1: nc_res1}`）被拒 `E_REVIEW_RECORD_STALE` 且 `inherited == {}`。
- **R8 P1-2（按制品准确围栏识别机器块 + 机器引文绑定本项业务切片，跨切片机器引文不得跳过无正文中间版）**：
  - `review_checks._text_info` 仅认精确且唯一的 `_FENCE_OPEN[kind]`（` ```codist-prd` / ` ```codist-arch` / ` ```codist-drawing` / ` ```codist-milestones`），不再匹配 ` ```codist-example` 等正文示例围栏。
  - `review_checks._item_slices` 同步产出每个项的业务切片对象；`_norm_evidence` 对本制品机器块内引文额外判定 `in_slice`（引文归属该 `pair` 自身业务切片）；`_evidence_preserved` 仅当 `in_blk and in_slice` 时允许沿已核等值项摘要跨过无正文中间版，否则（正文或跨项机器引文）有原文时按精确位置与上下文 `_line_ctx` 核对、缺原文时一律返 `unverifiable`。
  - 测试：`test_delta_prior_replay_requires_historical_facts` 新增 ` ```codist-example` 围栏反例（原位反转且例内保留旧句仍归 `delta_current`）及跨切片反例（rev1 `REQ-01` 引用机器块内 `REQ-02` 语句、无正文 rev2 改掉 `REQ-02`、rev3 恢复，断言 `REQ-01` 落 `delta_missing["prior_evidence_unverifiable"]` 不继承）。
- **R8 P1-3（历史 pin 可定位但消费切片不可核时保留三态，归 `prior_pins_unverifiable` 而非 `delta_current`）**：
  - `review_checks._pins_status` 取代布尔 `_pins_equivalent`，返回 `"eq"` / `"changed"` / `"unverifiable"`（`verify_upstream_pin` 仅对 `slice_changed`/`strict_mismatch` 判 `"changed"`，对 `missing_subscribed_item` 等不可核原因判 `"unverifiable"`），供 `_check_prior_inputs`、`_hops_preserve_item` 与 `_verify_prior_node` 共用。
  - 测试：`test_delta_middle_hop_changed_slice_only` 新增 `DRW-0002/T01` 依赖 `DRW-0001/T99`（两版 `DRW-0001` 均合法注册但均缺 `T99`），断言 `T01` 落 `delta_missing["prior_pins_unverifiable"]` 而非 `delta_current`。
- **R8 P1-4（无 `exec.facts_sha256` 的旧里程碑 delta 包缺宿主 `expected_facts` 时拒绝放行）**：
  - `review_checks._verify_shard_executions` 对 `"facts_sha256" not in exec_obj and report.get("type") == "milestones" and report.get("mode") == "delta" and not has_expected_facts` 直接报 `E_REVIEW_RECORD_STALE`（`/input/doc_receipt/exec`），杜绝旧包在无宿主事实时篡改 `downstream_drawings` 绕过重放。
  - 测试：`test_delta_confirmed_milestone_round_trip` 构造无 `prompt_format` 且 `exec` 无 `facts_sha256` 的旧里程碑 delta 包，验证缺 `expected_facts` 拒 `E_REVIEW_RECORD_STALE`、传宿主 `expected_facts` 时原包通过且改 `downstream_drawings` 被拒。
- **R8 P2-1（已供前报验证失败 `prior_check.ok != True` 时走零执行失败分支，保留原 finding）**：
  - `doc_review.run_document_review` 检查 `prior_failed = supplied is True and ok is not True`，与 `inh_findings` 共用零执行失败分支，不调用 `_execute_shards` 且完整保留 `receipt_inputs["findings"]`。
  - 测试：`test_delta_middle_hop_changed_slice_only` 对 `in_d3` 断言适配器调用次数 `len(d3_prompts) == 0`。
- **R8 P2-2（纯删除独立末端里程碑不扩大到保留里程碑）**：
  - `review_checks._milestone_delta_facts` 先分别计算 `removed = set(base_s) - set(cand_s)` 与 `changed`；仅当 `changed` 与 `removed` 均空时才回退全量 `sorted(cand_s)`；纯删除时 `target_mids == []` 判 `to_state.provable=True` 且 `aff_mids` 仅含 `removed` 及其下游。
  - 测试：`test_delta_confirmed_milestone_round_trip` 新增纯删除独立末端 `M3`（含故意无图纸覆盖的无关 `M1`）反例，断言 `provable=True` 且 `downstream_drawings == ["DRW-0003"]`。
- **R8 P2-3（缺字段的里程碑候选返回带路径 finding 而非 `KeyError`）**：
  - `review_checks._milestone_delta_facts` 在调用 `milestones.plan_document` 前校验 `prd` 与 `milestones` 形状并返回 `/prd` 或 `/milestones` `E_FIELD_MISSING`；`_verify_prior_identity` 亦捕获 `(KeyError, TypeError)`。
  - 测试：`test_delta_confirmed_milestone_round_trip` 新增缺 `milestones` 的合法 schema 草案，断言返回 `E_FIELD_MISSING` 且含 `/milestones`。
- **R8 P2-4（规范化仓库相对路径识别正式计划，拦截 `docs/./plan.milestones.json` 等同义路径）**：
  - `review_model._is_confirmed_plan` 使用 `posixpath.normpath(artifact.replace("\\", "/")).lstrip("/") == review_store.PLAN_LABEL`。
  - 测试：`test_delta_confirmed_milestone_round_trip` 新增 `docs/./plan.milestones.json` 与 `docs/sub/../plan.milestones.json` 同义路径反例，均拒 `E_REVIEW_RECORD_STALE`。
- **R8 P2-5（无包中间版里程碑确认冲突独立于磁盘计划检出，不吞为 `unverifiable`）**：
  - `review_checks._verify_milestone_confirmed` 支持 `plan_doc=None` 独立核账本唯一确认与合法 `plan_digest`；`_load_mid_node` 对无包 `milestones` 中间版先调 `_verify_milestone_confirmed(root, mr, None, mp)`，发现重复/缺失确认即缓存 `(None, mp)` 上送 `E_REVIEW_RECORD_STALE`，仅在确认唯一但磁盘已被新版覆盖时返 `unverifiable`。
  - 测试：`test_delta_confirmed_milestone_round_trip` 新增四代里程碑（磁盘已为 rev3、无包 rev2 账本有两条重复确认），断言 rev4 直接拒 `E_REVIEW_RECORD_STALE` 且 `REQ-01` 标 `prior_evidence_stale`。
- **R8 P2-6（无 `prompt_format` 旧包同时兼容 R7 排序题面与更早多键 `impact`/pin 插入序题面）**：
  - `review_checks.verify_document_receipt` 对 `pfmt is None` 重建两个精确历史候选题面摘要：`sort_keys=True`（R7 排序包）与 `sort_keys=False`（恢复 pin 与 `impact`/`to_state` 原始插入键序的更早旧包）；对 `canonical-json-v2` 仍只接受单一排序摘要。
  - 测试：`test_delta_prior_replay_requires_historical_facts` 同时验证 R7 排序旧包、更早图纸 pin 旧包、更早 PRD delta 多键 `impact` 旧包（不传 `expected_facts` 从 canonical `facts_file` 回读）全部重放通过，未知 `prompt_format` 拒 `E_REVIEW_RECORD_STALE`。
- **R8 P2-7（按节点缓存本制品正文行、精确机器块范围与机器块切片文本，且按节点一次产出项摘要与切片对象）**：
  - `review_checks._text_info` 每个节点仅扫描一次并缓存 `(lines, mr, blk_str)` 存入节点元组；`_item_slices` 一次产出 `digests` 与切片对象 `objs`；`_norm_evidence` 与 `_evidence_preserved` 直接消费缓存，无逐项 `splitlines()`/围栏重扫/整块重拼。

## 本轮已跑证据（供核对，无需重跑）

- `tests.test_doc_review_run.DocReviewRun.test_delta_coverage_needs_prior_evidence`：exit 0
- `tests.test_doc_review_run.DocReviewRun.test_sharded_receipts_rebuild_coverage_within_size`：exit 0
- `tests.test_doc_review_run`（16 tests）：exit 0
- `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review`（159 tests）：exit 0
- `codist.arch check arch/ARCH-0001.md --root .`：`review_checks.py` ratchet 已绿（1815 ≤ 1817），仅余 0058/0059 既知项
- `codist.drawing check drawings/DRW-0056.md --root .`：仅余既知 T03 4 项
- `git diff --check`：exit 0
- 行数：`doc_review.py=396/400`、`review_model.py=614/616`、`milestones.py=934/948`、`review_checks.py=1815/1817`

## 请输出

请按 P0 / P1 / P2 / P3 给出问题（若存在，请给具体文件行号、反例路径与最小修法），并给出 R8 全部 11 项修复的契约核对表与明确结论（首行或末行写 `verdict: pass` 或 `verdict: fail`）。
