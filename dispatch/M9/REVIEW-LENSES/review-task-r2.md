# 代码评审复审任务（R2）：REVIEW-LENSES

你正在对仓库 `F:\codist` 中当前工作区的未提交改动做第二轮（R2）只读独立代码复审。
**只读要求**：不得修改任何文件，不得运行测试套件，只阅读源码、`git diff` 与上轮评审 `dispatch/M9/REVIEW-LENSES/review-r1.md`，核对 R1 全部 4 条 P1 与 6 条 P2 是否彻底修复且未引入新问题。

## 请阅读的文件

1. 任务合同：`dispatch/M9/REVIEW-LENSES/prompt.md`
2. R1 评审报告：`dispatch/M9/REVIEW-LENSES/review-r1.md`（含 4 P1 + 6 P2）
3. 修改的源码：
   - `src/codist/channel_adapter.py`（当前 394 行，上限 400 行）
   - `src/codist/review_channel.py`（当前 1400 行，`arch/ratchet.json` 上限 1415 行）
   - `tests/test_review_channel.py`（含 `ReadonlyReviewOnce` 全部新增用例）
4. `git diff -- src/ tests/`

## R1 10 条 Finding 修复对照（请逐条严审代码确认）

1. **P1-1（不复用历史草稿 / 角色检查）**：`channel_adapter.py` 对 codex 若 `output.json` 非空直接只取它，不回溯旧 stdout；stdout 仅保留单条最后 `agent_message` 或 `role=="assistant"` 消息。agy 若终态 `result` 带文本字段则只取它，不回溯历史 `assistant`/`step_update`；无文本字段时仅保留单条最后 `assistant`。
2. **P1-2（收据验签唯一权威）**：`review_channel.py` 移除所有 `{"request_hash","result"}` 拆封；仅 `channel_adapter._unwrap_codex_receipt` 验签并拆封，hash 不匹配返回 `*_receipt_mismatch` 失败候选，不被业务解析器绕过。
3. **P1-3（线性围栏与 `{` 扫描上限）**：移除正则围栏，改用单趟 `str.find("```")` 线性扫描（最多 32 块）与有界 `find("{")` / `rfind("{")`（各最多 32 个）及 `2 * MAX_ANSWER_BYTES` 累计解码字节预算。
4. **P1-4（stdout 总扫描上限与流式 O(1) 内存）**：`output.json` 命中时完全不读 `stdout.log`；`_stream_records` 流式逐行读盘并设 `_MAX_STDOUT_SCAN_BYTES = 8 MiB` 硬上限，截断时显式返回 `stdout_truncated` 而不误报 0B。
5. **P2-5（真实 Codex stdout-only 路径可达）**：`_native_terminal` 在 `output.json` 缺失或 0 字节时对 `stdout` 最后一条 assistant 消息执行同等 `request_hash` + 非空字符串 + 合法 UTF-8 收据校验，并由真实 `ChannelAdapter(runner=...)` 测试覆盖。
6. **P2-6（回退组真实探针与保留原探针事实）**：回退组经 `_readonly_proof` 独立验只读（不伪造 stub 自比）；当 `execute is channel_adapter.execute` 时真实调 `channel_adapter._default.probe(group)` 并把真实探针结果记入 `probe_result["attempts"]`，不可用即跳过；更新 `actual_group`（满足不可改的 `review_report.py:210` 契约）前保留 `initial_group_index` 与 `initial_group`。
7. **P2-7（孤立代理 Unicode 不逸出）**：`_utf8_bytes` 与 `_check_lenses_obj` 捕获 `UnicodeEncodeError`，返回 `*_encoding_error` 候选并正常回退，不冒泡为 `/artifact` 错误。
8. **P2-8（回退元数据不三份重复占 64 KiB）**：详细 `fallback` 列表仅存于 `probe_result["fallback"]` 一处并按 UTF-8 字节截断每字段且限 `MAX_GROUPS` 条；`proof`（会在报告中出现两处）仅记极简指针 `fallback_from: [group_index, ...]`。
9. **P2-9（混合夹具+真实通道允许回退）**：`pure_fixture` 仅在 `chosen_kind == "fixture"` 且所有组均为 `fake` 时保持单次调用契约；混配真实备用组时正常回退。
10. **P2-10（路径链 + fd 绑定安全读取）**：`read_bounded_file` / `_open_safe` 校验受信根到目标的路径链（拒绝符号链接与 Windows 重解析点/junction）、`O_NOFOLLOW`、`lstat` vs `fstat` `(st_dev, st_ino)` 核对与打开后复检，并复用于 `output.json`、`stdout.log`、`stderr.log` 与 `lens-answer.json`。

## 输出格式

请按以下结构输出：
- 结论摘要（含 `P0: N / P1: N / P2: N / P3: N`）
- 对 R1 的 10 条 finding 逐条核销状态（resolved / open）
- 新发现的 finding（如有，标明级别、文件:行号、问题与修复建议；无则写无）
