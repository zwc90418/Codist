## 总结

**P0：0；P1：0；P2：0。能签字。** r9 两条 P1 均已关闭；未发现本轮约定的普通 `.py` 调用形态静默漏报。**当前不能直接注册**：还须补齐评审占位记录，复跑 `arch check --placeholder` 通过后再注册。

## 两项复核

| 项 | 关掉了？ | 实测 | 残留 |
|---|---|---|---|
| 目录 symlink / junction | 是 | r14 的[真实 Windows junction 收据](F:/codist/dispatch/C4/run/05-clock-scan.out:25)记录退出 `2`，唯一错误是 `E_ARCH_CLOCK_READ@src/codist/probe_dir`，没有跟随到 `leaf.py`。本轮从生产 `arch check` 入口用内存夹具复验：junction 列在目录栏、目录 symlink 列在文件名栏，两者也都退出 `2`，只报该目录。 | 本轮只读，未新建链接。真实 symlink 的收据是 `WinError 1314` 跳过，不计为通过；[单测](F:/codist/tests/test_arch_clock_shape.py:196)另覆盖源码根与嵌套目录的两种链接判定。 |
| 源码编码与行号 | 是 | 本轮向同一生产入口提供原始源字节：`# coding: unicode_escape` 退出 `2`，唯一错误指向解码后的 `leaf.py:3`；无编码声明、含中文注释的 UTF-8 对照也退出 `2`，指向原始 `leaf.py:2`。两者报出的调用都是 `date.today()`。 | 不依赖猜测编码；本仓 100 个源文件独立检查均为 UTF-8。 |

## 已披露边界清单

以下均不计 P1：① 权限不足导致真实 symlink 或 junction 无法创建；② 非 UTF-8 源码，本仓无此类文件，特殊声明已用夹具验证；③ 动态取值或导入（`getattr`、`eval`、`exec`、`importlib`）；④ 裸重命名调用 `t()`；⑤ 大小写变体。

## 没有放宽

相对 r9，未发现删除既有时钟断言。[形态测试](F:/codist/tests/test_arch_clock_shape.py:72)仍同时核对退出码、错误码和精确位置；[v4 门禁测试](F:/codist/tests/test_arch_v4_gates.py:192)仍覆盖已登记放行、新增或过期拒绝、修复后放行，以及无效登记不能遮住调用。独立比较确认，`FIXTURE_SOURCE_MODULES` 与原 seed **8 项同名、同序**。既有[定向测试收据](F:/codist/dispatch/C4/run/04-target-tests.out:1)为 32 模块、327 项、326 过、1 跳过；本轮未重跑套件。

## 候选与真仓

- 候选 **105746 字节**；SHA-256 `c876cae7802f7c3a534740deac390718c5f0b5d3c27b621e50d71e43a5a08a65`；机器块 `arch_hash` `52c2ad29ab4b266c33c8744d15c0d5a08657b8c298b4e6c5b741df3871584b57`。均已重算，与 r9 一致。
- 真仓扫描 **100 文件、12 命中、12 登记**；逐 `(path, line)` 的次数完全一致，扫描错误为 0。
- 普通 `arch check` 退出 `0`：**0 阻塞、20 告警**（需求未覆盖 14、已批准的规模增长 5、预算未校准 1）。加 `--placeholder` 退出 `2`，唯一阻塞是 `E_PLACEHOLDER_MISSING`，告警仍为 20。本轮未写文件、未注册、未重建。