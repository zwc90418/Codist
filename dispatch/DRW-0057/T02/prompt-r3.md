# DRW-0057 / T02 返工（r3）：按独立评审的 2×P1 + 4×P2 修

上一轮独立评审判 `fail`：`dispatch/DRW-0057/T02/astra.md`（`P0=0 P1=2 P2=4`）。c1 通过，c2/c3/c4 有缺口。本班职责：**只修这六条**，不扩范围、不动 T01/T03/T04。

## 写集（本轮正式授权）

原 T02 写集 + `tests/test_supervisor_queue.py` + `tests/test_supervisor_wake.py`（**本轮督导明确授权**，见 P2-4）。其余禁写不变：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`（除 `report-r3.md`）。
**新增规矩**：任何超出本清单的文件改动，写进回执前先停下问督导——不要"先改再报"。

## 必须修掉的六条

**P1-1（隔离门不是必经门）** `src/codist/test_isolation.py:17`、`src/codist/closure.py:752`：入口只识别特定参数排列，合法的 `python -B -m unittest …` 会原样执行、不装门。要求：识别**任何** `python*` 带 `-m unittest` 的调用（`-B`/`-O`/`-X utf8`/参数顺序任意），装门后再执行；补一条用例证明 `-B -m unittest` 也被拦截。

**P1-2（隔离违规可能被记成通过）** `src/codist/test_isolation.py:138`、`src/codist/closure_model.py:302`：违规退出 `1`，而声明 `expect_exit=1` 且无 `expect_code` 的反例只看退出码。要求：隔离违规用**独立退出码**（例如 42）或在输出里带专用错误码；收口对 `expect_exit != 0` 的 case 必须要求 `expect_code`（或拒绝把隔离违规当合格证据），并补用例证明"违规退出码 ≠ 任何合格反例"。

**P2-1（子进程违规未必让父测试失败）** `src/codist/test_isolation.py:39`：违规清单只在本进程内。要求：子进程违规要让父测试**确定性失败**（例如把违规写成父进程可读的标记文件并在父测试结束前核，或让子进程以专用退出码结束、由门断言）。

**P2-2（c3 只有 M17 比 gaps）** `tests/test_supervisor_queue.py:417`：把缺口对象固定为 M17 仍能过。要求：M9 与活动图两条用例也比 `gaps`（或抽一个共用断言），证明"写死缺口"在任何分支都过不了。

**P2-3（c4 没证"不动验证开关/凭据"）** `tests/test_m10_runtime.py:195`：可用性探针被替换。要求：断言 doctor 诊断前后进程内 TLS 验证设置（`ssl` 默认上下文/相关环境变量）与仓外凭据读路径**未变**，并保留现有"绕行不改证书"的断言。

**P2-4（未先获准的写集偏离）**：`tests/test_supervisor_wake.py` 那处夹具改动**我判合理**（只补前置配置、没删断言），本轮正式纳入写集；以后超出清单先问。

## 硬约束

- 被改既有 `src/codist/*.py` 净变化 ≤0（当前 `closure.py` 1469、`closure_model.py` 902、`supervisor_wake.py` 400、`doctor.py` 1380、`test_isolation.py` 144、`supervisor_close_packet.py` 60）。
- 不许 `skip`/`expectedFailure`/放宽既有断言/把生产逻辑挪进测试。
- 自评审跑不了就照实写"未跑"。

## 自证与回执

- `tests.test_m10_runtime`（4 条）、`tests.test_supervisor_queue`（12 条）、`tests.test_supervisor_wake`、`tests.test_next_stage`、`tests.test_closure`（若不存在写实际套件名）全绿，贴命令与退出码。
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md` exit 0。
- 回执 `dispatch/DRW-0057/T02/report-r3.md`：六条逐条"怎么修 / 哪条用例证明 / 命令与退出码"、行数表、以及**任何超出写集的改动都要单列**。
