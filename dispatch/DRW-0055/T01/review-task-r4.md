# 独立复审：DRW-0055 / T01 / revision 1（r4）

你是只读复审者。不要改任何文件、不要跑完整测试套件。只读源码、测试与回执。

## 背景

r3 结论：P1-2（平铺配置摘要）与 P2（AST 语句净增）已关闭；剩 **P1-1**——同一份「合法 JSON 但缺必填字段（如 `/channels/0/timeout_s`）」的旧配置，必须 **直调探针通过、正式 `review run --type prd` 拒绝**。r3 论证过：放 `probe` 会破坏共享探针兼容，放非 code `reuse` 会违反 C-05 零读盘，唯一落点是正式运行阶段。

r4（`report-r4.md`）在 `src/codist/review.py` 的正式运行阶段补了这段校验，并新增 `tests/test_m8_review_formal_guard.py`（3 组对照）。

我的复跑：新测试 **3 项 OK**；`test_worker_contract + test_review_channel + test_agents_config + test_review_run_path = 236 项 OK（1 skip）`；`review.py` 2014（预算 ≤2014）、`review_channel.py` 1402 行 / AST **1940**。

## 你要判的四件事

1. **P1-1 真关了吗**：正式入口里新增的严格校验，是否在 `probe` 成功后、非 code `reuse` 之前？失败码与路径是否与基线一致（`E_FIELD_MISSING`、`/channel/reuse`）？是否**不读复用声明**、不进入报告构建？**直调探针与既有 `reuse` 行为是否一字未改**（请指出证据行，而不只是"测试绿"）？
2. **有没有覆盖过头**：合法旧配置、按类型分组的 agents（`review.prd`）是否仍正式跑通？`type=code` 是否完全不受影响（含 `reviewers.json` 存在/不存在两态）？
3. **测试是否可信**：三组对照是否真的走了正式入口与真实 `probe`（不是直接调内部函数冒充）？坏配置那份是否确实删的是 `timeout_s` 而不是别的字段？
4. **容量与写集**：`review.py` ≤2014、`review_channel.py` 仍 1402/1940；是否改了禁写文件（既有四个测试文件、`review_channel.py`、`agents_config.py`、`.codist/agents.json`、`reviewers.json`）。

## 输出

结论先行：**accept / accept-with-notes / reject**；四件事逐条 `pass|fail` + 文件:行 + 反例；列 P0/P1/P2，没有就写"P0/P1/P2 全清零"。不要修改任何文件。
