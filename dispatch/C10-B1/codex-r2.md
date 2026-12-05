未发现 P0/P1/P2。

- 三个 service 模块已无直接 `read_text`/`read_bytes`。新增输入模块集中处理文件读取，`anchors_from_text` 保持纯函数。
- `_is_repo_drawing`、`_check_dry_run` 的顺序和注册态行为保持一致。coverage 缺失、`null`、坏 JSON 的处理路径保持区分。`read_review_bytes` 直接返回原始字节并透传 `OSError`。
- 新增 6 项测试覆盖了非法 UTF-8 dry-run、文件替换、锚点替换、coverage 缺失与 `null`、坏 JSON、CRLF 字节保真。原有断言没有删除或弱化。
- 回归收据显示 114 项测试通过，真实输入前后输出一致。`arch check` 仅有预期的 3 条 `E_ARCH_MODULE_UNMAPPED` 和 3 条 `E_ARCH_LAYER_IMPORT_INPUT`。
- 本机没有可用 Python 解释器，未能现场重跑命令。结论依据当前代码、差异和仓库内回归收据。ARCH、文档及其他 `dispatch/` 内容未计入 B1 范围。

REVIEW: pass