# 只读独立复审任务（R2）：DRW-0058 / T01「门禁一致性 A1+A2：受理钉 basis + 收口两栏」

你是只读复审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**；只阅读本轮修改后的源码、图纸与测试代码，核对 R1 报告（`dispatch/DRW-0058/T01/astra-r1.md`）全部 3 条 P1 + 5 条 P2 是否逐条闭环，并检查是否引入新缺陷。

## 评审范围（仅审查本任务写集 7 个文件）

请忽略并行任务的工作树改动（如 `review_channel.py`、`review_transport.py`、`test_doc_review_run.py`、`dispatch/M10/status.md`）：

1. `src/codist/closure_policy.py`（实测 384 行，≤400）
2. `src/codist/ledger_shapes.py`（实测 605 行，≤605，+0）
3. `src/codist/ledger_core.py`（实测 1106 行，≤1106，+4）
4. `src/codist/submit.py`（实测 719 行，≤720 / ≤726，+7）
5. `src/codist/closure_model.py`（实测 918 行，≤933 / ≤936，-12）
6. `src/codist/closure.py`（实测 1506 行，≤1513，+6）
7. `tests/test_m10_gate_consistency.py`（C-01 / C-02 离线测试）

## R1 发现逐条修复清单（请逐条核验源码与测试）

1. **R1 P1-1（`closure_policy.py`：`drawing.validated` 强制校验 + 激活版缺验证 fail-closed）**：
   - `latest_validated_drawing`：若存在 `drawing.activated` 则仅返回 `by_rev.get(activated_rev)`，缺对应验证事件时返回 `None`（不回退到旧版）。
   - `resolve_acceptance_basis`：显式传 `basis`/`policy_id`/`red_refs` 时若无匹配 `drawing.validated` 立即报 `E_LEDGER_SCHEMA`；同时校验 `task_id in validated["payload"]["task_ids"]`；仅在无验证事件且未显式要求钉基时返回 `None` 以保持旧夹具形状。
2. **R1 P1-2（`closure_policy.py`：区分历史回放策略闭集与新受理策略）**：
   - 历史回放（`validate_acceptance_basis` / `ledger_core.validate_payload`）允许 `legacy@1` 与 `gate-consistency@2`。
   - 新受理入口（`resolve_acceptance_basis` → `submit.accept_code`）无论顶层 `policy_id` 还是显式 `basis.policy_id`，均只允许 `CURRENT_POLICY_ID`（`gate-consistency@2`），传 `legacy@1` 以 `E_LEDGER_SCHEMA` 拒绝。
3. **R1 P1-3（`submit.py` + `closure_policy.py`：从匹配图纸哈希的任务块自动提取红探针，显式 `red_refs` 作为一致性断言）**：
   - `submit.accept_code` 通过 `ledger_store._waiver_input_bytes` + `drawing_parse.parse_document_bytes` 读取 `drawings/<drawing_id>.md`，连同 `drawing_schema.drawing_hash` 注入 `closure_policy.resolve_acceptance_basis`。
   - `_verified_task_red_refs` 核对图纸 `drawing_id`/`revision`/`drawing_hash` 与已验证事件一致后，从本任务块提取权威 `expected_refs`；未传 `red_refs` 时自动钉入 `expected_refs`，显式传入遗漏红步或其他任务引用（如 `C-99`）时以 `E_LEDGER_SCHEMA` 拒绝；`tests/test_m10_gate_consistency.py` 已补「有红步但不传列表」「传他任务引用/漏红步」「图纸哈希漂移」实测用例。
4. **R1 P2-1（`closure_policy.py`：区分从未受理与历史无 `basis` 受理）**：
   - `evaluate_two_columns` 按 `k in bases` 区分：未受理任务不走 `legacy@1`，记 `accepted=False, status="unaccepted", policy_id=None, ok=None`，列入 `historical.unaccepted_tasks` 且不计历史通过；仅 `k in bases and bases[k] is None` 的历史已受理任务走 `legacy@1`。
5. **R1 P2-2（`closure_policy.py`：历史栏 `unittest discover` 严格覆盖证明）**：
   - `_unittest_parse` + `_discover_covers_target` 解析 `-s`/`-t`/`-p` 并拒绝 `-k` 或未知选项；仅当目录前缀与模块文件模式（排除类名/方法名段）可证明包含红探针目标时才判历史覆盖，否则保留缺口；用例覆盖错误目录 `tests/beta`、模式不匹配、`-k` 过滤与合法覆盖。
6. **R1 P2-3（`ledger_core.py`：顶层缺键与 `basis` 错误分类顺序）**：
   - `validate_payload` 先判顶层形状；仅当 `event_type == "task.accepted"` 且唯一形状违规是 `basis` 类型错误（`len(shape_problems) == 1 and shape_problems[0].startswith("basis ")`）时才归类为 `E_LEDGER_SCHEMA`，`{"basis": None}`（同时缺 `task_id`）在写入与回放均保持 `E_SEGMENT_TAMPERED`。
7. **R1 P2-4（`closure_policy.py`：`task_accepted_payload` 哨兵区分未传与显式传 `None`）**：
   - 使用 `_UNSET` 哨兵；未传 `basis` 省略键（历史形状），显式传 `basis=None` 统一报 `E_LEDGER_SCHEMA`。
8. **R1 P2-5（`closure_policy.py`：删除第二份回退 L1 判定）**：
   - 已彻底删除 `_fallback_evaluate_l1`；`evaluate_two_columns` 要求显式注入唯一 L1 权威 `evaluate_l1`（生产为 `closure_model.l1_closure`），保留纯 domain 边界。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

请逐条确认 R1 的 8 项修复状态，并列出任何新发现的 finding（若有）。若全部清零，请写 `verdict: pass` 与 `counts: P0=0, P1=0, P2=0, P3=0`（或仅留 P3 记录）。
