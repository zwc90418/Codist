C10-D5 的修复和验证已完成，外层复审待督导发起。

- 引用依赖边现在只从 `ref.revision` 对应且通过注册核验的正文读取 `handover`。正文缺失或核验失败时返回 `[]`。 [drawing_inputs.py](F:/codist/src/codist/drawing_inputs.py:313)
- DRW-0002 rev21 归档已逐字节恢复，机器块哈希与账本第 99 条一致。 [归档核验](F:/codist/dispatch/C10-D5/run/02-archive-restore.out:1)
- 两条新回归在旧实现上均失败，修复后 63 项引用测试全部通过。DRW-0001、0002、0005、0012 的 `--stage full` 均退出 0。 [引用测试](F:/codist/dispatch/C10-D5/run/05-reference-tests.out:1) · [图纸检查](F:/codist/dispatch/C10-D5/run/04-real-drawings.out:1)
- 只读复审在初始化时因 Windows 拒绝访问（`os error 5`）退出。 [blocked.md](F:/codist/dispatch/C10-D5/blocked.md:1)