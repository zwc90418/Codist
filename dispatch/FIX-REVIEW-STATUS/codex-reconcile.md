**结论：未发现 P0/P1/P2。两处修复可提交；“原 774 行”应更正为 808 行。**

- `src/codist/drawing_codes.py:167` 的 `fix` 与 `docs/DRAWING-CODES.md:192` 逐字一致，包括空格和末尾句号。差异只替换这一行；severity 仍为 `block`，归属仍为 §8.15「关系与干跑」／`T07`。按 Git 原始内容和工作区文件交叉计数，均为 **808 行**，没有增长。
- `src/codist/teaching.py:274` 保持验收语义：缺省 `status` 按 `completed` 处理；`completed`、`attempted` 均要求 `rounds >= 1`；`not_run` 只接受 `rounds == 0`。非法 `status` 仍由 `field` 拒绝；`p0`、`p1` 仍各自必须是整数 `0`。
- **P3（诊断差异，不阻塞）：**非法 `status` 同时搭配 `rounds == 0` 时，新版会多报一条 `rounds` 越界；旧版只报 `status` 错误。两版都拒绝该记录。
- `teaching.py` 已从 **403 行降到恰好 400 行**。既有回执显示：`06-arch-check.out:10` 架构门禁 1/1 通过；`07-docs-projection.out:36` 文档投影相关检查 13/13 通过；`05-reconcile.out:48` 记录 21 项、整体 `OK`，其中 1 个符号链接子用例跳过。

本次仅作只读评审：没有运行测试套件，没有修改文件，没有写账本。

建议督导提交这次 reconciliation，并在提交说明中使用核实后的行数：`drawing_codes.py` 为 808 → 808。