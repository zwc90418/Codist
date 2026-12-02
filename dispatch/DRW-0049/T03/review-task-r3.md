# 独立评审（T03 第三轮 / final）：rev19 后的 T03 是否可受理

你是独立评审者，只读。**不要跑测试套件**，不改文件，不写账本。

## 受审对象

- 图纸 `drawings/DRW-0049.md`（**rev19**）：`W-02`、`W-03`、新增的 `arch_review` 节点、`EP-01.resolution_by`、`## rev19 变更说明`、正文 §T01.2。
- 上一轮你的结论：`dispatch/DRW-0049/T03/astra-r2.md`（P2：W-02 负例与码不实；W-03 目标边界错；P3：正文与 rev18 相反）。
- 本轮回执：`dispatch/DRW-0049/T03/report.md`。

## 只判四件事（其余上一轮已核实，不要重开）

1. **W-02 现在是否与解析器行为一致**：`{"arch":null}` / `{"arch":[]}` → `E_TYPE_MISMATCH`；`{"other":{}}` → `E_FIELD_OUT_OF_RANGE`；`arch` 内部未知键在 parse 阶段放行、由 `resolve_line_limit` 拒。核对 `tests/test_m10_ratchet_config.py:89-97` 是否**逐例**断言 `.code`（不是只断言 `ConfigError` 类型）。
2. **W-03 的目标边界是否改成真实发生拒绝的位置**：数值下界与类型在 `arch_review.resolve_line_limit` 判（带 fix、无码的 `LineLimitError`），结构化码 `E_CONFIG` 出现在 CLI 边界。核对 `negative.error_code` 与 `negative_case` 是否说清了"哪一层抛、哪一层给码"。
3. **`arch_review` 节点与 `EP-01.resolution_by = []` 是否自洽**：EP-01（`arch check`）的可达链现在只经过 T02 的符号，所以外部属主为空；确认这不是"把不匹配藏起来"，而是链上确实没有别的属主。
4. **正文 §T01.2 是否已与真实一致**（生产回放走 `pick_allocation`；`allocation_valid` 由 W-13 单元断言锁定），且没有新的自相矛盾。

## 已披露、不要重复报

- `tests/test_arch_register.py` 的 `E_SAMPLE` 夹具失败是既有缺陷（backlog K1）；
- `allocation_valid` 在生产回放里不是入口，而是由 W-13 明确定义的单元级契约——**有意为之**；
- 分配事件无可信预测量收据、11 条历史分配无 `limit`、逐笔拆分债推迟到收口。

## 输出

P0–P3（没有写"无"）。最后一句必须 **受理** 或 **暂不受理（列阻塞项）**。
