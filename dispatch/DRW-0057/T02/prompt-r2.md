# DRW-0057 / T02 返工（r2）：把 `tests/test_supervisor_queue.py` 纳入写集并改到新合同

你上一轮交付的四条 case 我本机复跑全绿（`tests.test_m10_runtime` 4 tests OK），但**留下一处真实回归**：

```
tests.test_supervisor_queue.QueueExhausted.test_milestone_coverage_gates_stage_close
KeyError: 'missing_projection'  (tests/test_supervisor_queue.py:416)
```

原因正是你报告的：close 包不再带硬编码字段，而该测试还在断言旧形状。它不在图纸 T02 的 `declarations.writes` 里——**这是图纸的遗漏，不是你的错**。本轮督导把它**加进你的写集**，其余约束不变。

## 本轮只做三件事

1. **改 `tests/test_supervisor_queue.py:416` 附近**：把断言从"存在硬编码的 `missing_projection`"改成"包里的**真实目标 / 命令 / 缺口**来自本 tick 已验证事实"。**不许**把它降级成"只断言键存在"——要能区分"真实缺口为空"与"缺口被硬编码/写死"，原测试的意图（`stage=close` 前的里程碑覆盖门）必须保住。
2. **跑绿**：`py -X utf8 -m unittest tests.test_supervisor_queue`（当前 1 error）与 `tests.test_m10_runtime`（当前 4 OK）都要绿；再跑 `tests.test_next_stage`、`tests.test_closure`、`tests.test_supervisor_wake`、`tests.test_doctor`，有红就一起修（这些都在你写集里，除 `test_supervisor_queue.py` 是本轮新增）。
3. **不要动** `src/codist/supervisor_wake.py` 里已经正确的构造逻辑；若改测试时发现构造器漏了 AC-222/c3 要的字段，先补构造器（净增 ≤0），再改测试。

## 硬约束（不变）

- 写集在原 T02 基础上**新增** `tests/test_supervisor_queue.py`；其余禁写不变（`prd/arch/drawings/ledger/reviews/dispatch` 一律不动）。
- 被改既有 `src/codist/*.py` 净变化 ≤0；新模块 ≤400。
- 不许 `skip`/`expectedFailure`/放宽既有断言。
- 自评审跑不了就照实写"未跑"（督导会补），不得伪造结论。

## 回执

`dispatch/DRW-0057/T02/report-r2.md`：回归是怎么修的（改了哪几行、新的断言证明什么）、两个套件的命令与退出码、行数前后、以及你**没有**动 `missing_projection` 之外任何既有断言的理由。
