结论：fail  
P0: 0 / P1: 3 / P2: 2 / P3: 0

r8 五条原始问题已关闭，既有 46 条探针全部符合预期。以下新分歧均经真实 argparse 与内存注入的 `check_skills()` 对照确认；复现命令均放在 skill 的 `sh` 围栏代码块中。未修改文件、写账本或运行测试套件。

## P0（阻断，必须修）

无。

## P1

- **[src/codist/doctor.py:520](F:/codist/src/codist/doctor.py:520)：未处理转义引号，导致非法开关漏判。**  
  复现：`{python} -m codist.plan --root "a\" # b" --frobnicate`。按 POSIX shell 词法，root 是 `a" # b`，真实 parser 拒绝后面的非法开关；doctor 将转义引号误认成闭引号，遇到 `#` 后截断，`findings=[]`。违反 AC-48 的漂移阻塞要求。应按声明的 shell 语法处理转义，不能把转义引号当边界。

- **[src/codist/doctor.py:554](F:/codist/src/codist/doctor.py:554)：无条件按反引号截断，吞掉代码块里的真实参数。**  
  复现：``{python} -m codist.plan --root '`' --frobnicate``。单引号中的反引号是字面量；真实 parser 拒绝非法开关。doctor 却截成 `--root ""`，`findings=[]`，绕过漂移门禁。应识别 Markdown 行内代码与围栏上下文，只裁掉真正的 Markdown 闭合边界。

- **[src/codist/doctor.py:511](F:/codist/src/codist/doctor.py:511)：仍裁剪代码块参数尾部标点，把非法子命令改成合法命令。**  
  复现：`{python} -m codist.sources check]`。真实 parser 拒绝 `check]`；doctor 去掉 `]` 后接受 `check`，`findings=[]`。这是非法命令漏判。应保留代码块中的原始 token，将正文标点处理限制在明确的 Markdown 边界。

## P2

- **[src/codist/doctor.py:632](F:/codist/src/codist/doctor.py:632)：误拒统一入口的合法 help。**  
  复现：`{python} -m codist --help`。真实 `main(["--help"])` 返回 0，但该分支在调用 `parse_args` 前直接返回，doctor 报“没有可截获的解析器”。应让捕获协议区分合法的提前返回与不存在的命令，保持统一入口 help 可校验。

- **[src/codist/doctor.py:512](F:/codist/src/codist/doctor.py:512)：连接符只有独立成 token 才生效，误拒合法命令。**  
  复现：`{python} -m codist.plan --check; echo done`。shell 交给 CLI 的参数只有 `--check`，真实 parser 接受；doctor 却把 `--check; echo done` 全交给 parser，报 `SKILL_DRIFT`。`--check>out`、`--check&&echo done` 同样复现。应在引号外按字符识别连接符和重定向边界，不能依赖空格分词后的整 token 匹配。

## P3（记录，不阻断）

无。