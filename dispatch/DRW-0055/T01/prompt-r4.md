# T01 r4 施工合同（DRW-0055 / T01 / revision 1）—— 正式阶段严格校验

r3 的 P1-1 未收口：同一份「合法 JSON 但缺必填字段（如 `/channels/0/timeout_s`）」的旧配置，必须做到 **直调探针通过、正式 `review run --type prd` 拒绝**。r3 已论证：放 `probe` 会破坏共享探针兼容，放非 code 的 `reuse` 会违反 C-05 的零读盘；**唯一正确落点是正式运行阶段**。

## 要做的（改 `src/codist/review.py`）

在正式 `review run` 的 **`probe` 成功之后、进入非 code `reuse` 之前**：若 `reviewers.json`（旧布局）存在，对该旧配置复用既有 `review_channel.config_findings` 做**严格校验**，有 finding 就按原码拒绝（`E_FIELD_MISSING` / 路径 `/channel/reuse` 一致），且**不读复用声明**、不进入报告构建。

约束：
- **直调探针与旧 `reuse` 行为一字不改**（共享探针兼容、非 code 零读盘）；
- 合法旧配置、按类型分组的 agents 配置都必须仍能正式跑通；
- 新增行 ≤6（`review.py` 2008→≤2014），不新增全局状态。

## 测试（新文件 `tests/test_m8_review_formal_guard.py`，≤120 行）

三组对照，离线、临时项目 + 假通道：
1. 同一份坏旧配置（删 `/channels/0/timeout_s`）：**直调 `probe` 成功**，**正式 run 退出 2** 且报 `E_FIELD_MISSING`、路径含 `/channel/reuse`；
2. 合法旧配置 + 分组 agents（`review.prd`）各自正式跑通、退出 0；
3. 非 code 的 `reuse` 零读盘（复用既有断言方式）。

用 `python -m unittest tests.test_m8_review_formal_guard` 跑，全绿。

## 禁写

`tests/test_worker_contract.py`、`tests/test_review_channel.py`、`tests/test_agents_config.py`、`tests/test_review_run_path.py`（既有测试一字不改）、`review_channel.py`、`agents_config.py`（本轮不许再动，它们是 r2/r3 的成果）、`prd/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`（除 `report-r4.md`）、`.codist/agents.json`。不许手造 `reviewers.json`。

## 必跑证据

- `tests.test_m8_review_formal_guard`（新，全绿）
- `tests.test_worker_contract` **182 项（1 skip）全绿且未改测试**
- `tests.test_review_channel`、`tests.test_agents_config`、`tests.test_review_run_path`（54 项）
- `py -X utf8 -m codist.drawing check drawings/DRW-0055.md --root . --stage list` → exit 0
- `review.py` 行数 ≤2014；`review_channel.py` 仍 1402 行、AST 语句 1940
- 每条的反向判据（删掉严格校验后对照 1 变红）

## 回执

`dispatch/DRW-0055/T01/report-r4.md`。结论先行 → 改哪几行 → 三组对照实测 → 行数 → 套件 → 未动项。
