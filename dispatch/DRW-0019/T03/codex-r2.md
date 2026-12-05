结论：fail  
P0: 0 / P1: 3 / P2: 0 / P3: 1

本轮只读，未修改文件、写账本或运行测试套件。r1 的参数值后漏扫、契约表复制、字节证据问题已修；读取失败与开关归属仍有以下遗漏。

## P0（阻断，必须修）

无。

## P1

- **多候选选择仍把读取失败当成“没有块”。** [doctor.py:140](F:/codist/src/codist/doctor.py:140) 捕获 `OSError` 后返回 `(0, 0)`，第 172 行据此选择唯一带块文件。例如 AGENTS.md 有块、CLAUDE.md 存在但读取失败时，仍会选择并写入 AGENTS.md；后续严格读取只检查选中的文件，无法补救选择阶段的不确定性。违反“判断不了则阻塞”。应传播候选读取失败并拒绝选择，补上多候选中一个不可读时全部文件不变的验证。

- **循环里的条件开关仍串到其他子命令，r1 P1-3 未完全关闭。** [doctor.py:604](F:/codist/src/codist/doctor.py:604) 将循环变量对应的命令合并，随后第 619 行把全部开关分配给每个命令。因此 `{python} -m codist.arch register arch/ARCH-0001.md --placeholder` 会通过漂移检查，但 [arch.py:47](F:/codist/src/codist/arch.py:47) 明确只给 `check` 定义此开关，真实 CLI 会拒绝。应按循环迭代及条件分支确定归属，验证两个方向的非法组合都报 `SKILL_DRIFT`。

- **嵌套子命令仍被摊平，造成漏报和误报。** [doctor.py:507](F:/codist/src/codist/doctor.py:507) 只保留第一个子命令，第 584 行又把各层 `add_parser` 放入同一集合。因此不存在的 `{python} -m codist.drawing registry frobnicate` 会被放行；真实的 `codist.drawing registry rebuild --check` 却因把 `--check` 查到 `registry` 层而被拒。真实层级见 [drawing.py:1879](F:/codist/src/codist/drawing.py:1879)。这直接破坏 AC-48。应保留完整子命令路径及各层参数归属，并覆盖上述正反例。

## P2

无。

## P3（记录，不阻断）

- **接受 A，r1 P1-4 转为记录。** [receipt.md:50](F:/codist/dispatch/DRW-0019/T03/receipt.md:50) 已披露末尾固定失败；图纸也明确要求退出 1。**red 探针是施工前证据形状**，本轮按固定收据合同接受，不单独证明实现前实际运行失败；实现正确性仍由对应 green 证据承担。

其余复核：重复注入、正文篡改与不成对标记判定、CRLF 保留、`plan --check` 字节比较及不写 PROGRESS 的分支均符合预期；派生代码未见取墙钟。六片行数为 43/70/93/54/58/36，均声明一次一片；人工记录四条仍为 open。能力表仅追加 7 条，计数与冻结摘要已显式更新。

抽查 `01-tests.out`、`10-skills-neg.out`、`15-unittest-all.out` 的 SHA256 均匹配日志；三个负例首行码正确。已有全量日志记载 `Ran 2704 tests / OK`，本轮未重跑。