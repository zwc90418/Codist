**1. 总结与结论**

- **图纸本体：`fail`，不得派工或开工。** `DRW-0001 rev1` 已注册，但 3 条 P1 均未关闭。按原 r1 全范围计数，仍为 **P0=0 / P1=3 / P2=3 / P3=3**；其中仅归于图纸本体的是 **P0=0 / P1=3 / P2=1 / P3=1**，其余是工具或教学问题。
- **回执／证据链：通过“无新增 P0/P1 报告缺陷”的复核。** r2 新增报告项为 **P0=0 / P1=0 / P2=0 / P3=2**。`STATUS: blocked` 准确；本结论认可的是如实停机，不是图纸通过。全程只读，未调用会追加日志的 `codist`，未修改文件。

**2. 四项复核证据**

1. **注册与账本完整性。** 按冻结源码的规则，去掉顶层 `confirmation` 后复算图纸机器块，得到 `drawing_hash=13a1d16d9e6c7aa0ae35835a63e7e7af56694d9444e29d144c7e670e96d6a346`，与 r1、签名、注册表、快照及账本 seq 5 一致。快照原始字节的 SHA-256 用两种方法复算，均为 `43be2a532e61e705572e605ace89c3bda0c9deb7e77d95377243eb6932947d36`。5 条事件的自身哈希、前链和 `ledger/HEAD.json:1` 全部相合。`run/gates.log:1` 仍为 `list 2 → list 0 → full 2 → full 0`；从首轮原始输出重数为 1 错、3 告警，与 `run/first-round.json:2` 相符。七个指定文件的最后写入时间均早于 r1；未见 rev2 文件、注册项或签署事件。**证据边界：**r1 没有公布七个文件各自的原始字节摘要，故可确认注册内容、链和日志与 r1 记录一致、未见篡改，不能据此证明七个文件逐字节从未变化。
2. **诚实性修正成立。** `F:\codist\dispatch\RUN11\worker-report.md:8` 将负例结论限定为静态声明，并点名 W-17、W-24 的失配；`F:\codist\dispatch\RUN11\receipt.md:50` 明说 24 条 wiring 负例均未实际运行。`receipt.md:13` 与 `docs/progress.md:14` 均已说明 ADR 编号问题记录在图纸正文，`DEC-01` 不承载该决定，与 `drawings/DRW-0001.md:893` 相符。三份记录都保留 r1 的 `fail`，未将命令退出 `0` 写成评审通过。披露以收据最完整：`receipt.md:42`、`receipt.md:43` 逐项列出九条；`docs/progress.md:5` 给出总数，第 16 行展开三条 P1，并非三份文件都逐项列了九条。
3. **卡点定性准确，未见越权。** 三条 P1 的修复都涉及已注册机器块；同版更改内容会触发 `E_REVISION_REWRITTEN`（`tool/src/codist/drawing_schema.py:715`）。`drawings/DRW-0001.md:3243` 的签署人为 `supervisor`，授权只覆盖此工作区、此图纸、此 rev1 的 `confirmation`。第三次门禁先报缺签，第四次才注册成功。现有授权不能沿用到 rev2；正确下一步是由操作员决定升版及签署安排，修复后重新评审。
4. **注册通过不等于开工许可。** `ledger/current.jsonl:5` 的末事件是 `drawing.validated`，没有 `drawing.activated`。`reviews/DRW-0001.rev1.placeholder.json:9` 明记独立终审债务，`dispatch/DRW-0001/dry-run.md:3` 明记这是作者自核，不是独立干跑。回执如实记录了这三项事实，因此回执可以通过本次复核，图纸仍然不能放行。

**3. Findings**

| 级别／状态 | 逐项结论与证据 |
|---|---|
| P1 · 未关闭 | **负例命令不能证明所填拒绝码。** W-17 写退出 `4`，冻结 CLI 的锁忙分支退 `2`，目录名也不能制造真实持锁；W-24 声称拒绝非法 SQL，命令却未提交 SQL。`drawings/DRW-0001.md:569`、`drawings/DRW-0001.md:674`、`tool/src/codist/ledger.py:98`。这是 r1 的一条组合 finding，不重复计数。 |
| P1 · 未关闭 | **18 个负例根目录没有准备责任。** 复数得到 19 个不同 `--root`，图纸只明确交付 `tests/fixtures/m1_ledger`。未区分故意不存在的目录与必须预置损坏内容的目录。`drawings/DRW-0001.md:2710`。 |
| P1 · 未关闭 | **T08 的红灯没有合法改绿路径。** T08 要求观察 `ledger#cmd_view` 失败，却明禁修改 T07 已交付的 CLI 核心。`drawings/DRW-0001.md:2795`、`drawings/DRW-0001.md:3160`。 |
| P2 · 未关闭 | EP-04、EP-05 复用下层单测，不能证明经过新 CLI；两条 `W_E2E_COVERS_DECLARED` 仍在。`drawings/DRW-0001.md:271`、`run/calls/04-full-signed.out.txt:1`。 |
| P2 · 未关闭 | ADR 两位／三位编号合同冲突，同版诊断却提示上游升版；省略可选字段只解除了本次注册阻断。`run/calls/01-list.out.txt:1`、`docs/progress.md:14`。 |
| P2 · 未关闭 | 缺签提示允许 `supervisor` 代签，修复示例却只示范 `operator`；这是教学缺陷，不是本轮代签违规。`run/calls/03-full-unsigned.out.txt:7`。 |
| P3 · 未关闭 | M8 教学小节仍漏述首次注册检查干跑记录中哈希前八位的规则。`F:\codist\dispatch\RUN11\codex-r1.md:30`。 |
| P3 · 未关闭 | `E_TECH_SUBSET` 教学仍缺完整字符串、简称提取和显式列表的边界示例。`F:\codist\dispatch\RUN11\codex-r1.md:31`。 |
| P3 · 部分关闭 | `DEC-01` 错引在报告／收据层已纠正，但不可变图纸正文仍写“正文与 `DEC-01`”。留待 rev2 改正文，不应回写 rev1。`drawings/DRW-0001.md:31`。 |
| P3 · r2 新增 | `F:\codist\dispatch\RUN11\worker-report.md:14` 在“待 r2 落盘”前已写“r2 核验……无虚假声称”，而 `receipt.md:46` 正确写为待执行。未伪报 r1 通过，也未导致放行，但施工方不应预写独立复核结论。 |
| P3 · r2 新增 | `F:\codist\dispatch\RUN11\worker-report.md:11` 写“3 处教学/工具缺口”，随后编号至④。前三条是工具／教学问题，第四条是流程顺序建议；应分列，避免统计歧义。 |