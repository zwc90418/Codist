**T05 已停工，等待督导裁定。** C-01 按预期真失败；C-02～C-04、16 项投影测试和 88 项相邻回归均通过，但第 4 轮自评审仍有 3 项 P1，未写通过回执。

- **阻塞点**：`dispatch.requested` 只把图纸修订写进指纹。临时账本复现了 rev2 激活后，rev1 的失败被误计为 rev2 的尝试和上轮失败。
- **已取证**：L1 实测 587 字节，普通派发提供方夹具 515 字节，真实 CLI 518 字节；活跃 L2 为 111 字节，空 L2 为 0 字节。`--help` 通过，架构检查只新增预期告警。
- **待裁定**：请指定可核验的派发修订来源，或授权修改 `src/codist/dispatch.py` 和 `src/codist/ledger_shapes.py`，并明确历史歧义记录的处理口径。详见 `dispatch/DRW-0023/T05/propose-dispatch-revision.md:1`。

未修改越界生产文件、权威文件或 Git；`dispatch/DRW-0023/T05/report.md` 保持为空。