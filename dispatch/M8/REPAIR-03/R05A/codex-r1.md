**结论：R05-A r1 不建议验收。** 正常两位／三位 ADR 的同版假阳性已修复，正常 amend 没有死锁，五个源文件均守住预算。但托管 worker 对仓内目录链接存在禁写漏检。计数：**P0 0，P1 1，P2 6，P3 1**；P2 中有 3 项是需要另行授权的同步项。此次只读审查，未运行测试套件。

**1. T02：ADR 归一与同版假阳性**
- **主路径通过。** `src/codist/slice_digest.py:240` 先取精确 ID，仅在未命中时接受唯一同号项；`src/codist/slice_digest.py:264` 用解析出的 **ARCH 原始 ID** 收集 `rel_adrs`。因此 `ADR-001` 订阅能选中历史 `ADR-01`，且该 ADR 的 `decision` 改动不会漏报。两种拼写共存时，精确订阅不串号，非精确订阅遇多项则返回 `None`。`tests/test_slice_digest.py:1440` 不只检查同版通过，也检查了改动被订阅项和另一项的区别。
- **P2｜格式检查与归一字符集不一致。** `src/codist/drawing_schema.py:76` 的 `\d` 接受全角等 Unicode 十进制数字，`src/codist/slice_digest.py:234` 却只归一 ASCII `[0-9]`。例如 `ADR-０１` 能过图纸格式门，却不能匹配 ASCII 的 `ADR-01`。这符合派工单所写的正则字面量，但不符合机器 ID 使用稳定 ASCII 的约定；建议统一为 `[0-9]{2,3}` 并补反例。
- **P2｜超长数字可使切片判定抛异常。** `src/codist/slice_digest.py:235` 对无长度上限的数字串调用 `int()`，而 `src/codist/slice_digest.py:238` 会预处理 ARCH 的**所有** ADR。超过解释器十进制转换上限时，即使该 ADR 未被订阅，也会抛 `ValueError`，而非给出切片判定。用字符串去前导零即可保留归一语义，无需转整数。

**2. T03：占位、干跑禁写与合法报告**
- **P1｜仓内目录链接使受保护文件从快照中消失。** `src/codist/worker.py:177` 对指向仓内的目录链接不记错，`src/codist/worker.py:189` 又把它从遍历中剔除。如果 `dispatch` 或它下面的图纸目录是这种 symlink／junction，而实际目录在 `dispatch` 外，逻辑路径下的 `dry-run.md` 就不会以受保护路径入账；消费者 `src/codist/drawing_inputs.py:38` 却会沿该路径读取。`reviews` 的占位文件有同类盲区。这不同于受保护**文件本身**是链接，后者已在 `src/codist/worker.py:217` 拒绝。建议对受保护树的链接祖先拒绝启动或验收，保留无关仓内别名的现有行为，并补双平台回归。
- **P2｜大小写策略取决于 OS，而非实际卷。** `src/codist/worker.py:186` 在普通 Windows 上折叠大小写，在区分大小写的 POSIX 卷上按字面匹配，两者正常；但在大小写不敏感的 POSIX 卷上，枚举名和消费者使用的规范名可能指向同一文件，谓词却不认。若这类卷不受支持，应由环境门明确拒绝，否则应保守匹配。
- **正常报告不误伤。** `src/codist/review.py:855` 的默认 `RV-*.json` 不以 `.placeholder.json` 结尾，普通 `.report.md` 也不匹配。对无链接的真实子目录，`src/codist/worker.py:255` 比较前后快照的键并集和内容摘要，可区分新增、删除、修改。`tests/test_worker_entry.py:291` 新增用例实际覆盖的是普通报告和两种**新增**，不能当成链接或跨平台验证收据。

**3. T03：干跑头、amend 与三处同步**
- **正常流程无死锁。** `src/codist/drawing_relations.py:305` 对未注册内容要求完整匹配本稿哈希，并要求 `at:` 可解析且带时区；`src/codist/dry_run.py:319` 正好产出这两行。干跑只拒绝**同图同 revision** 已注册的情形（`src/codist/dry_run.py:153`），所以新 revision 可以先干跑再 amend。补最终签名也不会改变哈希（`src/codist/declarations.py:110`）。DEC-08 按 ID、revision、hash 判断重复校验；跳过的是头校验，不是已有记录的缺口处置检查（`src/codist/drawing_relations.py:322`）。
- **P2｜码表文档确需同步。** `docs/DRAWING-CODES.md:71` 仍只有“升版重钉”，与 `src/codist/drawing_codes.py:73` 的两因提示不一致；`tests/test_drawing_codes_have_fix.py:85` 对 `fix` 做精确相等断言。
- **P2｜closure 夹具确需补时间。** `tests/test_artifact_closure.py:512` 已写完整哈希，唯独没有 `at:`。应补合法时间，不应放宽生产门禁。
- **P2｜两份正向 amend 静态夹具确需同时补两项。** `tests/fixtures/amend-cycle/dispatch/DRW-9002/dry-run.md:3`、`tests/fixtures/scope-change/dispatch/DRW-9004/dry-run.md:3` 都只有正文里的八位前缀，也都没有 `at:`。对应 E2E 直接复制静态目录（`tests/test_change_dependency_e2e.py:64`、`tests/test_change_dependency_e2e.py:80`），所以修改动态 helper 不会修复它们。
- **P3｜夹具说明过时。** `tests/change_support.py:119` 仍写“必须含哈希前缀”，应改为“完整哈希行及带时区时间行”。

**4. 合规与预算**
- 两种方式复算 `HEAD → 工作区`，结果一致：`drawing_schema` **1011→1011**，`slice_digest` **350→362**，`drawing_codes` **746→746**，`worker` **400→400**，`drawing_relations` **341→356**。未见新增错误码、CLI 子命令、账本事件或修改 `--stage` 默认值。
- 相对 `HEAD` 的 9 个已跟踪改动和新增 `tests/test_adr_id_format.py:1` 均在授权写集；`no_write` 路径中未见已跟踪差异，包括 `drawing_arch_pin.py`。但 `docs/M8C-CONVERGENCE-DESIGN.md:1` 当前是**未跟踪文件**，且派工单 `dispatch/M8/REPAIR-03/R05A/prompt.md:6` 已把它列为开工输入。不能据此认定 worker 越权，也不能仅凭最终 Git 状态证明它从未被改写；严格验收需要开工快照或哈希。

建议先修 P1 并补对应回归，再单独授权三项同步；不要靠放宽干跑门禁让旧夹具通过。