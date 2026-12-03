# DRW-0056 / T02 自评审复审（R10：回应 R9 全部 3 条 P1 + 6 条 P2 + 1 条 P3）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，**不要运行测试套件或任何写入命令**）。
请逐条复核 DRW-0056 rev1 / T02 对 R9（`dispatch/DRW-0056/T02/astra-r9.md`）全部 **3 条 P1 + 6 条 P2 + 1 条 P3** 的修复是否彻底、无新回归或绕路。

## 本任务写集与边界（请仅评写集，工作区中 0058/0059 改动不在范围）

- 写集：`src/codist/doc_review.py`（398/400）、`src/codist/review_model.py`（616/616）、`src/codist/milestones.py`（934/948，零改动）、`src/codist/review_checks.py`（1815/1817）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。
- **零改动约束**：`src/codist/review.py`、`src/codist/review_transport.py`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`ledger/**` 均未改；不新增事件类型。

## R9 全部 10 项修复对照（请逐项源码复核）

- **R9 P1-1（跨项引文按原始位置精确绑定摘要覆盖的对象/字段，位置归属不可证时保持 `unverifiable`）**：
  - `review_checks._slice_spans`（L1557）基于 `json.JSONDecoder().raw_decode` 解析四类制品机器块 JSON 的精确字符区间，并与 `_item_digests` 覆盖字段严格对齐：`prd` 的 `req_refs` 覆盖自身 req + 关联 acceptance + 提及 glossary、`ac_refs` 仅覆盖自身 acceptance；`milestones` 扣除未入摘要的字段（如 `status`）；`drawing` 扣除 `traces.prd`；`arch` 覆盖匹配 components/modules/layers/adrs。
  - `review_checks._in_spans`（L1608）与 `_norm_evidence`（L1619）把引用 `(line, end_line, quote)` 映射到 `raw_json` 精确字符区间 `[ls, le)`，要求 `quote` 落在目标 `sp_key` 的区间内且**不出现在同行区间外**（同时防跨项与单行紧凑 JSON 同行歧义）；归属不可证时置 `in_slice=False`，无正文中间版一律返 `unverifiable`。
  - `review_checks._evidence_preserved`（L1631）对 `in_blk and in_slice` 仅在 `spans[sp_key]` 对应切片区间内查找 `quote`，不再整块搜索。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L2879、L2901）新增重复短句跨项反例（`REQ-01`/`REQ-02` 均含“必须校验签名”，rev1 `REQ-01` 引用 `REQ-02` 行，rev2 无正文改 `REQ-02`，rev3 恢复）与单行紧凑 JSON 同行歧义反例，均断言 `REQ-01` 不继承并落 `prior_evidence_unverifiable`；同步修正测试辅助 `_find_line` 优先匹配本项 ID 定义行。
- **R9 P1-2（生成端与历史端多跳正文变化例外同源一致，保留非 `clear` 前项拒绝）**：
  - `doc_review._assemble_bundle` / `run_document_review`（L305、L387）在已验前报的 delta 收据内记录 `prior_rev`（实际采用的已验前报版本；老收据无该键时兼容回退 `prev_r`）。
  - `review_checks._verify_prior_node`（L1705–L1709）校验 `prior_rev` 合法性（非法值直接报 `E_REVIEW_RECORD_STALE`），加载 `src_r` 对应已验前报节点 `src_an`，并用 `_hops_preserve_item(..., src_r, rev, ...)` 沿同一来源与全部中间节点复算正文变化例外（仅 `p in src_clear` 且结果 `== "cur_changed"` 时放行 `current`，非 `clear` 前项仍入 `hist_dis_cur` 拒绝）。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L2921）新增四版图纸测试（rev1 `T01` clear 引正文、rev2 仅归档正文无包、rev3 改正文用 rev1 前报派 `current` 并写 `prior_rev=1`、rev4 重放 rev3 + `prior_chain={1: res1}` 通过并继承 `T01`）及非 clear 反例（rev1 `T01` 为 `finding` 时 rev4 重放仍拒 `E_REVIEW_RECORD_STALE`）。
- **R9 P1-3（拒绝空里程碑计划并核实已删里程碑需求已退出候选 PRD 或已有新归属）**：
  - `review_checks._check_milestones_shape`（L1517）在进入 `_doc_scope_pins`、`_item_digests` 与 `_milestone_delta_facts` 前直接拒绝空 `milestones=[]`（`E_FIELD_MISSING` @ `/milestones`）；`_milestone_delta_facts`（L1764）同时保留 `if not cand_s` 纵深防御，并在 `removed` 非空时核查 `orph_gs`（L1767–L1769：已删里程碑的 REQ 若仍在候选 PRD 中且未重新归属，则 `provable=False` 并列阻断 gap）。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2413、L2419）新增空 `milestones=[]` 拒绝与“删 M3 但 `REQ-03` 仍在候选 PRD”返回 `provable=False` 断言，保留合法纯删除独立末端 M3（`provable=True`、`downstream_drawings==["DRW-0003"]`）断言。
