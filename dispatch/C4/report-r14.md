# C4-r14 收据：时钟门目录链接与源码编码

STATUS: done

## 真仓验证

- `arch check arch/ARCH-0001.md` 退出 `0`，0 阻断、20 告警；加 `--placeholder` 退出 `2`，唯一阻断是 `E_PLACEHOLDER_MISSING`，告警仍为 20。两种检查各跑两次，输出字节一致，见 `run/03-arch-check-after.out:1`。
- 扫描 100 个 Python 文件，12 次命中与 12 条登记逐 `(path, line)` 计数完全一致，见 `run/05-clock-scan.out:1`。
- 候选 `arch_hash`：`52c2ad29ab4b266c33c8744d15c0d5a08657b8c298b4e6c5b741df3871584b57`；105746 字节；SHA-256：`c876cae7802f7c3a534740deac390718c5f0b5d3c27b621e50d71e43a5a08a65`，均不变（`run/03-arch-check-after.out:75`）。
- 12 条允许清单文件字节不变（2294 字节；SHA-256：`149428cdec4f4dc34d238a869776c163a7a904f45b310ea19034cc261ae9b4b9`）。

## 四格实测

使用临时根走生产 `arch check` 入口，退出 `2` 的四格均只报 `E_ARCH_CLOCK_READ`（`run/05-clock-scan.out:24`）。

| 输入 | 退出码与定位 |
| --- | --- |
| `src/codist/probe_dir` 为目录链接，目标含 `date.today()` | 真实 Windows junction 退出 `2`，定位 `src/codist/probe_dir`，不报目标内的调用行；真实目录符号链接因 `WinError 1314`（没有所需特权）跳过，无退出码。 |
| 同一内容置于普通目录 | 退出 `2`，定位 `src/codist/probe_dir/leaf.py:2`，报告 `date.today()`。 |
| `# coding: unicode_escape` | 退出 `2`，定位 `src/codist/probe_dir/leaf.py:3`，报告按声明解码后出现的 `date.today()`。 |
| 普通 UTF-8（无编码声明，有中文注释） | 退出 `2`，仍定位 `src/codist/probe_dir/leaf.py:2`，报告 `date.today()`。 |

## 回归与边界

- Python 3.12.9，`PYTHONPATH=src;.`；`python -B -X utf8 dispatch/C4/run/probe_r12.py` 退出 `0`，重跑并刷新 `run/02-gate-probes.out`、`run/03-arch-check-after.out`、`run/04-target-tests.out` 和 `run/05-clock-scan.out`。49 个既有临时根负例仍无事件或快照。
- 32 个定向模块退出 `0`：327 项，326 通过、1 跳过；聚焦组退出 `0`：39 项，38 通过、同一项跳过。源码根与子目录的 `is_symlink` / `is_junction` 模拟检查均通过，目录符号链接被 `walk` 列作文件名时也能阻断（`run/04-target-tests.out:1`）。
- 未改候选、允许清单或其他 `src/`；未做真仓注册、签字或重建，未跑全量套件，未发起 Codex 评审。
