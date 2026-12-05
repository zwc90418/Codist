结论：fail  
P0: 0 / P1: 2 / P2: 0 / P3: 2

本轮只读，未修改文件、写账本或运行测试套件。独立内存探针确认：r3 三条原始复现均已修复；抽检的统一入口与模块入口同判。但命令树与前置开关解析仍有以下缺口。

## P0（阻断，必须修）

无。

## P1

- **命令树遗漏 argparse 自动生成的开关，仍会误拒真实命令。**  
  位置：`src/codist/doctor.py:772`、`:788`；真实声明见 `src/codist/drawing.py:1812`。捕获真实 argparse 后逐节点对照：`drawing` 的 `check/audit/amend` 均支持 `--no-strict`，静态树却缺失；`drawing`、`impact` 各层的 `--help` 也未入树。实测 `{python} -m codist.drawing check drawings/DRW-0019.md --stage list --no-strict` 被真实 parser 接受，正式 `check_skills()` 却报 `SKILL_DRIFT`；`codist.impact status --help` 同样误报。**AC-48 仍存在真实命令误阻断，c18 不能证明树覆盖真实 argparse。** 应建模 `BooleanOptionalAction` 的反向开关及自动 help，并处理 help 无需完整子命令的语义；补真实 parser 与正式检查入口的对照断言。

- **前置开关靠子命令名称猜测参数数量，会吞掉假子命令并放行。**  
  位置：`src/codist/doctor.py:527`。实测 `{python} -m codist.sources --root check frobnicate`：真实 parser 将 `check` 作为目录值，因子命令 `frobnicate` 非法而退出 2；当前检查却提取 `path=("check",)`，正式 `check_skills()` 返回空 findings。另一个复现是 `codist.sources --json frobnicate check`：无参数的 `--json` 把 `frobnicate` 吞掉，同样错误放行。两种入口均复现。**这是 AC-48 的假命令漏检，并非已接受的未知条件并集边界。** 应在树中保存开关的 `action/nargs`，按实际参数数量消费 token，同时区分 `--flag=value`，不要按下一词是否碰巧是子命令来猜。

## P2

无。

## P3（记录，不阻断）

- **保留红色探针裁决 A。** `dispatch/DRW-0019/T03/receipt.md:50` 已披露末尾固定失败。可按既定收据合同接受，但不能据此证明实现前真实失败；功能正确性仍由对应 green 证据承担。

- **保留未知条件两分支并集边界，但交付披露尚未补齐。** `src/codist/doctor.py:686` 的内存探针确认两个分支的开关均入树，因此可能放过当前运行条件下不支持的开关。当前 `dispatch/DRW-0019/T03/receipt.md:160` 的 §10 未说明此限制，`report.md` 尚不存在。应在收据或最终报告明确写出，避免把静态通过描述成运行时支持保证。

其余复核通过：规则四态与注入拒写、重复注入字节一致；进度连续两次派生与磁盘逐字节一致，未触发墙钟探针且文件未变；六片行数为 43/70/93/54/58/36；人工 AC 均为 open；能力表原 359 项未变，仅追加 7 项，冻结摘要匹配。27 条证据哈希及三个负例首行码全部匹配；现存日志为 `74 tests / OK`、`2712 tests / OK`，本轮未重跑。