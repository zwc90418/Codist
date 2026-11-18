# 终审 r10：r9 的两条（目录链接、源码编码）是否关闭，可否签字

你是独立评审（只读 / astra / high）。仓库根 `<repo>`，Python 用 `python`，`PYTHONPATH=src`。

## 变更（相对 r9）

r9 判 2 条 P1，worker（r14）已修：

1. 目录符号链接 / junction 不再静默跳过：`arch_clock.scan` 对源码根与每个目录条目检查
   `is_symlink()` / `is_junction()`，命中就在**该目录路径**报 `E_ARCH_CLOCK_READ`（不跟随）。
2. 源码改为 `ast.parse(path.read_bytes(), filename=...)`，由 Python 按 `# coding:` 声明解码。

现状：32 模块 327 项（326 过、1 跳过＝Windows 无建符号链接特权）；真仓 100 文件 / 12 命中 = 12 登记；
`arch check` 0 阻塞 / 20 告警；候选 105746 字节、`c876cae7…`、`arch_hash` `52c2ad29…` 未变。

## 本轮判定边界（请严格按此，避免无限扩展）

- 判 P1 的条件只有两个：
  A. r9 的两条修复没有真正生效（可复现的静默放行）；
  B. **常规** `.py` 文件（非链接目录、UTF-8 无异常声明）里的时钟调用会漏。
- 以下请判为「已披露边界」，**不算 P1**，但要在结论里点名：
  需要特权的文件系统构造（符号链接/junction 创建失败时）、非 UTF-8 的源码编码（本仓无）、
  动态取值/动态导入（`getattr`/`eval`/`exec`/`importlib`）、裸重命名调用（`t()`）、大小写变体。
- 若你认为某条边界还必须堵，请写成 P2 观察项 + 一句话理由，不要当封锁项。

## 你要做的

1. 复核第 1 条：真实 junction（Windows 可建）在临时根里是否退 2 且指向目录；模拟的 symlink/junction
   检查是否有单测覆盖；`walk` 把目录列成文件名时是否也阻断。
2. 复核第 2 条：`# coding: unicode_escape` 夹具是否退 2 并指向**按声明解码后**的调用行；
   普通 UTF-8（含中文注释）是否仍指向原行。
3. 判「没有放宽」：`tests/test_arch_clock_shape.py` 与 `test_arch_v4_gates.py` 的时钟用例有没有删断言；
   `design_chain_support.py` 的 `FIXTURE_SOURCE_MODULES` 是否等价于原 seed。
4. 复核候选与真仓数值（字节/哈希/命中/告警/`--placeholder`）。
5. 按上面的判定边界给结论：**能不能签字注册**。

## 硬规矩

- 只读；不许写文件、不许改代码；可跑只读命令与单模块测试，不许全量套件、不许注册/rebuild、不许起 codex。

## 输出格式

```
## 总结
<P0/P1/P2 数；能不能签字注册：能/不能 + 一句话>

## 两项复核
| 项 | 关掉了？ | 实测 | 残留 |

## 已披露边界清单
<逐条点名，不算 P1>

## 没有放宽
<证据>

## 候选与真仓
<数值>
```
