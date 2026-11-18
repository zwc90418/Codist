C6-fix 已通过验证。两处导入夹具改用换行拼接，生成的源码和断言保持原样。三个时钟用例仅过滤 `E_ARCH_LAYER_IMPORT*`，继续精确检查时钟位置、消息及其余 finding。

- 可移植性门禁退出码 `0`。四个指定模块共运行 85 项，`OK (skipped=1)`。
- 首次全量运行时，CLI 子进程找不到 `codist`。设置 `PYTHONPATH` 指向仓库的 `src/` 后，使用指定的 Python 3.12 重跑，`Ran 3121 tests in 583.085s`，`OK (skipped=1)`，失败 0。
- `git diff HEAD -- src arch prd ledger reviews docs` 输出为空。Git 提交受 `.git` 只读权限限制。

[验证回执](F:/codist/dispatch/C6-fix/report.md:1)