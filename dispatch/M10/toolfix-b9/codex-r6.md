五处修复已落地，逐项变异均复现了目标失败，恢复后转绿。五组必跑回归、ARCH 检查、图纸检查和 `git diff --check` 均通过。历史夹具已对齐现行注册入口，保留了产物、账本和错误码的精确断言。

`test_baseline_gate` 仍卡在 `docs/DRAWING-CODES.md` 缺少三条码表记录。该文件超出授权写集。用临时副本补齐三行后，码表测试和 245 例基线均通过。补录内容、变异证据和各组退出码已写入 [report-r6.md](F:/codist/dispatch/M10/toolfix-b9/report-r6.md)。

`drawing.py` 减少 1 行，`supervisor_queue.py` 仍为 392 行。本轮改动的模块均在各自棘轮上限内。Git 操作均为只读。

STATUS: blocked