结论：fail  
P0: 0 / P1: 2 / P2: 1 / P3: 2

本轮只读，未修改文件、写账本或运行测试套件；使用内存探针及真实 argparse 解析器核对命令。

r2 P1-1、P1-2 已修复：多候选读取失败在选择阶段阻塞，写入调用为零；`arch` 条件开关归属正确。P1-3 尚未完整关闭。

## P0（阻断，必须修）

无。

## P1

- **嵌套命令树未接入正式检查入口。** [doctor.py:938](F:/codist/src/codist/doctor.py:938) 调用 `skill_commands(entry.text)` 时漏传 `surface`，仍只解析第一层。实测将 `{python} -m codist.drawing registry rebuild --check` 放入内存 skill 后，`check_skills()` 误报“registry 需要子命令”；真实 CLI 接受该命令。影响 AC-48，r2 P1-3 未关闭。应传入命令树，并补通过 `check_skills()` 的集成断言；现有测试显式传树，绕开了此缺陷。

- **统一入口只重建转发名称，没有接入目标模块的命令树。** [doctor.py:842](F:/codist/src/codist/doctor.py:842) 从静态 parser 建树，而 [__main__.py:67](F:/codist/src/codist/__main__.py:67) 的子解析器仅用于顶层帮助。实测 `{python} -m codist plan --check`、`codist prd check prd/P.md --root .` 均被误报；不存在的 `codist prd frobnicate` 却通过。即使显式传入 `surface` 也如此。应按 `FORWARD` 关联目标模块的完整命令树，并验证统一入口与模块入口判定一致。

## P2

- **开关出现在子命令前时，合法命令被误报。** [doctor.py:530](F:/codist/src/codist/doctor.py:530) 用 `not flags` 限制路径解析，遇到前置开关后无法识别后续子命令。真实 parser 接受 `codist.sources --root . check`、`codist.milestones --root . check`，检查器却解析出空路径并报缺子命令。应依据开关参数个数跳过其值，再继续解析路径；补前置、后置开关的等价性验证。

## P3（记录，不阻断）

- **保留 r2 的 red 合同裁决 A。** [receipt.md:50](F:/codist/dispatch/DRW-0019/T03/receipt.md:50) 已披露末尾固定失败。接受其作为约定收据；不能据此证明实现前真实失败，实现正确性仍由 green 证据承担。

- **未知条件取两分支并集，不能保证不放行假命令。** [doctor.py:669](F:/codist/src/codist/doctor.py:669) 会收录条件分支中的开关。内存探针确认，`if runtime_condition(): p.add_argument("--conditional")` 会无条件进入命令面；运行时条件为假时便会漏报。按本轮指定策略记录为边界，应明确披露，不能宣称静态通过即证明当前运行配置支持。

其余复核：规则四态、注入拒写、`plan --check` 字节比较与不写 PROGRESS 分支符合预期，生成链未发现墙钟读取；六片行数为 43/70/93/54/58/36，人工 AC 均为 open。能力表原 359 项不变，仅追加 7 项，冻结摘要匹配。27 条证据哈希全部匹配，三个负例首行码正确；全量日志为 `Ran 2708 tests / OK`，本轮未重跑。