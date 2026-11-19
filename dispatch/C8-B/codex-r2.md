**P2-1、P3-1 均已关闭。** `drawing_audit` 已无直接磁盘读取或目录枚举。`drawing_readers` 只读取事实，finding 由 `drawing_parse` 判定。五个兼容符号均可从 `codist.drawing` 导入，逐一验证 `is` 全为真。

**未发现新 P0/P1。** `check`、`audit`、`close` 均先读图并解析。实测三者遇到非法 UTF-8 都在枚举前返回 `E_BLOCK_NOT_JSON`（退出 2），缺文件都返回 `E_INPUT`（退出 3）。`drawing_readers` 的仓内依赖仅有 domain 层的 `drawing_parse` 和 `drawing_selfproof`。

`arch check` 实跑退出 2，共 27 条 error：4 条模块未映射、22 条导入涉及未归层模块、1 条既有 PRD pin 过期。允许清单仅删 7 行，新增 0 行，棘轮文件无变更。

REVIEW: pass