**reject**。双入口枚举门禁、创建侧拒绝仓内父路径、1 MiB 输出交付均成立。阻断验收的是日志与临时文件的失败路径：真实 runner 可以留下空的 `channel-*` 目录；未显式传 `env` 时，子进程临时文件也不一定随本轮 spool 回收。本次只读核查，未改文件、未运行测试；下文区分回执实跑与源码推演。

| 必判项 | 判定 | 证据与反例 |
|---|---|---|
| 1. C-01 / X-01 | **fail** | `src/codist/channel_adapter.py:289` 在创建前拒绝仓内父路径；`src/codist/worker.py:147` 按持久日志路径记录偏移，并在 `finally` 补读，不引用外部 spool。**反例一：**适配器先创建日志目录，`src/codist/process_tree.py:207` 却先解析可执行文件、后打开两个日志。探针通过后可执行文件消失，就会返回 `process_launch_failed` 和两个不存在的日志路径。`tests/test_m10_dispatch_wiring.py:1081` 的异常子例先写齐两份日志才抛错，抓不到它。**反例二：**`src/codist/channel_adapter.py:294` 把子进程三个 TEMP 键指向 `parent`，而不是第 299 行创建的私有 spool。真实 `review_once` 在 `src/codist/review_channel.py:706` 不传 `env`；此时子进程在 TEMP 留下的临时文件位于共享仓外目录，不归本轮清理。父环境本身未被修改。 |
| 2. C-06 | **pass** | CLI `src/codist/worker.py:422` 与常驻 `src/codist/worker.py:206` 共用 `_prepare`。第 256 行先预检，第 264 行再扫描，早于选组、探针和返回；`src/codist/supervisor_wake.py:187` 准备成功后才扣预算、启动。`tests/test_m10_dispatch_wiring.py:1192` 在真实 `scandir` 边界注错：顶层 `run/` 对照可准备，同一 `dispatch/**/channel-*` 在 CLI 错误与常驻 ops 中都保留拒绝码和路径；第 1214 行核对零探针、零执行、零子进程、账本及预算不变。 |
| 3. C-07 | **pass** | `tests/test_m10_dispatch_wiring.py:1222` 只替换执行期环境，调用真实非 fake adapter；`src/codist/channel_adapter.py:289` 早于 `TemporaryDirectory` 和 runner，`src/codist/worker.py:393` 保留原码。仓内父路径得到 `E_FIELD_OUT_OF_RANGE`、runner 零调用，不是 doctor 或 fake 快返。测试末尾的 `rglob` 单独只能证明“未残留”；“未创建”由当前调用顺序证明。 |
| 4. C-08 / 输出 | **pass**（1 MiB 合同） | `src/codist/channel_adapter.py:330` 经安全打开后单次 `read1(_MAX_RECORD_BYTES + 1)`；第 375 行起拒绝非普通文件并复核文件身份。第 416 行先处理候选错误，再优先返回 `output_bytes`。`tests/test_m10_dispatch_wiring.py:1127` 覆盖恰限、超一字节、合法 stdout 诱饵和备用答案；第 1153 行独立断言进程仍成功。`tests/test_channel_adapter.py:160`、`tests/test_channel_adapter.py:357` 已把旧路径断言迁移为真实消费者、原收据哈希和 spool 已删断言，不是删除。 |
| 5. 容量与写集 | **fail**（既有读取边界退化，非容量超限） | 物理行数为 worker **464/489**、adapter **474/475**、wiring **1,039→1,240（+201/225）**，与 `dispatch/DRW-0054/T02/report.md:20` 一致。`review_channel.py` 对 HEAD 无差异；`tests/test_m10_preflight.py` 未被 Git 跟踪，回执声明未改，但无开工字节哈希可独立证明“一字未改”。另有可确认的退化：`src/codist/channel_adapter.py:417` 的内存分支忽略消费者的 `max_bytes`。例如 4 KiB 输出配 `max_bytes=32` 会全量返回；旧文件分支最多返回 33 字节。 |

**四条反向判据**
- **删创建侧拒绝：C-07 红，回执有实跑。** 删除 `src/codist/channel_adapter.py:289` 会命中禁止调用的 runner；变异结果见 `dispatch/DRW-0054/T02/console-r1.log:10156`。
- **删预检后扫描：CLI、常驻各自都应红，但现有回执只证明组合用例红了一次。** CLI 会越过零探针边界，即使后续指纹扫描仍拒绝；常驻也会越过探针边界，不再在准备期记录同一拒绝。`tests/test_m10_dispatch_wiring.py:1206` 将两入口串行断言，前一断言失败即可遮住后一入口；不能把 `dispatch/DRW-0054/T02/console-r1.log:10155` 当作两份独立反证。
- **超限改终态或回退 stdout：C-01 内的 W-05 红。** 改终态直接撞 `tests/test_m10_dispatch_wiring.py:1153`；回退 stdout 则无备用子例不会抛预期错误（第 1169 行），有备用子例也会拿到错误的原始字节（第 1173 行）。
- **把 spool 挪回仓内：C-01 红。** `tests/test_m10_dispatch_wiring.py:1077` 在 runner 执行期间直接检查实际目录，第 1109 行还检查 `mkdtemp` 的创建父路径；事后删除不能掩盖。此项是静态推演，回执的 C-01 实跑变异改的是 1 MiB 比较符，不是 spool 位置。

**修复清单**
- **P0：无。**
- **P1｜启动早败的日志。** 改 `src/codist/channel_adapter.py:299` 所在生命周期：保证可写日志目录在启动早败后也留下两份普通日志，不覆盖已有内容，也不改变原失败码。增加“选组后可执行文件不可用”的用例，断言零子进程、两日志可读、spool 已删；删掉失败路径的日志保障即红。
- **P1｜子进程临时文件归属。** 在 `src/codist/channel_adapter.py:299` 创建私有 spool 后，再用它构造子进程 TEMP 环境。把 `tests/test_m10_dispatch_wiring.py:1076` 的“等于 spool 父目录”改为验证本轮所有权；让无显式 `env` 的 runner 在 TEMP 留一份普通临时文件，成功、异常返回后都断言文件消失且父环境不变。恢复指向共享 `parent` 即红。
- **P2｜消费者读取上限。** 在 `src/codist/channel_adapter.py:417` 保留调用方较小的 `max_bytes` 边界，且不触发 stdout 回退。用 4 KiB 输出和 32 字节上限断言不会交付超过 33 字节；删掉该分支的限界即红。
- **P2｜反证独立性。** 把 `tests/test_m10_dispatch_wiring.py:1206` 的两个入口拆成可分别报告的子例；在第 1230 行的 C-07 夹具记录实际 spool 创建调用，而不只在返回后查残留。删掉扫描守卫应得到两份红项；把父路径拒绝挪到创建之后，即使随后清理，C-07 也应红。