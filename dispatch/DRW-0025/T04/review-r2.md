**复审结论：`fail`。** 首轮 7 项中，6 项的原问题已修；P2-1 的依赖缺口已如实登记，但仍未满足验收。另发现本轮用途匹配引入 1 项 P1。已只读核对代码、测试断言和 `run/10..17`；8 份输出的 SHA-256 均与 `dispatch/DRW-0025/T04/run/gates.log:23` 起的记录一致。未重跑测试、未改文件、未写账本。

**仍阻断验收**
- **P1（新增）｜带时刻的合法阶段授权会被误拒。** 例如 `operator@2026-11-25T08:00:00+08:00:design confirmation` 符合账本授权校验，仓库夹具也使用这种带时刻的来源格式（`src/codist/ledger_core.py:523`、`tests/test_ledger_core.py:49`）。但 `src/codist/supervisor_queue.py:195` 按**第一个**冒号截取用途，得到 `00:00+08:00:design confirmation`，因此即使对象、版本、用途和有效期都匹配，仍返回 `BLOCK_CONFIRM_REQUIRED`。`run/12`、`run/13` 使用的是不含冒号的 `operator@fixture`，未覆盖此例。违反 T04 对 AC-199/c4 的 `expect`（`drawings/DRW-0025.md:1236`）。应补一个带时刻来源的正例，同时保留不同用途的拒绝用例。
- **P2-1（遗留）｜不放伪 L4 是正确处置，但 c5 仍属违约。** REQ-173 要求覆全后「交REQ-169产L4唤收口」，AC-199/c5 和 T04 均明确要求生成 L4（`prd/PRD-0001.md:2139`、`prd/PRD-0001.md:5678`、`drawings/DRW-0025.md:1247`）。正式投影目前只支持 1、2 级（`src/codist/ledger_view.py:15`）；收口包写的是 `missing_projection: REQ-169`，`run/14` 对应的测试还明确断言包内**没有** `l4`（`src/codist/supervisor_queue.py:216`、`tests/test_supervisor_queue.py:389`）。所以绿灯证明的是缺口被标出，不是 c5 通过。待正式 L4 接入并比对其输出后，才能关闭此项。

**首轮其余六项**
- **P1-1 已修。** 入队先读已验证账本，再按图号、版本查索引和 `drawing.validated` 并比对哈希，最后才写队列。`run/10` 的孤儿索引、错版本、错哈希三种拒绝均共用写前、写后原始字节相等断言。见 `src/codist/supervisor.py:121`、`src/codist/supervisor_queue.py:293`、`tests/test_supervisor_queue.py:102`。
- **P1-2 已修。** 每个 tick 先按账本事实选阶段，不再因队列文件存在而跳过确认。`run/11` 分别验证有 pending 无委派时阻塞且队列不变、补委派后激活，以及 add 后 drop 留空时显式待命。见 `src/codist/supervisor.py:152`、`src/codist/supervisor.py:335`、`tests/test_supervisor_queue.py:338`。
- **P1-3 原误放已修。** 现在核对完整对象及版本、有效期和授权用途；`run/12` 的同一 ARCH、同版本 `ratchet` 授权不能代签。见 `src/codist/supervisor_queue.py:181`、`tests/test_supervisor_queue.py:324`。反方向的合法授权误拒已单列为新增 P1，不重复计数。
- **P1-4 原注册路径已修。** `run/13` 对应测试先断言索引为空、无 `drawing.validated`；匹配委派后实际调用 `drawing.check_file`，最后两条事件依次为正式校验器产生的 `drawing.validated` 和 `drawing.activated`，不是夹具预写。见 `src/codist/supervisor.py:215`、`tests/test_supervisor_queue.py:303`、`tests/test_supervisor_queue.py:316`。
- **P2-2 已修。** repair 关闭后，先从正式 L1 投影同时断言主图 ID 和当前任务 `T01`，再把该二元组交给完成夹具；断言位于主图完成事件之前。见 `tests/test_supervisor_queue.py:216`，对应 `run/15`。
- **P3 已修。** `updated_at` 与 `enqueued_at` 均在写盘边界转为 `ZoneInfo("Asia/Shanghai")`；`run/16` 对两个字段都核对了完整的 `+08:00` 时间值。见 `src/codist/supervisor_queue.py:34`、`src/codist/supervisor_queue.py:277`、`src/codist/supervisor_queue.py:299`、`tests/test_supervisor_queue.py:191`。

```json
{"verdict":"fail","p0":0,"p1":1,"p2":1,"p3":0}
```