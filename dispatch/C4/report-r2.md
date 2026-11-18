# C4-r2：CLI JSON 分栏

STATUS: blocked

生产 `arch check --json` 已输出 `findings` 和 `warnings`，退出码只看 `findings` 的阻塞项。文本输出保持原有 finding 格式，最后打印 warning；`--placeholder` 仍报 `E_PLACEHOLDER_MISSING`，`register --json` 分支未改。

| 命令 | 退出码 | 证据 |
|---|---:|---|
| `python -m codist.arch check <fixture> --root <temp> --json` | 正例 0；预算未校准 0；缺优先级 2 | `run/08-json-split.out`；三组均验证双跑 stdout 字节一致 |
| `python -m unittest tests.test_arch_cli_json tests.test_arch_register` | 0 | 17 项通过 |
| `python -m unittest tests.test_arch_cli_json tests.test_arch_register tests.test_arch_v4_gates` | 1 | `run/09-target-tests.out`；运行 23 项，报 23 处错误（含子测试） |

只告警的真实 JSON 示例：

```json
{"findings":[],"warnings":[{"code":"W_ARCH_BUDGET_UNCALIBRATED","severity":"warn","path":"/drivers/0/calibrated","message":"预算尚未校准"}]}
```

阻塞：`tests/test_arch_v4_gates.py:91` 和 `tests/test_arch_v4_gates.py:122` 都把顶层 JSON 当数组传给 `codes`，导致 `TypeError`。该文件不在写入授权内，原断言未动。下一步：授权该文件的两处解析分别取 `findings`、`warnings`，保留原有码集合和退出码断言，再重跑指定套件。

未运行全量套件或 `arch register` / `arch rebuild` CLI，未执行 Git 写入、签字或评审。
