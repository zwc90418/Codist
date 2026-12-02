verdict: fail

- **P1 · #2 workspace 锁定未闭环。** `order/./cfg.json` 的原例已修复，但若快照里已有普通文件 `order/cfg.json`，而 workspace 声明为 `order/cfg.json/`，`src/codist/waiver_snapshot.py:70` 只保留带尾斜杠的匹配项，文件本体不入锁集。执行侧却在 `src/codist/closure.py:627` 将该声明解析为文件本体，`src/codist/closure.py:633` 又允许写入与其相等的路径。因此同一命令内暂改并恢复该文件，不触发写入拒绝，命令后的复扫也看不到差异。`tests/test_m10_waiver.py:1462` 未覆盖这一声明。建议在执行前拒绝指向已有普通文件的目录声明，或把该文件本体纳入锁集，并补零写拒绝断言。
- **P1 · #1/#3 临时目录排除已闭环。** `src/codist/ledger_store.py:67` 只为实际目录生成带 `/` 的前缀；`src/codist/waiver_snapshot.py:52` 不会用该前缀排除同名普通文件。原反例中的文件会被复制并计入摘要。
- **P2 · #1 复扫异常已闭环。** `src/codist/closure.py:1077` 记住命令间复扫失败，即使最终复扫成功也会拒绝；最终复扫自身的 `OSError` 在 `src/codist/closure.py:1080` 转为 `E_HEAD_MISMATCH`。

本轮仅作静态复核，未改文件，未运行测试或门禁；C-47～C-49 仍为施工方自证。T12 #7 按操作员裁定单列记债，不计入本结论。