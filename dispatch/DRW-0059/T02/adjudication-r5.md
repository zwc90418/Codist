# DRW-0059/T02 r5 正式复审三项 P1 督导裁决

## 结论

独立调查 `dispatch/M10/investigation-t02-r5-p1.md`（SHA-256 `068c9c9411eac749a760f8954f8cd7a18e528c6f1dbef087b986c0228bac13d7`）动态确认 F-01/F-02/F-03 均为真，且三项不同根、修复互不冲突；穷举六个恢复接缝后未发现第四类同类边界。

督导裁决：

- F-01：按调查方案在 T02 写集内修复。终态提案必须绑定本次 `dispatch.started` 之后、`dispatch.ended` 之前且 `kind=continue` 的未决提案；独立 `repair/fix-only` 不得被终态批准删除，已单独裁决提案不得重复计数。
- F-03：按调查方案在 T02 写集内修复。从 `ended.payload.excerpt.envelope_path` 解析并校验合法相对 inbox 目录，重建 `InflightMeta` 时透传自定义目录；默认 `run/inbox` 行为不变。
- F-02：**选方案 A**。本仓账本写门 `validate_append_at` 已强制带时区，真实账本无时区事件为 0；撤除人工 `patch` 写门造出的无时区放行特例，裁决端与常驻入口统一按 `E_FIELD_OUT_OF_RANGE` fail-closed。理由：避免越出 T02 写集修改 `supervisor_adhoc.py`/`doctor.py`，也避免继续保留违反 R17 与写门契约的双轨时间语义。

## 写集与行数

仅允许修改 T02 五文件：

- `src/codist/supervisor_resume.py`（≤400 行）
- `src/codist/supervisor_wake.py`（≤400 行，净增 0）
- `src/codist/supervisor_authority.py`（≤400 行，净增 0）
- `src/codist/supervisor.py`（≤400 行，净增 0）
- `tests/test_supervisor_resume.py`

不得修改 `supervisor_adhoc.py`、`doctor.py`、`worker.py`、`supervisor_loop.py`、图纸、账本、注册表、`.codist/` 或正式评审报告。F-04/F-05 的未声明接线 P2 维持既有范围披露。

## 验收路径

1. 本轮修复后五文件哈希必然变化，旧累计 bundle `0e664055…` 与 diff `10eeebe0…` 作废。
2. 修复 worker 完成门禁与轮内自审后，以 `propose_pending` 停机，等待宿主重建累计包；不得自行受理。
3. 宿主相对当前 HEAD 重建五文件累计 diff/bundle，登记 publication 并 `stage_cumulative_bundle`。
4. 正式证据收尾轮执行 `mode=baseline` 的 `@2` 复审；P0/P1=0 后按 `completed → reviewing → accepted` 受理。
