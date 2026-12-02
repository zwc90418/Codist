verdict: pass

**结论**
- R2 剩余 P1 已关闭：`src/codist/drawing.py:1219-1225` 不再在磁盘正本缺失时回退到内存块哈希。
- 磁盘缺失、不可读、解析失败、身份/版本不符或哈希漂移时，`live_hash` 会变为空或新哈希；门禁校验及后续工作区保护均会拒绝收口。
- `drawing.closed` 的追加位于全部校验之后，失败路径不会写入事件。
- C-27 2c 已覆盖删除 `drawings/DRW-9003.md` 后传入旧 H1，并断言 `E_FIELD_MISSING` 与零 `drawing.closed` 写入（`tests/test_m10_adjudication.py:361-369`）。
- 目录存在性条件保留了无 `drawings/` 的纯账本夹具兼容性，同时阻断真实工作区中的缺失正本旁路。

P0
- 无。

P1
- 无。

P2
- 无。

未运行测试套件或任何写盘命令。