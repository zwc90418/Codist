**完成**
- 新增 `src/codist/review_report.py:112`：单文件 JSON 真值、派生视图、绑定收据、blast 覆盖、严格 JSON 类型比较、最高轮校验。
- 接通 `src/codist/review.py:170`：位置参数报告路径、类型推断、`--blast`、只读 `--view`。
- `src/codist/codes.py:114`：17 个 block 码与代码 finding 闭集，全部带可执行 `fix`。
- `src/codist/submit.py:138`：`accept_code` 与 `review check` 共用同一报告校验链。
- `src/codist/review_checks.py:1458`：正式注册链不再读取历史冻结清单。
- `review_schema.py` 未改，仍为 976 行；旧 `RV-0007` 快照 SHA-256 保持不变。

**验证**
- T04 专项：7/7 通过。
- 共用回归：112/112 通过。
- `py -X utf8 -m codist.review check reviews/RV-0007 --blast`：退出码 `0`。
- AC-23 负例断言 `E_REVIEW_BLAST_UNREPORTED`，正例通过。
- `arch check`：退出码 `0`，无新增 `E_ARCH_RATCHET*`。
- `src_slack`：退出码 `0`；`review_report.py` 351/400、`review.py` 2062/2102、`submit.py` 712/800。
- 派生视图两次 SHA-256 相同：`06707e38da45...4765`。
- `reviews/` 下 `review.jsonl` 数量为 `0`。

**自评审**
- `review-r8.json`：`conclusion=pass`，P1 数量 `0`。
- 保留 8 条 P2：自定义损坏 JSON 扫描、发布失败清理、后缀大小写统一、AC-23 负例收据重建、worker 合同夹具迁移、旧 Markdown 断言迁移、轮次上限夹具迁移、发布器回滚覆盖。

未提交 Git，也未修改账本；当前 `codist.next --json` 仍显示既有账本缺少 T04 受理事件。