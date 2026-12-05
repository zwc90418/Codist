**T2-FIX3 不通过：3 条 P1、1 条 P2 未关闭。** FIX3 修掉了 r1 的直接反例，但仍有三条路径会把不可核的输入放行。当前工作树已包含 FIX4；以下按 **FIX3 当轮证据**裁决，不把后续修复倒算为 FIX3 通过。

**P0**
- 无。

**P1**
- **同版 ARCH pin 仍可接受未核实的消费图正文。** `dispatch/M7B/T2-FIX3/report.md:24` 保留了按 `codist/drawing@*` 接受快照的例外。历史反例见 `dispatch/M7B/T2-FIX3/review/codex-r2.md:7`：仅把真实 `DRW-0001.rev28` 投影的 schema 改为 `codist/drawing@7`，正文哈希与登记值不符，同版 ARCH 仍返回 `slice_equal`。**最小修法：**需要正文时核对图纸 ID、修订号和重算哈希；任一不符即判不可核。
- **订阅行缺少版本要求的字段，仍可判等价。** `dispatch/M7B/T2-FIX3/report.md:29` 接受字符串 `verify`，也未核全 REQ 的 `origin`。`dispatch/M7B/T2-FIX3/review/codex-r2.md:8` 记录了三个反例：PRD rev34 删除 `REQ-01.origin`、把 `AC-01.verify` 改成字符串、ARCH rev25 清空所属组件的 `req_refs`；两侧使用同一残本时都得到 `slice_equal`。**最小修法：**散列前按各自 schema 版本校验订阅行的必填字段、类型和非空约束，不向旧版本追加新要求。
- **消费图部分不可读时，必需的跨图 pin 会消失。** `dispatch/M7B/T2-FIX3/review/codex-r2.md:9`：完整 `DRW-0002.rev23` 依赖 `DRW-0001.rev25`，报告提交 rev30 会被拒；仅删除消费图的 `architecture.entrypoints` 并重算材料摘要，同一绑定却返回 `True`、零 finding。四元组比较本身已修，漏在比较之前。**最小修法：**区分合法空列表与字段缺失；后者只从哈希匹配的正文恢复，恢复不了就拒绝。

**P2**
- **技术名解析仍会订阅否定项或说明词。** `dispatch/M7B/T2-FIX3/review/codex-r2.md:12`：`portalocker rather than flock/fcntl` 误选 `fcntl`，`portalocker for portability and performance` 误选 `performance`；仅改说明就触发 `slice_changed`。**最小修法：**先截断否定或说明部分，再拆分已选技术名；保留这两个负例。

**P3**
- 无。

**验收核对**
- **已关闭的直接反例：**FIX3 不再仅因同版而放行；删除 `statement`、删除 `criterion`、显式订阅不存在的 ADR 均被拒；完整消费图的 `(kind,id,rev,hash)` 冲突被拒；PLAN rev24 的 `object.kind` 改成 `drawing` 后不再等价。历史证据见 `dispatch/M7B/T2-FIX3/review/codex-r2.md:18`。本次对当前树的内存核验也得到相应拒绝结果。
- **旧收据问题已关闭；定向测试未独立跑绿。** `dispatch/M7B/T2-FIX3/report.md:55` 分列 FIX3 worker 的 `6/6`、`1/1` 和 M6 `62/66`，没有把四败写成通过。本次实跑当前树：`tests.test_slice_digest` **7 ERROR**，`tests.test_slice_digest_backfill` **1 ERROR**，均因没有可写临时目录；backfill 停在 `tests/test_slice_digest_backfill.py:215`。未跑全量套件。
- **M6 四败与写集外夹具相符，仍是验收未决。** `tests/test_m6_review.py:758` 的 `_seed_registries` 构造了缺 schema 的 PRD、缺必要段的 ARCH 和没有匹配正文的图纸投影；既有失败输出 `dispatch/M7B/T2-FIX2/run/02-targeted-suite.out:393` 与门禁拒绝原因一致。本次单跑这四例均为临时目录 **ERROR**，没有独立复现四个断言 **FAIL**。下一步应另开写集补合法夹具，不放宽生产门禁。
- **行数合规；写集归属不能过度断言。** FIX3 回执为 **345 行**（`dispatch/M7B/T2-FIX3/report.md:9`）；当前树按 UTF-8 分行和原始换行字节两种方法复算均为 **350 行**（`src/codist/slice_digest.py:350`）。共享工作树有 T3 的 `src/codist/arch_impact.py:1` 差异，但没有逐轮写集基线，不能归责 FIX3，也不能证明它从未越界。本次未改文件或 Git。

CONCLUSION: fail  
P0=0 P1=3 P2=1 P3=0