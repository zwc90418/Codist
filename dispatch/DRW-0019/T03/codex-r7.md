结论：fail  
P0: 0 / P1: 2 / P2: 2 / P3: 2

r6 四条原始复现均已关闭；30 条已有探针符合预期，27 份证据哈希一致。以下新增问题均以真实 argparse 和内存注入的正式 `check_skills()` 对照确认。未修改文件、写账本或运行测试套件。

## P0（阻断，必须修）

无。

## P1

- **[src/codist/doctor.py:558](/F:/codist/src/codist/doctor.py:558)：`--flag=value` 仍消费后一个 token，造成漏判和误拒。**  
  复现：`{python} -m codist.sources --root=. frobnicate check`。真实 parser 拒绝，`check_skills()` 返回空 findings：非法子命令 `frobnicate` 被当作参数值吞掉。合法的 `{python} -m codist.sources --root=. check` 则被误报“需要子命令”。违反 AC-48。应保留 `=` 内联值信息，已提供值时不再消费下一 token。

- **[src/codist/doctor.py:513](/F:/codist/src/codist/doctor.py:513)：去引号后把参数内容当作终止符，漏掉后续非法开关。**  
  复现：`{python} -m codist.plan --root "#dir" --frobnicate`、`{python} -m codist.plan --root "" -Z`。真实 parser 均拒绝，`check_skills()` 均返回空 findings。合法的 `{python} -m codist.sources --root "#dir" check` 也被误拒。违反 AC-48。应在词法分析时区分引号内参数与引号外注释、连接符，保留空字符串参数，不能直接截断扫描。

## P2

- **[src/codist/doctor.py:494](/F:/codist/src/codist/doctor.py:494)：自动 help 开关未加入缩写候选，合法缩写仍被误拒。**  
  复现：`{python} -m codist.plan --he`、`{python} -m codist.prd --he`。真实 parser 均正常显示帮助并退出 0；检查器分别报“不支持开关”“需要子命令”。应将实际 parser 自动生成的 help 纳入开关集合，先解析缩写，再判断 help 例外。

- **[src/codist/doctor.py:553](/F:/codist/src/codist/doctor.py:553)：把选项终止符 `--` 当作普通开关。**  
  复现：`{python} -m codist.sources -- check`。真实 parser 接受，检查器报“不支持开关 --”。应识别终止符，后续 token 按位置参数处理，继续核对子命令。

## P3（记录，不阻断）

- [receipt.md:180](/F:/codist/dispatch/DRW-0019/T03/receipt.md:180)：沿用红色探针裁决 A；固定失败不证明“实现前真实失败”，正确性由 green 证据承担。
- [receipt.md:176](/F:/codist/dispatch/DRW-0019/T03/receipt.md:176)：沿用未知运行时条件取两分支并集的已披露边界；本轮问题均不属于该边界。