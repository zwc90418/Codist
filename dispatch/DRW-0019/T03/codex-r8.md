结论：fail  
P0: 0 / P1: 3 / P2: 2 / P3: 2

r7 四条原始复现均已关闭；既有 37 条探针符合预期，27 份证据哈希一致。以下新分歧均经真实 argparse 与内存注入的正式 `check_skills()` 对照确认。未修改文件、写账本或运行测试套件。

## P0（阻断，必须修）

无。

## P1

- **[src/codist/doctor.py:511](/F:/codist/src/codist/doctor.py:511)：内联引号值被拆散，造成漏判和误拒。**  
  复现：`{python} -m codist.plan --root="a # b" --frobnicate`。真实 parser 拒绝非法开关，检查器返回空 findings：引号内的 `#` 被误当注释，截断后续扫描。合法的 `{python} -m codist.sources --root="a b" check` 则被误报不支持子命令 `b"`。违反 AC-48；应支持 token 内部引号，并保留引号上下文。

- **[src/codist/doctor.py:517](/F:/codist/src/codist/doctor.py:517)：裁剪引号内的真实字符，把非法子命令变成合法命令。**  
  复现：`{python} -m codist.sources "check)"`。真实 parser 拒绝 `check)`，检查器返回空 findings，因为 `_strip_token()` 将其改成了 `check`。违反 AC-48；引号内参数必须原样保留，不能按正文标点裁剪。

- **[src/codist/doctor.py:568](/F:/codist/src/codist/doctor.py:568)：`--` 的终止状态错误地延续到子解析器，漏掉非法开关。**  
  复现：`{python} -m codist.prd -- check prd/PRD-0001.md --frobnicate`。真实 parser 拒绝，检查器返回空 findings。进入 `check` 子解析器后，argparse 会重新识别选项，检查器却一直忽略开关。违反 AC-48；应在进入独立子解析器时重置终止状态，同一解析器的 positional choices 则保持状态。

## P2

- **[src/codist/doctor.py:583](/F:/codist/src/codist/doctor.py:583)：把合法负数参数值当作未知短开关。**  
  复现：`{python} -m codist.sources --root -1 check`。真实 parser 接受，`root` 为字符串 `-1`；检查器报不支持开关 `-1`。应按 argparse 的负数识别规则消费参数值，不能统一排除所有 `-` 开头的 token。

- **[src/codist/doctor.py:576](/F:/codist/src/codist/doctor.py:576)：未校验开关的实际参数数量。**  
  复现：`{python} -m codist.plan --check=true`、`{python} -m codist.plan --root`。真实 parser 分别因零参数开关收到值、必需值缺失而拒绝；检查器均返回空 findings。应拒绝零参数开关的内联值，并在参数消费结束后检查缺值，将错误传入漂移判据。

## P3（记录，不阻断）

- [receipt.md:180](/F:/codist/dispatch/DRW-0019/T03/receipt.md:180)：沿用红色探针裁决 A；固定失败不证明“实现前真实失败”，正确性由 green 证据承担。
- [receipt.md:176](/F:/codist/dispatch/DRW-0019/T03/receipt.md:176)：沿用未知运行时条件取两分支并集的已披露边界；本轮发现均不属于该边界。