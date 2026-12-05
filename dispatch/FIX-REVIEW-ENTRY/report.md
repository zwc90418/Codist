STATUS: done

- `scripts/review_sandbox.py:46` 提供督导在沙箱外调用的入口：验证路径，将原始 prompt 字节送入只读 Codex 的 stdin，并返回其退出码。`--dry-run` 只打印 JSON argv，不创建输出目录、不启动评审。
- argv：`codex exec -m <model> -c model_reasoning_effort=high -s read-only --skip-git-repo-check -C <root> [--add-dir <dir> ...] -o <out> -`；默认 `gpt-6.2-astra`。
- `docs/DISPATCH-TEMPLATE.md:31` 明确冷启动/沙箱轮由督导发起评审，worker 等报告落盘再注册或收口。
- 退出码：单测 `0`（4 项通过）、`--help` `0`、`--dry-run` `0`、`codist.doctor --skills` `0`。原始输出与行号见 `dispatch/FIX-REVIEW-ENTRY/receipt.md:1`。
- 不解析评审内容、不写账本、不读 DSH 凭据；未改图纸、skill 或 RUN10B 产物，未操作 Git、未跑冷启动或发起评审。实现与本地验证完成，等待独立 Astra 复审。
