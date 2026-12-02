T05 修复已验证，交付 `dispatch/DRW-0048/T05/draft.md:1`（`STATUS: draft`）。未写 `report.md`，未暂存或提交。

- `src/codist/doctor.py:247`：缺失的 `modified` 源文件现在触发 `E_FIELD_OUT_OF_RANGE`，详情点名该路径并提示核对写集或补回文件。缺失的 `created` 仍按 0 行计算，测试文件仍只报告、不参与判定。
- `tests/test_m10_preflight_margin.py:10`：回归用例确认修复前误放行、修复后拒绝；补回 100 行后，同一夹具通过。
- 六条证据命令均退出 0：新增回归 1/1、预检 28/28、worker 入口 27/27、适配器 11/11，图纸检查通过。原始输出已落盘。