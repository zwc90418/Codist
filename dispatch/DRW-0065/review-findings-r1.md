# DRW-0065 首钉评审输入缺口 r1

- 会话：Codex `01a24dd4-0b07-73a1-8245-540a27403e6c`，只读，900 秒预算内返回 fail。
- F-01（P1）：评审提示要求核对 `dry-run-candidate-binding.json`、`dry-run.md` 和 `dry-run-answer.json`，但 helper 的 `MATERIAL_PATHS` 不含这三份文件，读取被拒，评审无法独立确认绑定。
- 修复：宿主将三份文件原始字节直接嵌入非材料评审提示词，逐份列出 bytes_len/SHA-256，并明确它们不属于 `MATERIAL_PATHS`、不加入 `materials_read`、不进入报告 input.materials。评审提示词哈希由首钉绑定收据绑定，干跑绑定 SHA 保持不变。
- 边界：候选、67 份批准材料、干跑记录、答卷和候选绑定均未修改；不把补充文件加入其自身引用的材料清单。
- 状态：已关闭，待同一 900 秒预算的重新首钉评审确认无新增发现。

## 首钉评审 r2 实质发现

- 会话：Codex `01a24dd6-9dc4-7fb2-8117-2f2c2fdf511e`，只读；因工具输出截断仅覆盖部分材料，宿主未装配正式报告。
- F-01（P1）：V3 #07 要求对同一最终字节做非增量 PRD review@2。已核实 `prd-review-r4.json`、`prd-review-r5.json` 与正式 `reviews/PRD-0001.rev54.review.json` 的 `mode` 均为 `delta`，仓库没有 rev54 的 baseline 报告。r4 brief 虽写“全量核对”，但模式与 V3“增量报告不算”的要求冲突。
- F-02（P1）：正式干跑把“向 main 创建 PR 后停机”、首钉密封、宿主扫描和 bootstrap 重试写入 T01 边界/判据，混淆 worker 与督导/宿主责任。
- 处置：F-02 将修复候选并重跑干跑；F-01 涉及已注册 PRD 的历史流程合法性，需操作员选择一次性 legalization override 或 rev55 完整重注册链。
