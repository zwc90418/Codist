# DRW-0057 / T02 返工（r4）：三条（2×P1 + 1×P2）

回评 `dispatch/DRW-0057/T02/astra-r2.md`：`fail`，`P0=0 P1=2 P2=1`。P1-1、P2-1..P2-4 已关闭；本轮只修三条，不扩范围。

## 1. P1-2 未关闭：`align` 判定仍把隔离违规当合格反例

`src/codist/closure.py:939`、`:944` 的 `_ac_passed` 在 `command` 与 `cases` 两个分支都**不查** `isolation_violation`。于是声明 `expect_exit=42` 且不声明 `expect_code`（或同时声明 `E_TEST_ISOLATION`）仍可匹配违规回执，`closure.py:1033` 因此不报对齐缺口。
`tests/test_m10_runtime.py:155` 的三组反例只覆盖了 `case_results`，没覆盖 `align` 这条路径。

要求：`align` 与 `case_results` 用**同一份**"违规不得作合格证据"的判定（只允许一处实现，不许复制）；补一条**经 align 路径**的反例用例。

## 2. 新增 P1：C-07 经真实收口入口跑不出图纸要求的退出码 0

`drawings/DRW-0057.md:314` 要求 C-07 经真实收口入口运行时退出 0。但外层门在 `src/codist/test_isolation.py:106` 把外层标记传给内层探针；内层故意触发的拒绝会在 `:54` 写这个标记，于是**即使内层测试正确断言了 42**，外层仍在 `:137` 以 42 退出。直接跑套件的 61 项绿覆盖不到这层嵌套。

要求（设计由你定，但必须满足两个性质）：
- 一次**故意触发**的隔离拒绝、且被内层用例正确断言为拒绝时，**不得**污染外层运行的结论；
- 一次**真违规**（被验命令在读取正本后仍报成功）必须让外层失败。
建议方向：违规标记按"本次被验命令"记账（argv + 退出码），外层只在被验命令**退出码为 0（自称成功）却发生过拒绝**时才判违规；被验命令以隔离码失败时算合格反例。

## 3. P2：选项保真——不许静默改跑另一条命令

`src/codist/test_isolation.py:34`、`:42`：解析器只保留 `-O`，丢弃 `-W`、`-X` 的声明值。`python -W error -m unittest …` 会被当成没有 `-W error` 的测试跑，原本该失败的证据可能变绿。
要求：要么原样透传支持的选项，要么对**不支持的选项明确拒绝**（给出错误码与说明），**不许静默丢弃**；补一条 `-W error` 的用例。

## 硬约束

- 写集：原 T02 清单 + `tests/test_supervisor_queue.py` + `tests/test_supervisor_wake.py`（已授权）；**超出清单先停下问**。
- 被改既有 `src/codist/*.py` 净变化 ≤0（当前 `closure.py` 1469、`closure_model.py` 902、`test_isolation.py` 143、`doctor.py` 1380、`supervisor_wake.py` 400、`supervisor_close_packet.py` 60）。
- 不许 `skip`/`expectedFailure`/放宽既有断言。

## 自证与回执

- `tests.test_m10_runtime`、`tests.test_supervisor_queue`、`tests.test_supervisor_wake`、`tests.test_next_stage` 全绿；**另加一条命令**：按图纸 C-07 的方式经真实收口入口跑一次，贴该入口的实际退出码（必须是 0）。
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md` exit 0。
- 回执 `dispatch/DRW-0057/T02/report-r4.md`：三条逐条"怎么修 / 哪条用例证明 / 命令与退出码"、行数表、超写集改动单列。
