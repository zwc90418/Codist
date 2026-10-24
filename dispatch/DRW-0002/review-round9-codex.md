# 第 9 轮 codex 审查（T06 R5 修后验收，只读）

> 摘录 codex 最终答复；日志全文在仓库外 `codist-dryrun/review-round9-codex.log`。

1. **p1｜实现缺陷：canonical 根层约束只在兜底分支生效。**  
   [dsh_bridge.py:203](/F:/codist/src/codist/dsh_bridge.py:203) 的提前返回绕过了第 225 行的祖先栈检查。裁决明确要求 `records` 缩进为 0，下面却返回 `set`：

   ```python
   from codist.dsh_bridge import _credential_state_text as D
   print(D(" records:\n   client-connection/browser-session:\n"))
   # 实测 set；按 ruling-r5.md:22 应 unset
   ```

   同输入经公开 `credential_state` 和 doctor 均为 `set`，doctor 退出 **0**。建议所有 canonical 判定共用同一套根层与 tab 规则，保留旧数组记录的独立兼容判据；补上根层非零缩进测试，并更新第 195 行仍写“最近祖先”的注释。

2. **p2｜合同/口径问题：完整匹配仍允许把组合 token 当单个占位。**  
   [portability.py:233](/F:/codist/src/codist/portability.py:233) 严格执行了裁决中的宽泛正则，但仍有漏报边界：

   ```python
   from pathlib import Path
   from unittest.mock import patch
   from codist.portability import _scan

   for text in ("password=<A>-<B>", 'password="{A}-{B}"'):
       with patch.object(Path, "read_text", return_value=text):
           print(_scan(Path("."), "memory.txt"))
   # 两条均 []
   ```

   这符合裁决的 `^<.+>$`、`^\{.+\}$`，**不追为本轮实现 p1**。建议督导明确组合占位是否应报；若应报，先收紧合同中的占位语法，再同步实现与夹具。§R5.6 尚未列出此边界。

3. **p2｜授权口径问题：恢复豁免超出了“删一条”的文字范围。**  
   [PORTABILITY-EXEMPTIONS.json:20](/F:/codist/docs/PORTABILITY-EXEMPTIONS.json:20) 新增了 `tests/test_dsh_bridge_rev22.py`，而裁决 §2 只写“删一条”；[receipt.md:337](/F:/codist/dispatch/DRW-0002/T06/receipt.md:337) 将其表述为已授权。

   ```powershell
   git diff 493f273..HEAD -- docs/PORTABILITY-EXEMPTIONS.json
   ```

   基线实际有 **9 条**，只删除应为 **8 条**，裁决却要求回到 9 条，本身存在计数矛盾。恢复项确有 **3 处夹具命中**，理由成立；建议督导补明恢复授权并纠正基线计数。这不是授权外文件改动，也不计 p1。

**其余验收结果：**

- F1 指定的混合 tab、键前 tab、纯 tab 父层、`outer→records` 均 `unset`；正常及引号键为 `set`，doctor 一致。重复 `records` 为 `set`；冒号前尾随空格为 `set`，引号内键名尾随空格为 `unset`。
- F2 五个带后缀正例及三个补充反例均报；五种纯占位、`password="set"`、空 token 均不报。CLI 输出未回显值。
- F3 测试 diff **只改一行关键字名**，断言和期望未变；`subTest(ref=token)` 经全部 portability 规则扫描 **0 命中**，整个 checklist 文件也为 0，已撤销豁免。
- 实测 **清理 0、冻结 60、13 文件、9 条豁免、0 unused**；分类为 secret/path/hostname = **39/18/3**。逐条命中数 **2/6/3/3/1/1/2/1/41**，与收据一致。
- **p3：F4 已修，无新增问题。** §8 与 §R5 到期语义一致；注入日期实测 11-06 接受，11-07 拒绝。
- 共改 7 个授权文件；`AGENTS.md`、图纸、PRD、账本未动。doctor **160 行**、portability **324 行**。
- 前轮 **13 组回归探针通过**；另执行 **10 条只读测试，全部通过、0 skip**。全量仅发现 **701 条**，未执行会创建临时文件的全量测试，不能独立确认收据的全量通过声明。
- doctor 使用仓库夹具、portability、ledger verify 实测退出 **0**。两图完整校验面及 plan 派生校验通过，但锁与图纸提交步骤在内存中禁用，不能算原命令完整运行。一次直接 `plan --check` 被沙箱阻止创建锁，未写入成功。

未访问真实凭据、未联网、未修改文件、未提交 Git。

不能收；p1 清单：F1 前置解析分支绕过 `records` 必须缩进为 0 的 canonical 判据。
