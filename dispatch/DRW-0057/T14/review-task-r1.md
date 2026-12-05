# DRW-0057 / T14 独立代码评审委托（R1，只读、不跑测试套件）

你是独立评审员（`gpt-6.2-astra`）。**严格只读，不修改任何文件，不运行测试套件或任何写盘命令**。

## 评审范围（T14 写集）

请逐一阅读并严格审查以下文件：

1. `src/codist/gate_adjudication.py`（新建，domain 纯函数，378 行）
2. `src/codist/ledger_shapes.py`（`finding.adjudicated@2` 显式分流 + `gate_adjudication@1` grant scope）
3. `src/codist/ledger_core.py`（`finding.adjudicated` 形状拒绝码统一为 `E_LEDGER_SCHEMA`）
4. `src/codist/drawing.py`（`check_file` 注册消费 + `close_drawing` 锁内复核）
5. `src/codist/closure.py`（`_collect_fixed` 在 `findings` 形成后、`apply_milestone_waivers` 前消费 + `_public` 单列输出）
6. `src/codist/closure_model.py`（`summary_entries` / `_is_verified_entry` / `three_column_report` / `decision_summary` / `format_three_columns` 展示 domain 投影）
7. `src/codist/closure_debt.py`（`_disposition` 改为调用 `gate_adjudication.decide_debt`，不再把 proof 哈希当制品哈希）
8. `src/codist/supervisor_brief.py`（`extract_context` / `render_brief` 消费 `gate_wrong_todos` / `brief_escalations` / `rubric_calibrations`）
9. `tests/test_m10_adjudication.py`（新建，AC-214/c1–c5 与 C-42）
10. `tests/test_event_payload_shapes.py`（L390 `finding.adjudicated` 期望码改为 `E_LEDGER_SCHEMA`）
11. `tests/test_m10_debt.py`（L381 改为 malformed `@2` 负例，不再断言缺 `fid`/`verdict`）

对照基准：
- `prd/PRD-0001.md` 的 REQ-188（L2323）与 AC-214（L6527）
- `dispatch/DRW-0057/T07/investigation.md`（本轮施工裁定）

## 重点追问清单（必须逐条正面回答）

1. **真实消费路径 vs 夹具代证**：
   - 注册（`drawing.py` `check_file` / `drawing register`）、关图（`drawing.py` `close_drawing` / `drawing close` 锁内）、收口（`closure.py` `_collect_fixed` / `closure check` & `confirm`）、债务对账（`closure_debt.py` `_disposition`）、升级简报（`supervisor_brief.py` `extract_context` + `render_brief`）这几处，**每一条是真实消费路径还是夹具代证**？
   - C-26（`test_adjudication_unblocks_same_hash`）与 C-27（`test_adjudication_bound_to_hash`）是否逐一经过了注册、关图、收口、债务四条真实入口，还是只测了纯函数/债务夹具？
2. **契约精确性（六键最小面 + 显式分流）**：
   - `finding.adjudicated@2` 是否严格只接受 `schema`、`source`、`code`、`ruling`、`reason`、`artifact` 六键？是否禁止 `fid`/`verdict` 及额外键？
   - v1 `finding.adjudicated` 的合法集合、旧消费者 `review_debt.adjudicated_ids`、`ledger verify --full` 是否完全不受影响？
3. **proof 哈希 vs 制品哈希**：
   - `closure_debt.py` 是否彻底杜绝把 `evidence["sha256"]` 当作 `artifact.hash`？制品改 1 个字节而 proof 文件不动时，全部四处消费路径是否均失效阻断？
4. **操作员授权唯一绑定**：
   - `grant.recorded` 的 `scope.kind="gate_adjudication@1"` 是否严格校验对象、`artifact` 引用（`<kind>/<id>@<rev>:<hash>`）、`code`、有效期、未撤销，且要求**恰好一条**（零条或多条、事后补签均拒绝）？
5. **四类不可裁决闭集与防绕过**：
   - 账本连续性/哈希/CAS、制品哈希绑定（含 `E_PRD_HASH_MISMATCH`）、认证与 capability（含 `E_CAPABILITY`）、REQ-178 四禁区（含 `BLOCK_VERDICT_CONFLICT`）是否按底层类别判定？换别名码、改文案、伪造 `fid` 能否绕过？
6. **待办 / 升级 / 校准与幂等回放**：
   - `gate_wrong` 是否逐笔生成带 `owner` + `due` 的待办，同码第 3 次是否进升级简报？
   - `review_wrong` 是否只入 rubric 校准、不解除门禁、不生待办、不升级？
   - 重复回放是否不重计、不写事件？
7. **架构纪律（R1–R22）与纯函数边界**：
   - `gate_adjudication.py` 是否零 I/O、零账本写入、零墙钟、不调 CLI？
   - 写集外文件是否一字未动？是否存在删既有校验或越权行为？
   - `drawing.close_drawing` 锁内复核在「磁盘改 1 字节但调用方传旧内存块」或「未注册先关图」等边界上是否有隐藏漏洞？

## 输出格式要求

请严格输出：
- 首段给出明确结论：`verdict: pass` 或 `verdict: fail`（仅在零 P0 且零 P1、且无阻断级 P2 时给 `pass`）。
- 逐条回答上述 7 个重点追问。
- 按 `P0` / `P1` / `P2` 列出所有发现（每条给精确 `file:line`、复现路径与修复建议；无则写 `无`）。
