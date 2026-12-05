**STATUS: blocked**。CLI 分栏已实现；阻塞仅在指定套件的两处旧断言。

`arch check --json` 现在返回 `{"findings": [...], "warnings": [...]}`。三组真实调用的退出码分别为：正例 `0`、预算未校准 `0`、缺优先级 `2`；每组双跑的 stdout 逐字节一致。`--placeholder` 仍报 `E_PLACEHOLDER_MISSING`，`arch register --json` 分支未改。

新 CLI 测试和注册回归共 17 项通过。指定三模块套件退出 `1`：`tests/test_arch_v4_gates.py:91` 和 `tests/test_arch_v4_gates.py:122` 仍按顶层数组解析。该文件未获授权，原断言保留。下一步是授权这两处分别读取 `findings` 和 `warnings`，再重跑指定套件。

证据已写入 `dispatch/C4/run/08-json-split.out:1`、`dispatch/C4/run/09-target-tests.out:1`，收据和报告已更新。