- **R9 P2-1（较早一跳 pin 不可核保留 `prior_pins_unverifiable` 原因）**：
  - `review_checks._hops_preserve_item`（L1672）对 `edge_cache[ek] == "unverifiable"` 返回 `"pins_unverifiable"`，`_check_prior_inputs`（L1752）映射为 `"prior_pins_unverifiable"`。
  - 测试：`test_delta_middle_hop_changed_slice_only`（L2758）新增三代图纸（rev1→rev2 缺订阅项 `T99`、rev2→rev3 pin 相同且等价），断言落 `prior_pins_unverifiable`。
- **R9 P2-2（里程碑行形状校验前置到首次消费前，历史快照失败立即返回）**：
  - `review_checks.document_receipt_inputs`（L1787）与 `_verify_prior_identity`（L1538）调用 `_check_milestones_shape` 校验顶层 `prd`/`milestones` 与逐行 `id`/`req_refs`/`after` 形状，失败即返回 `/milestones/<i>/<fld>` finding，不触发 `TypeError`。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2293、L2306）覆盖候选 `req_refs=1`、`after=1` 与历史快照 `req_refs=1`，均返回精确路径 finding。
- **R9 P2-3（Windows 大小写别名识别正式计划）**：
  - `review_model._is_confirmed_plan`（L78）使用 `os.path.normcase` 比较规范化路径并在提供 `root` 时辅以 `os.path.samefile`；`_milestone_target`（L106）与 `identify`（L118）共用该函数。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2284）把 `DOCS/plan.milestones.json` 加入正式计划别名拒绝与 `identify == ("milestones", "PLAN", None)` 断言。
- **R9 P2-4（无包节点区间先检出已证实确认冲突，不被较早缺原文遮蔽）**：
  - `review_checks._hops_preserve_item`（L1661–L1667）遍历完整中间区间：遇到缺原文（`cached is None and not mf`）记 `saw_unver=True` 并继续检查后续节点，遇到已证实冲突（`mf` 非空）立即上送 finding 并返 `"stale"`，仅在全区间无 stale 时返 `"unverifiable"`。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2518）新增五代里程碑反例（磁盘 rev4、无包 rev2 唯一确认但已覆盖、无包 rev3 两条重复确认），断言 rev5 报 `E_REVIEW_RECORD_STALE` 且 `REQ-01` 标 `prior_evidence_stale`。
- **R9 P2-5（更早无版本旧题面恢复嵌套 `candidates`/`omissions` 原始键序）**：
  - `review_checks.verify_document_receipt`（L1455）在 `lfacts` 重建中按历史生产顺序恢复 `candidates`（`kind, subject, detail`）与 `omissions`（`kind, anchor, req, detail`）。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L3082）验证含非空 `candidates` 的旧 ARCH 包省略 `expected_facts` 从 canonical `facts_file` 回读重放通过。
- **R9 P2-6（项摘要每节点仅算一次 + 机器引文定位到对应切片）**：
  - `review_checks.document_receipt_inputs`（L1798–L1799）与 `_check_prior_inputs`（L1732）复用 `curr_d`，且当已验前报即直接前驱时直接复用 `node["item_digests"]` 作为 `base_d`；`_evidence_preserved`（L1641）仅在 `spans[sp_key]` 切片内检查 `quote`。
  - 测试：`test_delta_prior_replay_requires_historical_facts`（L3114）打点计数验证普通 delta 调用 `_item_digests` 仅 2 次（候选 1 次 + 前驱 1 次）。
- **R9 P3（旧包兼容测试锁定固定历史题面摘要）**：
  - `test_delta_prior_replay_requires_historical_facts`（L3095–L3112）直接硬编码固定历史宿主摘要（R7 排序 `9d5281b2...` 与更早插入序 `5c9f4601...`，不经 `build_doc_prompt` 自生成）交 `verify_document_receipt` 实测重放通过。

## 本轮已跑证据（供核对，无需重跑）

- `tests.test_doc_review_run`（16 tests，保留 8 个原方法名 + 7 条调查测试 + 1 条防回退测试）：exit 0
- `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review`（159 tests）：exit 0
- `codist.arch check arch/ARCH-0001.md --root .`：T02 四文件 ratchet 全绿，仅余 0058/0059 既知项
- `codist.drawing check drawings/DRW-0056.md --root .`：仅余既知 T03 4 项
- `git diff --check`：exit 0
- 行数：`doc_review.py=398/400`、`review_model.py=616/616`、`milestones.py=934/948`、`review_checks.py=1815/1817`

## 请输出

请按 P0 / P1 / P2 / P3 给出问题（若存在，请给具体文件行号、反例路径与最小修法），并给出 R9 全部 10 项（3 P1 + 6 P2 + 1 P3）修复的契约核对表与明确结论（首行或末行写 `verdict: pass` 或 `verdict: fail`）。
