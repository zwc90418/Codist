# T02 裁定四：AC-19 上线会让所有"临时根跑 review run"的夹具缺确认件——一次性授权迁移

- 时间：2026-11-24T00:30+08:00
- 依据：T02 第 4 轮停手成立。`arch/discipline.json` 成为 `review run --type code` 的前置后，
  任何在临时根里跑这条命令的既有夹具都必须补这份确认件，否则会被 `BLOCK_CONFIRM_REQUIRED` 拦下；
  这不是回归，是 REQ-13 的应有行为。

## 授权（一次给足，免得再一轮）

1. **凡是测试夹具在临时根里调用 `review run --type code`（或经由它）的**，你都可以在该临时根里
   **新增**一份已确认的 `arch/discipline.json`（R1–R22 + M1，`confirmed: true`，`confirmed_by: "supervisor"`，
   `capability_ref` 用测试内固定串）。
2. 明确点名的两个：`tests/test_code_bundle.py` 与 `tests/test_worker_contract.py`；`tests/test_review_channel.py` 同前。
   其它文件若被同一原因打红，同样可以在**夹具建立处加文件**，但**不许删用例、不许放宽断言、不许改被测语义**。
3. 这不是"允许写集"：改动只限夹具 setup 与新增断言；任何生产代码改动仍受原授权集约束。
4. 回执里**逐个列出**你实际加过确认件的测试文件与行号，便于我复核是否越界。

## 接缝归属（你问的那条）

结构化评审调用的接缝在 **CLI 层**：`review run` 负责
「读清单 → 读 `arch/discipline.json` → 组装注入数据（`code_facts` / `changed` / `declared` / `rules` / 状态）
→ 调一次假/真通道 → 把结构化作答交给 `review_lenses` 校验 → 组装报告 → `check` 接收」。
`review_lenses` 只做纯判定，**不读盘、不 import service**。测试可以用假通道替换"通道调用"这一个边界，
但**不许替换报告组装与校验**（那是被测语义）。

## 其余不变

六条 AC 命令逐字、AC-18 反例要能真红、delta 范围要验全、`M8B-DRW0024-REV2` 继续挂账。
