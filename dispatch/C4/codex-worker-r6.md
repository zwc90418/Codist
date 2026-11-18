C4-r6 完成，两条 P1 已修复。时钟闭包现在扫描根包和各级父包现存的 `__init__.py`，共 71 个模块。每条例外只放行一次调用；`drawing_task.py:61` 单次通过，同一行第二次调用报 `E_ARCH_CLOCK_READ`。既有 11 条例外不变。

49 个旧负例、推进门和本轮时钟探针均通过；25 个定向模块共 231 项通过。真实 `arch check` 退出 `0`；加 `--placeholder` 退出 `2`，唯一阻塞是 `E_PLACEHOLDER_MISSING`。

证据和哈希已写入 [report-r6.md](F:/codist/dispatch/C4/report-r6.md:1)，并更新了 [receipt.md](F:/codist/dispatch/C4/receipt.md:1)。机器块未改，实际仍为 21 条 gap，候选哈希不变。未签字、注册、重建、运行全量套件或启动外部评审。