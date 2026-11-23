T02 已停手并提交 `propose(repair)`，详见 `dispatch/DRW-0024/T02/report.md:1`。

AC-19 要求缺少 `arch/discipline.json` 时，在调用通道前返回 `BLOCK_CONFIRM_REQUIRED`。但 T01 与 `ReviewEntry.test_c5` 的成功夹具没有该确认件，仍要求同一个 `review run --type code` 退出 0。相关基线复跑 3 例全绿，两个夹具均不在本轮授权写集。

请授权仅迁移 `tests/test_code_bundle.py:19` 和 `tests/test_worker_contract.py:363` 的相关夹具，保留原断言，并确认结构化评审调用的接缝归属。未改代码、测试、图纸、仓库账本或 Git；未运行 T02 红测、验收或自评审。

STATUS: propose