已修复漏枚举导致的误放行。`write-set-margin` 现在按校验后的声明路径判定：仅仓内 `src/codist/*.py` 受治理，不依赖目录枚举；读取失败仍会拒绝。见 `src/codist/doctor.py:249`。

回归测试确认：漏枚举但可读的 401 行源码报 `remaining=-1`，整体失败；降至 400 行后，同一写集中的 500 行测试文件只报告行数，不阻断。见 `tests/test_m10_preflight.py:338`。

四项验证全绿：preflight 28/28、worker 27/27、channel 11/11，图纸检查 `pass`。实仓预检唯一红项仍是 rev52 基线的 `write-set-margin`，留待督导 rev53 清账。

已更新 `dispatch/DRW-0048/T04/draft.md:3`（`STATUS: draft`）；未写 `report.md`，未暂存或提交。