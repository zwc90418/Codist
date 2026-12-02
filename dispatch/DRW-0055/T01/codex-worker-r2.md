**T01 r2 通过。** 回执已写入 `dispatch/DRW-0055/T01/report-r2.md:1`。

- `src/codist/review_channel.py:377` 将探针前的严格校验限定在非 `code` 旧布局，保留 `name`、`timeout_s` 的原有默认行为。旧 `code` 直调恢复原校验，正式运行仍先 `reuse` 再 `probe`。
- `tests.test_worker_contract`：182 项，181 通过、原有 1 项跳过，`test_review_and_worker_share_probe` 通过。未改任何测试或夹具。
- 对比 r1 前基线，13 组 `code` 用例的完整返回和调用顺序一致。其余三套测试共 54 项通过，C-01～C-05 全绿。
- `py` 未登记解释器，改用现有 Python 3.12.14 实跑：图纸门禁 exit 0；架构检查仅报原有三条棘轮红。
- `review_channel.py` 仍为 1402 行，净增 0；`agents_config.py` 仍为 383 行，未改。除修复与回执外未写其他文件。