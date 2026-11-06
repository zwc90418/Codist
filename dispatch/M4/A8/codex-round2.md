**REJECT：仍有 1 项 P0，输出文件的链接逃逸未完全封住。覆盖数字、门禁日志、收口对账均核验一致；`plan --check` 回退修复通过。**

1. **P0：只校验日志目录，未校验实际写入文件，仍可越界覆盖账本。**

   位置：[参数检查:778](/F:/codist/dispatch/M4/A8/coverage_check.py:778)、[日志写入:1212](/F:/codist/dispatch/M4/A8/coverage_check.py:1212)、[覆盖写入:121](/F:/codist/dispatch/M4/A8/coverage_check.py:121)。

   `--logs` 只检查目录的解析路径；硬链接检查仅用于 `--json`。如果 A8 内的 `logs/coverage.json` 或某个 `gate-*.txt` 已是指向 `ledger/current.jsonl` 的符号链接或硬链接，目录检查仍通过，后续 `open("w")` 会覆盖真实账本。并且[跑后快照:883](/F:/codist/dispatch/M4/A8/coverage_check.py:883)发生在输出写入之前，这种覆盖不会进入 `read_only.unchanged` 判定。

   这是 E4 明确要求防住的链接逃逸，违反只读边界，按 P0。**本次依据源码确认写入链，未创建链接或执行破坏性写入。**

   最小修法：运行门禁前枚举全部实际输出文件，对每个文件执行真实路径及受保护文件硬链接检查；统一写入函数也应守住同一边界。补日志子文件的符号链接、硬链接拒绝验证。

逐项核验：

- **A1 通过**：独立解析 PRD 机器块，rev19，101 REQ / 125 AC。
- **A2 通过**：registry 有 95 条 revision 记录，去重后 13 个 drawing_id。
- **A3 通过**：独立计算引用并集、与 PRD 的交集及差集，得到覆盖 85/101、未覆盖 16/24；ID 清单与 JSON 一致。
- **A4 通过**：未覆盖 REQ 为 M5 11、M6 5；AC 按所属 REQ 分组，为 M5 16、M6 8。
- **A5 通过**：各里程碑分桶独立复算一致，总数合计 101/125，每桶 covered＋uncovered＝total。
- **A6 通过，注明展示口径**：DRW-0001 为 10/11、M2 的 DRW-0005 为 8/8、DRW-0014 为 12/17，md 与 JSON 一致。收据未列单图计数，其里程碑汇总核对一致。

- **B1 通过**：收据明确将未覆盖 16/24 列为 M5/M6 计划项，没有计入 covered。
- **B2 通过**：4 个 placeholder、16 条未清债务与文件一致，明确声明不是已评审。
- **B3 通过**：PRD rev19、ARCH rev4、DRW-0014 的待评审占位有明示。
- **B4 通过**：明确 agent 评审归 M5、六项作者体验归 M6，本轮不做。

- **C1 通过**：交付 JSON 有 25 条门禁，exit、首尾摘要都有对应输出；无输出命令的摘要为空符合事实。
- **C2 通过**：25 份日志的 cmd、exit、首尾行、stdout/stderr 哈希全部匹配；三个指定关键门禁齐全。
- **C3 通过**：13 张图均逐张执行 `drawing check --stage list`，本次复跑全部成功。
- **C4 通过**：11 条 `E_AC_UNREACHABLE` 均为 warn，全部对应 M5/M6 AC；日志保留完整，收据解释明确。
- **C5 通过**：门禁使用实际解释器的 `-m codist.*` 入口。交付记录为 25 条原生 exit 0；本次沙箱复跑为 24 条原生成功、1 条显式回退。

- **D1 通过**：投影 `ledger_seq=175`、`evidence_digest=837da70d…`。
- **D2 通过**：实际 seq175 为 M4 的 `milestone.closed`，摘要与投影一致。
- **D3 通过**：独立对 59 条 evidence 重算，分别得到 `837da70d…`、`68644a96…`，匹配两个摘要。
- **D4 通过**：事件 payload 确实不含 `content_digest`，收据明确说明来自投影重算。
- **D5 通过**：“未验”说明默认未重跑 closure，并披露另一次可选重跑的摘要漂移。本评审未重跑 closure。

- **E1 通过**：`--no-write` 实跑 exit 0；前后 Git 状态一致，受保护文件及 A8 交付物内容均未变。
- **E2 通过**：账本保持 175 行、末条 seq175，新增事件 0。
- **E3 通过，限实际快照范围**：before/after 完全一致；180 个受保护文件与交付快照逐文件哈希一致。快照确由脚本采集，但不涵盖后续输出写入。
- **E4 不通过**：两条指定越界命令及 `..` 路径实跑均 exit 3、账本未变；日志子文件的链接逃逸仍存在，见 P0。
- **E5 通过**：实际捕获到 `plan --check` 原始 **exit 1 / PermissionError**；`fallback.ok=true`、`degraded=true`，`gates.exit_zero=false`。同一 `derive/render` 重算通过，没有把原始失败改为 0。其他 24 条门禁输出哈希与交付日志一致。
- **E6 部分独立验证**：两次 `--no-write` 捕获的内存 JSON，去掉 `generated_at` 后序列化字节相同。遵守只读限制，未运行默认模式；历史两次默认运行仅有 `determinism.txt` 的比较记录，未独立确认其历史执行过程。

HEAD 为 `12d18e1`、分支 main，相对 `08de323` 仅任务书提交；`report.md` 已存在，`DONE.md` 不存在符合预期。沙箱的 `py -3` 无法发现解释器，实际使用已安装的 Python 3.12.9 完成复跑。全程未写文件、未提交 Git。

VERDICT: P0=1 P1=0 P2=0 REJECT