结论：fail  
P0: 0 / P1: 5 / P2: 1 / P3: 0

r9 五条原始复现已关闭，52 条现有探针全部符合预期。以下分歧经内存注入 `check_skills()` 验证；未修改文件、写账本或运行测试套件。parser 截获方面未发现新增问题。

## P0（阻断，必须修）

无。

## P1

- **[src/codist/doctor.py:516](F:/codist/src/codist/doctor.py:516)：转义后的字面字符再次被当成命令边界。**  
  在 `sh` 围栏中复现：`{python} -m codist.plan \# --frobnicate`，换成 `\;` 也成立。真实 argv 包含字面 `#`/`;` 和非法开关，argparse 拒绝；doctor 抽出空参数，`findings=[]`。应在扫描阶段识别边界，不能对已去转义的 token 重新判定。

- **[src/codist/doctor.py:535](F:/codist/src/codist/doctor.py:535)：双引号内错误地吞掉任意反斜杠。**  
  在 `sh` 围栏中复现：`{python} -m codist.sources "\check"`。POSIX shell 保留 `\c` 的反斜杠，真实 parser 拒绝子命令 `\check`；doctor 改成合法的 `check`，`findings=[]`。应只对双引号内允许转义的字符去掉反斜杠。

- **[src/codist/doctor.py:570](F:/codist/src/codist/doctor.py:570)、[579](F:/codist/src/codist/doctor.py:579)、[519](F:/codist/src/codist/doctor.py:519)：Markdown 代码边界仍会改变命令内容。**  
  三种复现均漏报：将 `{python} -m codist.sources check]` 放入 `~~~sh` 围栏或单反引号行内代码，doctor 都将 `check]` 改成 `check`；将 ``{python} -m codist.plan --root '`' --frobnicate`` 放入**双反引号**行内代码，doctor 截成 `--root ""`。真实 parser 均拒绝，`check_skills()` 均无发现。应识别围栏类型、长度及匹配的行内分隔符；代码范围内的标点必须保留。

- **[src/codist/doctor.py:553](F:/codist/src/codist/doctor.py:553)：重定向被错误地当成整条命令结束。**  
  复现：`{python} -m codist.plan --check >out --frobnicate`。shell 仍将 `--frobnicate` 传给同一 CLI，真实 parser 拒绝；doctor 只检查 `--check`，`findings=[]`。另有反向误报：`--check 2>out` 被解析成 `["--check", "2"]`。应解析并移除重定向及其目标、文件描述符，继续收集后续实参。

- **[src/codist/doctor.py:569](F:/codist/src/codist/doctor.py:569)：逐行解析丢失续行参数，漏报非法开关。**  
  在 `sh` 围栏中复现以下两行：
  ```sh
  {python} -m codist.plan --check\
   --frobnicate
  ```
  shell 合并后传入 `["--check", "--frobnicate"]`，真实 parser 拒绝；doctor 只抽出 `--check`，`findings=[]`。应先按词法状态组装完整逻辑命令，再交给 parser。

## P2

- **[src/codist/doctor.py:558](F:/codist/src/codist/doctor.py:558)：未闭合引号被静默补成合法参数。**  
  在 `sh` 围栏中复现：`{python} -m codist.sources "check`。shell 报未闭合引号，无法执行；doctor 抽成 `["check"]` 并通过。应在逻辑命令结束时检查引号及转义状态，报告词法错误。

## P3（记录，不阻断）

无。