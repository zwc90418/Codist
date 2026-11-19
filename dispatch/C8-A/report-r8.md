STATUS: done

## r7 复核项

| 项 | 改法 | 回归证据 |
| --- | --- | --- |
| P1-1 | `arch_register` 改为各子命令延迟导入。`check` 先对 `--root` 调用 `arch_clock.check_seal`。失败时以原有 JSON 或文本格式报 `E_ARCH_CLOCK_STRUCTURE` 并退出 `2`。 | 新增冷导入测试及临时源码树 CLI 测试。缺文件和语法损坏均覆盖两种输出格式，`stderr` 为空。新增临时根直调验封测试，覆盖缺失、字节不符和封印匹配但语法非法三种情况。 |
| P2-1 | 码表和文档表格同步要求恢复核准字节和精确文件名、移除遮蔽项。有意改动须同步更新 `CLOCK_SEAL` 并评审。 | 码表文档的逐行投影测试通过。源码与文档分别为 812 行和 559 行，均零增长。 |
| P3-1 | 裸名 `clock` 仅在为目录、symlink 或 junction 时判作遮蔽。 | 新增普通文件共存正例和两种链接元数据反例。原有同名目录与扩展名反例通过。 |

`arch_clock` 模块 docstring 说明了静态封印范围。它覆盖核准的 19 行原始字节与同目录遮蔽检查。运行期 monkeypatch、`exec`、预置 `sys.modules`、`sitecustomize` 和 `__pycache__` 字节码替换由评审兜底。

## 实测

Python 3.12.9 冷进程执行 `import codist.arch` 后的输出如下。

```text
codist.clock in sys.modules: False
codist.arch_register in sys.modules: False
```

- `-m codist.arch check arch/ARCH-0001.md --json` 退出 `2`，6 条阻断和 5 条告警。完整 JSON 与 `run/02-seal-after.out` 中的 r7 基线逐字一致，含原有 4 条临时红。
- r7 收据中的 19 个定向测试模块运行 283 项，281 通过、2 跳过。另运行 `tests.test_arch_cli_json` 的 10 项，全部通过。
- `src/codist/arch.py` 从 105 行增至 110 行。`src/codist/arch_clock.py` 为 121 行。
