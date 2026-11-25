<!-- preflight: task=DRW-0025/T04 drawing=DRW-0025 stage=build write=src/codist/supervisor_queue.py,tests/test_supervisor_queue.py,dispatch/DRW-0025/T04/ -->

# 裁定 R4（T04）：修 CP-1（带时刻的授权来源被误拒）+ 把 L4 缺口写死

独立复审第二轮 `dispatch/DRW-0025/T04/review-r2.md`：6/7 已认可，剩 **1 条 P1 + 1 条 P2**。

## 1. P1（必修）：`capability_ref` 里的冒号时刻被当成分隔符

反例：`operator@2026-11-25T08:00:00+08:00:design confirmation`。
`src/codist/supervisor_queue.py:195` 按**第一个**冒号切用途，得到 `00:00+08:00:design confirmation`，
于是对象/版本/用途/有效期全都匹配也被误拒成 `BLOCK_CONFIRM_REQUIRED`。

修法：用途取**最后一个**冒号之后的部分（`ref.rsplit(":", 1)`），并**同时**：

- 新增正例：用上面那条**带时刻**的授权来源 → 必须推进成功；
- 保留既有反例：同对象同版本但用途是 `ratchet` → 仍停 `BLOCK_CONFIRM_REQUIRED`；
- 证据落 `run/19-*`（正例）、`run/20-*`（反例仍拒）。

## 2. P2（按「不放伪 L4」处置，但要写死）

`AC-199/c5` 要求收口时「交 REQ-169 产 L4」。REQ-169 的 L4 生成入口**目前不存在**
（`src/codist/ledger_view.py` 只有 1/2 级投影）。你已经正确地**没有**放假 L4，并在包里写
`missing_projection: REQ-169`。本轮要求把它写死，不要只留在 report 的一句话里：

`dispatch/DRW-0025/T04/known-risks.md` 追加一条，至少含：

- `id: R2-L4`；
- `criterion`: `AC-199/c5`、`REQ-173`（引原文片段）；
- `现状`: 收口唤醒包写 `missing_projection: REQ-169`，测试断言包内**没有** `l4`；
- `解除条件`: REQ-169 的 L4 生成入口落地并比对其输出（不是"以后再说"）；
- `owner`: `supervisor`；`due`: `2026-12-31`；`归属`: `M9 收口评审必须正面回答，或由 operator 显式接受该缺口`。

**不许**为了变绿去伪造 `l4` 字段、改 `tests/test_supervisor_queue.py:389` 的「无 l4」断言、
或把 c5 的判据删掉。

## 3. 收尾

- 复跑 `py -X utf8 -m unittest tests.test_supervisor_queue tests.test_gate_decoupling` → 0，落 `run/21-targeted.out`；
- `report.md` 追加「评审 R2 处置」一小节：CP-1 已修 + 证据文件；L4 缺口已入 `known-risks.md`；
- 不跑自评审，督导会再发一轮独立复审。
