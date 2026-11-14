结论：fail  
P0: 0 / P1: 2 / P2: 2 / P3: 2

r5 两条 P1 的原始复现已关闭：父层 `--help` 通过，未知路径、非法长开关及缺值后的非法开关均被拒绝。以下新分歧已用真实 argparse 与内存注入的正式 `check_skills()` 对照确认。本轮未修改文件、写账本或运行测试套件。

## P0（阻断，必须修）

无。

## P1

- **[src/codist/doctor.py:543](/F:/codist/src/codist/doctor.py:543)：短开关被直接丢弃，同时造成漏判和误拒。**  
  复现：`{python} -m codist.plan -Z`、`{python} -m codist.sources check -Z`。真实 parser 退出 2，`check_skills()` 却返回空 findings。反向复现：`{python} -m codist.prd -h`、`{python} -m codist.drawing registry -h`，真实 parser 退出 0，检查器却报“需要子命令”。AC-48 的非法开关门禁可被绕过。应解析并核对短开关，将 `-h` 纳入 help 语义，不能直接跳过。

- **[src/codist/doctor.py:953](/F:/codist/src/codist/doctor.py:953)：合并整条路径的开关，丢失开关出现时的层级。**  
  复现：`{python} -m codist.prd --strict check prd/PRD-0001.md`。真实 parser 拒绝，`check_skills()` 返回空 findings；将 `--strict` 移到 `check` 后才是合法用法。子命令专属开关被错误授权给父层，属于确定性的漏判。应保留 token 顺序和所属 parser，按出现位置核对，不能使用整条路径的开关并集。

## P2

- **[src/codist/doctor.py:512](/F:/codist/src/codist/doctor.py:512)：按空白切分破坏引号参数。**  
  复现：`{python} -m codist.sources --root "a b" check`。真实 parser 接受 `["--root", "a b", "check"]`；检查器却把 `b"` 当作子命令并报漂移，阻断带空格路径的合法用法。应使用符合文档命令语法的引号感知分词，再消费参数值。

- **[src/codist/doctor.py:965](/F:/codist/src/codist/doctor.py:965)：精确匹配误拒 argparse 支持的无歧义缩写。**  
  复现：`{python} -m codist.plan --che`，真实 parser 接受，检查器报不支持 `--che`；`{python} -m codist.sources --roo . check` 也被误拒。应按实际 parser 的 `allow_abbrev` 设置解析唯一前缀，并使用完整选项的 arity；歧义或未知前缀仍须拒绝。

## P3（记录，不阻断）

- [receipt.md:179](/F:/codist/dispatch/DRW-0019/T03/receipt.md:179)：保留红色探针裁决 A；固定失败不证明“实现前真实失败”，正确性由 green 证据承担。
- [receipt.md:175](/F:/codist/dispatch/DRW-0019/T03/receipt.md:175)：保留未知运行时条件取两分支并集的已披露边界；上述新问题均不属于该边界。