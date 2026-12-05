6 条中：①核心顺序已修，②③未修完，④⑤⑥已修。生成器中也保留了下面这些遗漏。

已有 [_c12.json](/F:/codist/dispatch/DRW-0020/run/_c12.json) 的 10 条 block 全部来自本图禁止写入的外部对象：`reviews/` 的 PRD 评审与图纸占位，以及 `arch/impacts/` 的影响面记录。本轮命令因 `py` 返回 `No installed Python found!` 未能启动，不能确认当前数量；这些门禁不计入以下问题。

- [P1] [T04/C-02、D-02、must_not](/F:/codist/drawings/DRW-0020.md:1455) — **第②条仍主要是解释文字变化。** PRD rev33 将完整 c4 绑定到 `Receipt.test_c4`，本图仍认领 AC-173、执行该类并点名 c4，却把该方法降为接口测试；写“完整验收归 Submit”没有改变机器绑定。D-02 实际也没有所述接口边界，`must_not` 仍要求“不得允许没有收据也能提交”。— 接口测试另命名，保留 `Receipt.test_c4` 的真实提交验收语义；在图纸中安排可执行的跨图验收或延期合同，明确完整验收前不得关闭该 AC，并同步 D-02、`must_not`。

- [P1] [T06/declarations.contracts](/F:/codist/drawings/DRW-0020.md:2056) — **第③条只修了写权，合同冲突仍在。** 此处仍写“本任务只复跑，不新增断言”，与 D-02 要求新增 Docs 类及其断言直接冲突。— 明确允许新增 Docs 断言，仅禁止修改 T01–T05 的既有断言。

- [P2] [§5.2 拆分后的交叉引用与 T06 验收](/F:/codist/drawings/DRW-0020.md:1921) — 表已拆成五项，但 T06/C-09、X-02、D-02 仍固定验收“四行”，未定义合并覆盖关系；T01/D-06（878 行）和 T05/C-02（1630 行）还把 doctor 指向第 4 行，该行现在是 `once`。— 将 doctor 引用改为第 5 行；同步清单与 Docs 断言覆盖五项，或明确四行如何完整覆盖五项及各自施工任务、验收命令。

P3（只说明，不动）：正文有两个“§5.3”，引用编号不唯一，不影响 verdict。

VERDICT: changes-requested