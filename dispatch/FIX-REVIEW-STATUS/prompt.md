# FIX-REVIEW-STATUS：run-baseline@2 能如实记录“评审未完成”

你是本仓施工 worker。只改教学记录的 `review` 形状、测试与文档；不跑实验、不改图纸、
不写 Git。修完写 `dispatch/FIX-REVIEW-STATUS/report.md` 与 `receipt.md`，停下等 astra 复审。

## 事实（可复核）

- `codist/run-baseline@2` 在 `outcome=registered` 时强制 `review{rounds,p0,p1,p2,p3}`，
  `rounds>=1` 且 `p0/p1=0`（`src/codist/teaching.py:269-278`）。
- RUN10B 注册成功，但两轮自评审都**没有发生**（CLI/网关失败），
  `dispatch/RUN10B/run.json` 只能写 `rounds=2,p0..p3=0`，读起来像“零缺陷”；
  督导事后 astra 复核的 P1 又无法写进 `review`（p1 必须 0）。
- 操作员要求先修这个问题，并单独 astra 复审。

## 目标

`review` 增加可选 `status` 字段，让记录能区分“评审完成 / 尝试未完成 / 未运行”；
缺省 `status` 仍按 `completed`，不破坏已有记录。

## 合同

### 1. `src/codist/teaching.py`

在 `_check_run_outcome` 的 `review` 分支：

- 允许键：`rounds`、`p0`、`p1`、`p2`、`p3`、`status`。
- `status` 可省略；省略时按 `"completed"`。出现时必须是
  `"completed" | "attempted" | "not_run"` 之一，否则 `E_FIELD_OUT_OF_RANGE`。
- `rounds` 仍是整数：
  - `status == "completed"`：`rounds >= 1`；
  - `status == "attempted"`：`rounds >= 1`（表示尝试轮数）；
  - `status == "not_run"`：`rounds == 0`。
- `p0`、`p1` 仍必须为 0；`p2`、`p3` 仍为 >=0 整数。
- `review` 仍必须在 `outcome=registered` 时存在；不新增顶层字段。
- 不改变 `reviewed_lines`、`debt`、`rerun.record`、gates.log 复算等任何其它逻辑。

### 2. 测试（`tests/test_worker_contract.py` 的 `Teaching`）

在 `test_c5`（或相邻的 record 校验测试）增加至少五条断言：

1. 现有合法记录（无 `status`）仍通过；
2. `status:"attempted"`、`rounds:2`、`p0..p3=0` 通过；
3. `status:"not_run"`、`rounds:0`、`p0..p3=0` 通过；
4. `status:"completed"`、`rounds:0` 被拒；
5. 未知 `status` 被拒。

用现有夹具写法复制记录、改字段，不要新增大型夹具。

### 3. 文档

- `docs/WORKER.md` 的 Teaching 段（:140 附近）补一句：
  “`review.status` 可写 `completed` / `attempted` / `not_run`；缺省 `completed`。
  `attempted` 表示尝试过但没有有效报告，`not_run` 表示未运行；两者都不等于零缺陷。”
- `docs/DISPATCH-TEMPLATE.md` 的“里程碑收口”条（:29）补同样一句，控制在一行内。
- 不改标题层级、不改 `##`/`###` 数量。

### 4. 验证（证据落 `dispatch/FIX-REVIEW-STATUS/run/`）

1. `py -m unittest tests.test_worker_contract.Teaching -v` → `01-teaching.out`
2. `py -m unittest tests.test_worker_contract -v` → `02-worker-contract.out`
3. `py -m codist.closure check --milestone M7` → `03-closure-m7.out`
   （真实根 M7 仍应 `ok:true / gaps:0`；只读，不 `confirm`）

`py` 不可用时用已安装 Python 3.12，`PYTHONPATH=src`，收据写明。

## 边界

只改 `src/codist/teaching.py`、`tests/test_worker_contract.py`、`docs/WORKER.md`、
`docs/DISPATCH-TEMPLATE.md`、`dispatch/FIX-REVIEW-STATUS/**`；
不写 Git、不跑实验、不改 RUN10B 记录、不发起评审。

## 报告与收据

- `report.md`：首行 `STATUS: done`；≤1 屏；写清新状态语义、五条断言、3 条命令退出码、
  M7 收口是否仍绿。
- `receipt.md`：逐条命令 + 退出码 + 行号。
