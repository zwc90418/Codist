P0: 无。

P1:

1. **`sources init` 的合法参数顺序仍可绕过隔离**。[closure.py:316](/F:/codist/src/codist/closure.py:316) 固定把模块后的第一个 token 当作子命令。`{python} -m codist.sources --root . init --project codist` 实际会解析为 `init`，但隔离键成为 `("codist.sources", "--root")`，最终直接重写真实根的 `coverage.json`。统一入口 `-m codist sources --root . init …` 同样受影响。应按解析器认可的参数顺序识别命令。

2. **形态判据没有处理 argparse 接受的选项缩写**。[closure.py:482](/F:/codist/src/codist/closure.py:482) 只识别完整 `--stage`，因此 `drawing check <有效图纸> --stage list --sta full` 被判为不隔离；实际解析器接受 `--sta`，最后阶段为 full，成功后会写真实根。同类问题也影响 [closure.py:333](/F:/codist/src/codist/closure.py:333)：`claims init --w` 实际开启写盘，却被当作预览。应让隔离判据与实际解析语义一致。

P2: 无。

四问核对：

1. 统一入口确实复用 `__main__.FORWARD`；点名的标准写法归一化正确，`init`、裸 `plan` 与只读形态分类正确。但上述合法变体仍有遗漏。
2. 点名的完整拼写、子命令在前的写入口已覆盖；列出的只读形态不隔离。完整 `--write` 能区分 claims 预览与写盘，缩写存在上述漏洞。
3. `_run_command` 已使用执行级判据；缺省、`full`、`--stage=full`、统一入口及完整拼写的最后一次 `--stage` 均处理正确。marker 测试确实检查真实根无文件、副本有文件；兼容补丁仅针对 drawing check。
4. 既有已跟踪测试及禁改目录无差异，`test_review_closure.py` 原样；新增测试无跳过、空断言或伪造隔离结果。另一个未跟踪测试已在 r1 中存在，不能认定为本轮越界。`gates.log` 9 行仅含规定字段，全部输出哈希匹配，全量记录为 **2878 tests / OK**；当前账本仍为 **240 / 10**。

本次未修改文件、未运行测试套件；上述漏洞依据代码与解析规则静态确认。

结论: **不可收口**