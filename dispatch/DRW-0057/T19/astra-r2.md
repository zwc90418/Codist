verdict: pass

1. R1 的 P2 已关闭。`src/codist/closure.py:1164` 的 `try` 同时包住源目录判定和 `mkdir`。若暂存树中的普通文件 `RUN` 与待建目录 `run/` 碰撞，`mkdir` 不会覆盖文件；抛出的 `FileExistsError` 由 `src/codist/closure.py:1167` 转为 `InputError("E_HEAD_MISMATCH", ...)`，并以 `from exc` 保留原始异常。收口不会在碰撞后继续。
2. 未发现 R2 引入新问题，也未见越出 T19 写集的改动。两种只读计数结果一致：实现 1500 行（净增 1，棘轮余量 0），测试 227 行（净增 40）。注释说明了为何只镜像空目录、不复制内容、不计入输入身份。本次未运行测试，未修改文件。

- P0：无
- P1：无
- P2：无