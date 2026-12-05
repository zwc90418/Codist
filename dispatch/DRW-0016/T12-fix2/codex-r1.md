P0: 无。

P1:

1. **统一入口绕过白名单** — [closure.py:292](/F:/codist/src/codist/closure.py:292)。只取 `argv[2:4]`，导致 `{python} -m codist prd confirm --resign …` 被识别成 `("codist", "prd")`，返回不隔离；统一入口会实际转发到 `codist.prd`，仍可写真实账本和文件。现有 `DRW-0015.md:1414` 已使用这种入口。
   **最小修法**：查表前依据 `__main__.FORWARD` 规范化统一入口，复用同一白名单；新增统一入口与模块入口的等价判定用例。

2. **遗漏 `drawing check` 的写盘形态** — [closure.py:263](/F:/codist/src/codist/closure.py:263)。`drawing check` 默认是 `--stage full`；[drawing.py:990](/F:/codist/src/codist/drawing.py:990) 校验成功后调用 `_commit`，写事件、制品和 registry。只有 `--stage list` 只读，不能把所有 `check` 都排除。此问题不同于已披露的 `amend|close|reopen` 边界。
   **最小修法**：区分默认/full 与 list，前者执行时必须隔离。若必须保留旧 `_needs_isolation` 负向用例，可保留该兼容接口，在 `_run_command` 执行前补 full 形态的隔离保护，并新增执行级测试。

3. **其他真实写入口仍漏表** — [closure.py:263](/F:/codist/src/codist/closure.py:263)。至少遗漏：
   - `sources init`：`sources.py:316` 直接重写 `coverage.json`，不需要 `--write`。
   - `flow dispatch`、`flow note post|poll`：分别写派工账本、note、水位及唤醒记录；现有 DRW-0011 证据已使用这些命令。
   - `review_placeholder wake`：`review_placeholder.py:460` 发布 note。

   这些命令带不带 `--root` 都会落到不隔离分支。**最小修法**：补入对应表项，包括 `("codist.flow", "note")`，新增两种根形态的判定用例。

P2:

1. **`claims init` 的预览形态被误判为写命令** — [closure.py:272](/F:/codist/src/codist/closure.py:272)。`claims.py:77` 仅在 `write=True` 时写盘；不带 `--write` 是只读预览。当前无条件隔离，使它读取复用的隔离副本，可能包含此前证据命令的修改，违背只读命令读取当前根的要求。
   **最小修法**：保留表项，但增加“不带 `--write`”的只读形态；带该开关继续由兜底分支隔离。

四问核对结果：

1. 点名的 PRD、ARCH、milestones、closure、init、review 五个写入口及两个 rebuild 均已入表，`--write` 兜底保留；但完整覆盖与只读分类存在上述问题。其余点名的只读形态未被误圈。
2. 已入表的模块入口不依赖 `--root` 是否存在；两项 rebuild 的只读开关正确，同根 closure 先跳过。新增测试尚未覆盖两项 rebuild 的带根组合，绝对根组合主要覆盖了 closure confirm。
3. 端到端确实创建临时副本，只对副本执行收口；同时断言账本计数不变、PRD 字节不变及 C-04 的 `isolated=True/actual_exit=0`。移除对应白名单项必然使隔离断言变红。测试有效。
4. 已跟踪文件仅 `closure.py` 有差异；既有测试、夹具及禁改目录无 Git 差异，“先判门后跑证据”接缝原样。新增测试无跳过或空断言。另一个未跟踪测试 `test_t12fix_self_closure.py` 已被上轮报告引用，不能据此认定本轮越界。

9 份输出的 SHA256 全部匹配 `gates.log`；全量记录为 **2870 tests / OK**。本次未运行测试、未修改文件。已披露的 drawing mutator 边界可作为本轮 M6 限定接受，不另计问题。

结论: **不可收口**。