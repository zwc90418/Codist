# 代码评审复审任务（R3）：REVIEW-LENSES

你正在对仓库 `F:\codist` 中当前工作区的未提交改动做第三轮（R3）只读独立代码复审。
**只读要求**：不得修改任何文件，不得运行测试套件，只阅读源码、`git diff` 与上轮评审 `dispatch/M9/REVIEW-LENSES/review-r2.md`，核对 R2 全部 4 条 P1 与 5 条 P2 是否彻底修复且未引入新问题。

## 请阅读的文件

1. R2 评审报告：`dispatch/M9/REVIEW-LENSES/review-r2.md`（含 4 P1 + 5 P2）
2. 修改的源码：
   - `src/codist/channel_adapter.py`（当前 395 行，上限 400 行）
   - `src/codist/review_channel.py`（当前 1400 行，`arch/ratchet.json` 上限 1415 行）
   - `tests/test_review_channel.py`
3. `git diff -- src/ tests/`

## R2 9 条未决 Finding 修复对照（请逐条严审代码确认）

1. **P1-1（最终答复选择）**：`_codex_msg` 对非 assistant 消息返回 `None`，对空 assistant 消息返回 `""` 并覆盖 `last_msg`；agy 对 `type=="assistant"` 无条件覆盖 `assistant_text`（含空串），空最终消息必然清除旧草稿。
2. **P1-2（收据验签唯一权威与摘要绑定）**：`_unwrap_codex_receipt` 除核对 `request_hash` 外强制核对 `content_hash(obj) == result.receipt_hash`（缺收据或摘要不符一律返回 `*_receipt_mismatch`），且 `_native_terminal` 与 `read_channel_outputs` 共用同一个有界 `_records` 扫描器。
3. **P1-3（解析前字节预算）**：`_scan_lenses_text` 在 `json.loads` / `raw_decode` 之前按剩余 UTF-8 字节 `budget` 裁剪窗口并按实际扫描字节扣费（失败用 `exc.pos` 扣费、成功按解码字节扣费）；压力测试包含 `"lenses"` 覆盖了该循环。
4. **P1-4（共享有界 stdout 扫描与截断绝不取前缀）**：`_records` 统一用 `min(_MAX_RECORD_BYTES, rem) + 1` 读取并做精确 `rem == 0 and stream.read(1)` 边界检查；一旦截断，`_native_terminal` 判 `(None, "")`，`read_channel_outputs` 丢弃任何前缀消息直接返回 `stdout_truncated`。
5. **P2-6（回退探针独立记录不污染原计划 `attempts`）**：原 `probe_result["attempts"]` 保持原探针事实不变；回退组的真实探针结果单列 `probe_result["fallback_probes"]` 并显式标明 `config_source: "agents"`，同时保留 `initial_group_index` / `initial_group`。
6. **P2-7（内层孤立代理 Unicode 诊断）**：`_check_lenses_obj` 显式区分 `UnicodeEncodeError`（返回 `encoding_error: JSON 包含非法孤立代理 Unicode 字符`）、`NaN/Infinity` 与嵌套过深，`_extract_lenses` 透传该诊断，不再报 `lenses 缺少 []`。
7. **P2-9（纯夹具单次调用契约前置截断）**：进入循环前若 `pure_fixture` 为真直接 `ordered = ordered[:1]`，首组 `ok=False` 也不再执行第二组 fake；混配真实通道仍正常回退。
8. **P2-10（全路径统一安全读取与拒绝 `..`）**：`_safe_chain` 显式拒绝 `".." in path.parts` 并先校 `path.resolve().is_relative_to(target)` 再逐段查重解析点/符号链接；`_records`、`_has_denied`、`_read_object`、`read_bounded_file` 全部走 `_open_safe`（且 `_has_denied` 亦受 `_MAX_STDOUT_SCAN_BYTES` 约束）。
9. **新增 P2（三栏结构不合格触发回退）**：新增 `_structural_problem` 检查 `review_lenses._findings`、`biz.coverage`、`break.{diff,callers,boundaries}`、`arch.evidence`；在非 `pure_fixture` 路径中若首选组返回缺 `findings` 或结构不合格的 JSON，记为本组失败并回退二号（合格答案中携带代码 findings 不会触发换组）。

## 输出格式

请按以下结构输出：
- 结论摘要（含 `P0: N / P1: N / P2: N / P3: N`）
- 对 R2 的 9 条未决 finding 逐条核销状态（resolved / open）
- 新发现的 finding（如有，标明级别、文件:行号、问题与修复建议；无则写无）
