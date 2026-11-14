结论：fail  
P0: 0 / P1: 1 / P2: 0 / P3: 0

r14 原复现已关闭。71 条既有探针符合预期，真实清单 31 条命令通过，27 份证据哈希一致。未修改文件、写账本或运行测试套件。

## P0（阻断，必须修）

无。

## P1

- [src/codist/doctor.py:601](F:/codist/src/codist/doctor.py:601)：闭合反引号错误应用转义规则，导致非法命令漏检。

  单行复现原文：

  ````text
  `prefix\` `{python} -m codist.sources check]`
  ````

  CommonMark 代码 span 内不处理反斜杠转义，因此第一个 span 在 `prefix\` 后闭合，后面的命令属于独立代码 span，应保留参数 `check]`；真实 argparse 拒绝它，退出 2。

  实际 `_code_spans()` 跳过第一个闭合反引号，错误地与命令前的反引号配对，使命令落入散文分支，参数被裁成 `check`。内存注入 `check_skills()` 得到 `findings=[]`，非法命令绕过门禁，因此为 P1。

  修复：仅在寻找起始分隔符时判断反斜杠转义；span 内的闭合匹配按字面反引号串及长度处理，去掉闭合处的 `not _escaped(line, close)`，并补充上述回归。

## P2

无。

## P3（记录，不阻断）

无。