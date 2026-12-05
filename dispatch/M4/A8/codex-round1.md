**REJECT：发现 2 项 P0，均涉及只读边界。覆盖数字、历史门禁日志和 seq175 收口对账均核验一致。**

1. **P0：输出参数可覆盖真实账本或已注册产物。**  
   位置：[coverage_check.py:691](/F:/codist/dispatch/M4/A8/coverage_check.py:691)、[写入点:1095](/F:/codist/dispatch/M4/A8/coverage_check.py:1095)。  
   `--json/--logs` 接受任意路径，未限制在 A8 内。例如 `--json ledger/current.jsonl` 会进入覆盖写入路径。并且“跑后快照”在第 779 行已完成，后续覆盖不会反映到 `read_only.unchanged`。这直接违反 E4。**本评审未执行该危险参数。**  
   最小修法：运行前解析真实路径，拒绝所有 A8 目录外的输出位置，包括路径穿越和符号链接逃逸。

2. **P0：`--no-write` 仍调用具有账本目录写路径的门禁。**  
   位置：[coverage_check.py:625](/F:/codist/dispatch/M4/A8/coverage_check.py:625)、[plan.py:57](/F:/codist/src/codist/plan.py:57)、[ledger_store.py:386](/F:/codist/src/codist/ledger_store.py:386)。  
   `plan --check` 使用 `O_RDWR | O_CREAT` 打开 `ledger/.lock`，空文件时还会写入一个字节。本次只读复跑实际因此触发 `PermissionError`：该门禁 exit 1，检查器 exit 3，其余 24 条成功。违反禁止向 `ledger/` 写入的边界；现有快照相同只能证明内容未变，不能证明没有写路径。  
   最小修法：让 `plan --check` 使用不写仓库文件的一致性读取方案，再完整复跑；不能跳过门禁或吞掉错误。

逐项核验结果：

- **A1：通过。** 独立解析 PRD 机器块，确为 rev19、101 REQ、125 AC。
- **A2：通过。** registry 共 95 条 revision 记录，去重后 13 个 drawing_id。
- **A3：通过。** 独立求图纸引用并集及 PRD 交集，覆盖 85 REQ / 101 AC；差集为 16 / 24，与 JSON 完全一致。
- **A4：通过。** 未覆盖 REQ 为 M5 11、M6 5；AC 按所属 REQ 归属，为 M5 16、M6 8。
- **A5：通过。** 各里程碑分桶独立复算一致，总数合计 101 / 125，每桶均满足 covered＋uncovered＝total。
- **A6：通过，注明展示口径。** 抽查 DRW-0001 为 10/11、M2 的 DRW-0005 为 8/8、DRW-0014 为 12/17，md 与 JSON 一致。收据未列单图计数；其里程碑汇总全部核对一致。

- **B1：通过。** 收据明确把 16/24 列为 M5/M6 计划内未覆盖项。
- **B2：通过。** 实际存在 4 个 placeholder、16 条未清债务，收据明确声明不是已评审。
- **B3：通过。** PRD rev19、ARCH rev4、DRW-0014 的待评审占位均有明示。
- **B4：通过。** agent 评审归 M5、六项作者体验归 M6，本轮不做。

- **C1：历史收据通过；本次复跑有差异。** 保存的 25 条 exit、首尾摘要均有对应原始输出；本次第 9 条因上述锁文件问题失败。
- **C2：通过。** 逐条核对全部日志的 cmd、exit、首尾行及 stdout/stderr 哈希，均匹配 JSON；三个指定关键门禁齐全。
- **C3：通过。** 13 张图均逐张执行 `drawing check --stage list`，本次也全部成功。
- **C4：通过。** 11 条 `E_AC_UNREACHABLE` 均为 warn，全部对应未覆盖的 M5/M6 AC；原始输出和收据解释齐全。
- **C5：通过。** 门禁统一使用实际解释器的 `-m codist.*` 入口。未发现伪造历史门禁的证据。

- **D1：通过。** 投影 `ledger_seq=175`，摘要为 `837da70d…`。
- **D2：通过。** 实际账本 seq175 为 M4 的 `milestone.closed`，摘要一致。
- **D3：通过。** 独立对 59 条 evidence 重算，得到 `837da70d…` 和 `68644a96…`，分别匹配两个摘要。
- **D4：通过。** 事件 payload 确实不含 `content_digest`；收据明确说明其来自投影重算。
- **D5：通过。** “未验”已说明默认不重跑 closure，并披露另一次可选重跑的摘要漂移。本评审未重跑 closure。

- **E1：通过。** 复跑前后 Git 状态一致，A8 外无变化；受保护文件及 A8 交付物内容均未变。
- **E2：通过。** 账本始终 175 行，末条 seq175，本轮新增事件 0。
- **E3：通过，但证明范围有限。** 保存的 before/after 完全一致，180 个受保护文件的快照也与当前实算一致；源码确实现场采集这些值。
- **E4：不通过。** 见两项 P0。
- **E5：部分验证。** 两次 `--no-write` 的内存结果去除 `generated_at` 后逐字节相同，但均 exit 3。未运行默认写入模式，不能独立确认日志声称的历史两次默认成功运行。

HEAD 为 `12d18e1`、分支 main，相对 `08de323` 仅任务书提交；`report.md` 已存在，`DONE.md` 不存在符合预期。`py -3` 在沙箱无法发现解释器，本评审使用已安装的 Python 3.12.9 执行。全程未写文件、未提交 Git。

VERDICT: P0=2 P1=0 P2=0 REJECT