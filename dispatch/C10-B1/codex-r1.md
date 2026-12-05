**结论**

- `drawing_relations` 的正常行为保持一致。仓库图先读盘、解析、比 hash，非仓库图跳过。`check_relations` 的检查顺序未变，已注册缺失 dry-run 时仍跳过新鲜度检查，但继续检查未处置缺口。
- `sources_model` 的目录过滤、排序、锚点编号、围栏跳过、覆盖账本语义和 `document_anchors` 兼容入口均保持一致。`anchors_from_text` 无 I/O。
- `drawing_arch_pin` 的 `read_working_block` 与旧 `_read_arch_body` 等价。`read_review_bytes` 保留原始 CRLF 字节并透传 `OSError`，`snapshot=lambda` 的惰性仍在。
- `05-real-post.out` 与 `06-real-pre-fixed.out` 长度均为 274 字节，SHA-256 均为 `E73686692E5420F68FFF1DBD817775C5087B243B573AC9050E56D386A4655404`。
- 回归证据显示基线 108 项、迁移后 108 项、补充后 114 项均通过。6 个新增测试均存在，断言没有被明显弱化。
- 当前文件行数为 `399 / 428 / 675 / 330`，符合任务中 `drawing_relations ≤403`、`sources_model ≤472`、`drawing_arch_pin ≤723`、`drawing_inputs ≤400` 的范围要求。

**P2**

- `read_repo_drawing` 在 `src/codist/drawing_inputs.py:29` 额外吞掉了 `TypeError`。迁移前 `_is_repo_drawing` 只吞 `OSError`、`UnicodeError`、`ValueError`。当前正常 parser 输入不会触发该异常，但异常集合已经不再严格等价，且没有针对 parser `TypeError` 的回归证据。
- 测试覆盖了同一 root 替换文件，但没有覆盖任务要求的“同一函数连续使用两个不同 root”。`tests/test_drawing_relations.py:216` 和 `tests/test_sources.py:121` 都只验证同一文件路径替换。现有 `test_missing_file_uses_root_not_cwd` 也只验证单个 root。
- ARCH 收据有一处口径差异。`08-arch-check.out` 有 6 条预期错误，但只有 4 条 `W_ARCH_RATCHET_APPROVED` 加 1 条 `W_ARCH_BUDGET_UNCALIBRATED`。C10-A1 的既有收据显示是 5 条 ratchet warning 加 1 条 budget warning。`drawing_arch_pin.py` 当前降到 675 行后低于 ratchet 的 723 行阈值，这解释了 warning 消失，但没有提供 B1 的 ARCH 改前对照收据。
- `git status --short` 并非只有 A1/B1 相关文件。当前还包含 `arch/ARCH-0001.md`、`src/codist/plan_inputs.py`、`dispatch/C10-D4/`、`dispatch/C10-D5/`、`dispatch/C10-DESIGN/`、`dispatch/C10-KICKOFF/` 和 `dispatch/DRW-0019/` 等其它任务内容。B1 允许的代码改动范围本身没有发现越界，但工作区状态不能作为 B1 独立变更集验收。

REVIEW: block