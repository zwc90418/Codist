结论：fail  
P0: 0 / P1: 3 / P2: 1 / P3: 0

接受“plain 单行命令 + fail-closed”契约，无需恢复 shell 模拟。r10 六条及其变体现均判漂移；60 条既有探针符合预期；真实清单 31 条命令通过，`doctor --skills` 返回 0。但以下实现仍违反本轮契约，均经内存注入 `check_skills()` 复现。未修改文件、写账本或跑测试套件。

## P0（阻断，必须修）

无。

## P1

- **[src/codist/doctor.py:521](F:/codist/src/codist/doctor.py:521)：代码范围内仍把 `#` 当注释，漏报后续参数。**  
  在 `sh` 围栏内写 `{python} -m codist.plan # --frobnicate`，doctor 得到空参数，`findings=[]`；按契约保留 `#` 后，真实 argparse 退出 2。换成 `# ;` 还会绕过控制符拒绝。应让代码范围内的 `#` 保持实参身份，继续扫描整条命令。

- **[src/codist/doctor.py:575](F:/codist/src/codist/doctor.py:575)：行内代码只识别紧贴命令的开反引号，空格即可绕过。**  
  复现 Markdown 原文：
  ```text
  ` {python} -m codist.sources check] `
  ```
  这是合法行内代码，但 doctor 将其当散文，把 `check]` 裁成 `check`，`findings=[]`；真实 argparse 拒绝 `check]`。应先确定完整代码 span 的范围，再识别其中的命令，不能以是否紧贴反引号判断。

- **[src/codist/doctor.py:612](F:/codist/src/codist/doctor.py:612)：围栏状态不匹配类型和长度，导致代码被当散文改写。**  
  复现 Markdown 原文：
  `````text
  ~~~sh
  ```
  {python} -m codist.sources check]
  ~~~
  `````
  中间的三反引号属于波浪线围栏内容，但实现将围栏关闭，随后把 `check]` 裁成 `check`，`findings=[]`。四反引号围栏内出现三反引号也一样。应记录开启围栏的字符和长度，仅在符合关闭条件时退出代码范围。

## P2

- **[src/codist/doctor.py:544](F:/codist/src/codist/doctor.py:544)：单引号错误套用双引号转义规则，误拒合法 plain 命令。**  
  在 `sh` 围栏内写 `{python} -m codist.sources --root '\dir' check`，真实 argparse 接受原样参数；doctor 却报告“双引号里的转义 `\d` 不在支持范围”。此外，`--root 'a\"b'` 会被静默改成 `a"b`。应在单引号内原样保留反斜杠，仅对双引号应用四种转义。

## P3（记录，不阻断）

无。