P0: 无。

P1:

- [src/codist/closure.py:476](/F:/codist/src/codist/closure.py:476)：收窄自指判据时，也放行了异根的 **`closure confirm` 写操作**。例如证据命令 `python -m codist.closure confirm --milestone M6 --root tests/fixtures/review/p2-debt/closed` 会通过新判据，但 `_needs_isolation` 不识别该写入口，因此直接在原夹具执行；`confirm()` 随后可追加 `milestone.closed` 并写收口投影。原先该命令会被跳过，现在可能污染夹具并影响后续验收。**最小修法**：将夹具根的 `closure confirm` 纳入隔离执行并复用路径重映射；补充原夹具账本、投影不变的回归断言。

P2: 无。

结论: **不可收口**。

四问核查结果：

1. **resign 只跳注册门**：跳过第 329–401 行，包括评审发现、债表检查及写债；身份/授权校验仍在入口执行，早于账本回调。现有调用链没有绕回其他评审门。`resign=False` 的门禁逻辑未放宽，review-aware 缺记录仍拒绝。
2. **指定三类路径判定正确**：缺 `--root`、`--root .` 判自指；夹具相对/绝对路径判非自指。解析基准是传入的收口根，与子进程 cwd 对齐；`_under_fixtures` 行为保持一致。同根仍返回 `self_skipped=True、actual_exit=None`；夹具 `check` 读取真实子进程退出码，新增用例断言 M6 为 0、M9 为 3。但写入口存在上述 P1。
3. **未发现修改既有输入**：相对 HEAD，所列受保护目录、既有测试及夹具均无差异；resign 夹具仍为 `defa5886…`。新增用例没有跳过测试、空断言或伪造退出码。
4. **01 未污染真实仓库**：收据明确注明临时副本；其中 seq 241 事件与副本账本一致，运行器确实读取副本账本后序列化附入输出。真实账本没有 `4c94442a…` 事件，真实 PRD 未变。

9 份输出哈希均匹配 `gates.log`；全量测试收据记录 **2855 tests / OK**。本次仅只读审查，未运行测试套件、未修改文件。