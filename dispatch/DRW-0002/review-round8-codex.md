# 第 8 轮 codex 审查（T06 R4 修后验收，只读）

> 摘录 codex 最终答复；日志全文在仓库外 `codist-dryrun/review-round8-codex.log`。

1. **p1／实现缺陷：F1 的 tab 排除实际无效。**  
   [dsh_bridge.py:211](/F:/codist/src/codist/dsh_bridge.py:211)：`lstrip(" ")` 只移除空格，所以随后取得的 `indent_text` 不可能包含 tab；tab 最后被 `key.strip()` 吞掉，非法缩进仍被认成 canonical 键。

   ```python
   D("records:\n  \tclient-connection/browser-session:\n")
   # 实测 set；按裁决及收据应 unset
   ```

   doctor 同样实测 `set/0`。建议先提取完整空白前缀、检查 tab，再解析键；补纯 tab、空格混 tab、父层带 tab 的测试。[收据:324](/F:/codist/dispatch/DRW-0002/T06/receipt.md:324) 所称“会判 unset”不成立。

2. **p1／实现缺陷：F3 仍把占位前缀当完整值。**  
   [portability.py:197](/F:/codist/src/codist/portability.py:197)：`<…>`、`{…}`、变量分支遇到闭合符或变量名结束便提前返回，丢掉后缀。

   ```python
   for text in (
       "password=<VAR>-R7",
       "password={VAR}-R7",
       "password=$VAR-R7",
       "password=${VAR}-R7",
       "password=%VAR%-R7",
   ):
       print(S(text))
   # 全部实测 []；应报 E_PORT_SECRET
   ```

   内存注入 CLI 后也全部退出 **0**。建议配对占位片段之后继续读取后缀，再对完整 token 判定占位；补上述正例及纯占位负例。[收据:262](/F:/codist/dispatch/DRW-0002/T06/receipt.md:262) 的“完整值、不再前缀匹配”仍不准确。

3. **p2／豁免使用问题：新增项是在冻结误报，并非必要字面量。**  
   [PORTABILITY-EXEMPTIONS.json:15](/F:/codist/docs/PORTABILITY-EXEMPTIONS.json:15)、[test_contract_checklist.py:168](/F:/codist/tests/test_contract_checklist.py:168)：

   ```python
   S("with self.subTest(token=token):")
   # 实测 ['E_PORT_SECRET']
   ```

   `token` 实际遍历 `REQ-610/AC-800/DEC-010`，该文件未发现真实凭据；豁免理由也坦白了误报。但没有必要因此冻结整个文件。最小修法是经督导补一行授权，将参数标签改为 `subTest(ref=token)`，删除该豁免并重算计数；**检测规则不必放宽**。

4. **p2／合同口径问题：canonical 是绝对路径还是最近祖先，仍有歧义。**  
   [dsh_bridge.py:225](/F:/codist/src/codist/dsh_bridge.py:225) 仅比较最近祖先名称：

   ```python
   D("outer:\n  records:\n    client-connection/browser-session:\n")
   # 实测 set
   ```

   这符合裁决写出的“最近浅层祖先为 records”算法，却不符合严格的根路径 `records/client-connection/browser-session`。因此不追加为 worker 实现 p1；督导应先钉明口径。若要求根路径，应同步修订合同并检查完整祖先栈。

5. **p3／收据措辞：到期日当天仍有效。**  
   [receipt.md:327](/F:/codist/dispatch/DRW-0002/T06/receipt.md:327) 写“到期即拒”，而 [portability.py:124](/F:/codist/src/codist/portability.py:124) 使用 `expiry < today`。注入日期实测：**11 月 6 日接受 9 条，11 月 7 日拒绝**。建议写清“有效至 2026-11-06，当天含；次日起拒绝”，无需修改实现。

其余验收结果：

| 项目 | 实测 |
|---|---|
| F1 原两反例、空文件、其他记录 | 符合预期 |
| 键尾空格 | 引号外尾空格 `set`；引号内尾空格 `unset` |
| 重复 `records` | `set`；重复键如何处置尚未钉明 |
| F2 与 F3 原指定反例 | 全部符合预期 |
| 补充扫描 | 双空格 `secret:`、分号、单引号、行尾 CR 均报 |
| `password =R7` | 不报；符合“分隔符必须紧邻键”的现行口径 |
| doctor 四因 | 均可达、分类正确、unset 退 2，无路径和值泄露 |
| F5 路径表 | 读失败和坏编码均退 3、点名参数、不泄露内容 |
| F6 文档 | 第 131 行已恢复要求的原句；其余文档未发现改事实过扫描 |
| F7 | **23 secret / 16 path / 3 hostname＝42；13 文件、9 条豁免，0 unused** |

`--all` 实测退出 **0**，输出 **“清理 0 处，冻结 42 处”**；逐条豁免计数为 **2/6/1/2/1/1/2/1/26**，与收据一致。

范围内共 8 个文件，均在裁决授权清单内；`AGENTS.md`、图纸、PRD、账本未动。`dsh_bridge.py` 仅修改存在性判定及其辅助函数。doctor **160 行**、portability **319 行**。scope 自审复现：代码范围 1 条豁免表声明缺口；最终范围另有收据续改条目，过滤这两个授权路径后 0 条。

本轮**发现 697 条测试，实际执行只读子集 13 条，全部通过、0 skip**；未执行会创建临时文件的全量测试。doctor 使用仓库夹具、portability、ledger 均实测退出 0；两图完整校验及 plan 比对在抑制提交落盘和写锁后返回 0，不能据此宣称原命令或全量已通过。

不能收；p1：F1 混合 tab 缩进误判 set；F3 占位前缀截断导致凭据漏报。
