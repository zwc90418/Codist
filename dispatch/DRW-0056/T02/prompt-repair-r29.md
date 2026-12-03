# DRW-0056/T02 修复 R29：单一受信快照管线（结构重构）

先读 `dispatch/M10/investigation-0056-snapshot-pipeline-result.md` 与 `astra-r28.md`。本轮不是补丁，按调查把材料读取收敛为「一次操作一次读取」。

## 写集

`src/codist/review_checks.py`（≤1937，现 1917）、`src/codist/doc_review.py`（≤500，现 477）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。**不得改 `review_store.py`**；若复用注册校验必须给它加“接收已读字节”的接口，写 `blocked-r29.md` 说明精确接口与理由，不要复制一套注册规则、不要压行兑付预算。

## 结构（调查 §1）

1. `load_snapshot(ref, binding)`：本次操作唯一读材料入口。同一缓冲区核对来源类型、`kind/id/rev`、注册内容哈希、pin、可用的受信原文 SHA/长度；候选用调用方已传入的 `raw`；同身份矛盾绑定 → `stale`。
2. `VerifiedSnapshot`：身份、正文/投影类型、`raw/raw_sha256`、解码文本、机器块、一份对象区间索引；展示行、引文归属、消费切片、项摘要、机器事实全部从它派生。注册图纸 JSON/里程碑确认投影只提供契约允许的机器事实。
3. `document_receipt_inputs` 用同一批快照定前驱、算 `scope/facts`、分 `inherited/current/missing`、冻结计划；`_hops_preserve_item` 接已备节点序列；执行器接同一结果，不再按路径补材料。
4. 撤掉 `_reg_material` 读盘路径，合并 `_verified_registered_doc`/`_baseline_block_for` 的来源选择，`_verified_pin_map` 缩为 pin 集合与绑定校验，`_upstream_material_excerpts` 缩为纯选行；收掉 `_pins_status→_block_for`、机器事实取数、`_replay_upstream_lines` 旁路。保留 `_slice_spans` 的对象边界/重复键与 ID/任务 pin 排除，以及逐跳判据。
5. 已验前驱存在但 `baseline_block is None`：复用该已验节点（需原文 SHA/执行 SHA 绑定），否则 `missing`；补 T02 实派断言。
6. 历史 `inherited` 边：按 `exec.delta_policy` 分流，旧策略收据固定正例需覆盖 `current` 与 `inherited` 两类。

## 入口门（调查 §2）

`document_receipt_inputs.ok=False` → **零派题、零传输调用、零 `ASSIGNED_KEYS`、零执行尝试**；在索引 `receipt_inputs["artifact"]` 前处理（失败形状可能只有 `ok/code/findings`）。计划冲突独立于继承项数量，只报 `/input/shard_plan` 并保留原分流，不追加 coverage finding。输入有效但个别键 `delta_missing`：其余 `delta_current` 可派，最终覆盖有缺口整轮失败。

## 验收

19 项 + 新增（快照单读、pin 替换、stale 零派、前驱复用、历史两策略、空继承计划冲突）+ 159 回归全绿、`git diff --check` 0。改判表与 `approval-s4.md` 一致。写 `report-r29.md`；放不下写 `blocked-r29.md`。不 commit、不改图纸/账本/ARCH/reviews、不自发评审。
