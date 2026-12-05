# 独立复审（第九轮总口径：T02 第二轮）：DRW-0054 / T02 / revision 1

你是只读复审者。不要改任何文件、不要跑完整测试套件（会挂死）。只读源码、测试与回执，给结论。

## 背景

你上一轮（`dispatch/DRW-0054/T02/astra-r1.md`）判 **reject**，给了 2 P1 + 2 P2。本轮按你的清单修，`dispatch/DRW-0054/T02/report-r2.md` 是回执。C-06/C-07/1 MiB 合同上一轮已 pass，本轮只判"四条修得对不对、有没有新伤"。

## 本轮声称的修法（逐条核，不要只信回执）

1. **P1 启动早败日志**：`src/codist/channel_adapter.py:298` 先建持久日志目录、`:316` 在异常路径用 `xb` 补建缺失日志文件（不截断、不覆盖、补建失败不覆盖原失败码）。新用例 `tests/test_channel_adapter.py:122`：真实选组后删掉已选可执行文件 → 断言 `process_launch_failed`、零启动、spool 已删、两份普通非链接日志可读。
2. **P1 TEMP 归本轮 spool**：`:302` 先分配私有 spool、`:305` 才构造三个 TEMP 键；`:49` 引入"内部轮次环境标记"以保留 probe/dispatch 的外部父路径与命名前缀。新用例 `tests/test_m10_dispatch_wiring.py:1131` 经真实 `review_once`（不传 `env`）验证 runner 在 TEMP 写的普通文件在成功与异常后都消失、父环境不变。
3. **P2 读取上限**：`:418` 内存候选保留 `max_bytes + 1` 界；`tests/test_channel_adapter.py:155` 4 KiB 输出配 `max_bytes=32` 只交付前 33 字节且不回退 stdout。
4. **P2 反证独立**：`tests/test_m10_dispatch_wiring.py:1220` 把 CLI/常驻拆成独立报告子例；`:1241` 包装真实 `mkdtemp` 记录创建次数，C-07 要求"零创建"而不只是"无残留"。

## 你要判的五件事

1. **启动早败**：`xb` 补建是否真的不覆盖既有内容、不吞原失败码？"零启动"断言是否证明**两个平台启动口**都没调（不是只看一个）？spool 回收断言是否覆盖失败路径？把补建逻辑删掉是否真变红（回执说两个子例分别红，请核对是**分别**独立红）？
2. **TEMP 归属**：`:49` 的"内部轮次环境标记"是否引入了可被外部影响的状态（例如调用方能伪造该标记把 TEMP 指回共享目录）？子进程拿到的 `TEMP/TMP/TMPDIR` 是否**等于本轮 spool**（不是父目录、不是子目录别名）？父环境不变是否被真实断言？把 `:305` 改回 `str(parent)` 是否真变红？
3. **读取上限**：`max_bytes + 1` 的语义是否与文件分支一致（不多返回、不少返回、超限不回退 stdout）？`max_bytes` 是否为 0/负数时行为确定？
4. **反证独立性**：删 `worker.py:264` 起的前置扫描，CLI 与常驻是否**各自**变红（不是一处红遮另一处）？把父路径拒绝挪到创建之后，C-07 的 spy 是否真观察到"恰好 1 次创建"？
5. **新伤与容量**：`channel_adapter` 现在 **475/475**（零余量）、`worker 464/489`、接缝测试 **1261/1264**。请判：本轮有没有为了装下而**改既有语义**（尤其 `:49` 的 probe/dispatch 分支与命名前缀）、有没有删既有断言、有没有把错误分类降级（例如把 `E_FIELD_OUT_OF_RANGE` 变成通用失败）。若你认为零余量本身就是风险，明确说"必须新起文件"还是"可接受"。

## 出界（不要要求施工）

`supervisor_*`、`plan_model`、`ledger_*`、`submit`、`doctor`、`review_channel`、`process_tree`、`tests/test_m10_preflight.py` 都不在 T02 写集内；`arch check` 的两条已知棘轮红由督导结算。

## 输出

结论先行：**accept / accept-with-notes / reject**；按 1–5 逐条 `pass|fail` + 文件:行 + 反例；最后列 P0/P1/P2（每条给"改哪里 / 怎么断言 / 删哪行会变红"）。不要修改任何文件。
