**T01 因授权前置未满足，未开工。** 已写阻塞回执 `dispatch/DRW-0057/T01/report.md:1`，未改源码、图纸或账本，未触碰 T02–T04。

- `DRW-0057` rev1 只有任务级激活，缺图级 `drawing.activated`；施工门返回 `E_DRAWING_NOT_ACTIVE`。
- 新模块 `drawing_rituals` 缺图纸要求由督导登记的 `arch.module.provisional` 映射。

用 Python 3.12.9 直连复跑：图纸 `--stage list` 与 ARCH 检查均退出 `0`；120 项相关基线测试通过，督导预算套件有两条配置写入失败。五条验收用例及自评审均未运行。

**续作条件：**请督导补齐两项前置，并确认 `codist.next --json` 指向 T01 后再恢复施工。