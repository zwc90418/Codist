# 第 7 轮 codex 审查（T06 R3 修后验收，只读）

> 摘录 codex 最终答复；日志全文（416 KB，含工具调用）在仓库外 `codist-dryrun/review-round7-codex.log`。

1. **p1｜实现缺陷｜F1：canonical 路径判定仍有双向错误。**  
   [dsh_bridge.py:199](F:/codist/src/codist/dsh_bridge.py:199)、[dsh_bridge.py:214](F:/codist/src/codist/dsh_bridge.py:214)：全部解析失败后丢弃已识别的键，再用不检查父层级、不识别引号的文本兜底。

   ```python
   D('records:\n  wrong/key:\n    client-connection/browser-session:\n')
   # 实际 set；canonical 路径不存在，应 unset

   D('records:\n  "client-connection/browser-session":\n    secret: "R7_MARK')
   # 实际 unset；canonical 键存在、仅值畸形，应 set
   ```

   两例经 `doctor.main` 实测分别退 **0、2**，均与应有结果相反。建议按键路径增量识别，保留已识别的 canonical 键；兜底同样检查层级和引号。此问题不能归入 `shape_bad` 延期。

2. **p1｜实现缺陷｜F3：括号和逗号排除造成明文凭据漏报。**  
   [portability.py:50](F:/codist/src/codist/portability.py:50)、[portability.py:181](F:/codist/src/codist/portability.py:181)：`(` 被当成禁止的左邻字符；逗号后的冒号赋值一概被当成函数参数。

   ```python
   S('(token=R7_MARK)')
   S('{x: 1, secret: R7_MARK}')
   # 均实际 0；应各命中 1
   ```

   完整 CLI 两例均报“清理 0 处”并退 **0**。建议恢复普通键边界；类型注解排除必须确认代码上下文，不能仅凭逗号。收据声明 false-negative 不构成裁决豁免。

3. **p1｜实现缺陷｜F3：占位符排除没有比较完整值。**  
   [portability.py:52](F:/codist/src/codist/portability.py:52)：`\b` 将 `set-…`、`unset.…` 也排除；引号和查询参数边界也未按值处理。

   ```python
   S('password=set-R7_MARK')       # 实际 0，应 1
   S('url?api_key=unset.R7_MARK')  # 实际 0，应 1
   S('password="set"')            # 实际 1，应 0
   S('url?token=&x=1')            # 实际 1；token 实为空
   ```

   前两例 CLI 均退 **0**。建议先提取完整值，处理引号及 `&`、逗号、右括号等结束边界，再精确排除空值、`set/unset` 和占位符。

4. **p2｜实现缺陷｜F5：解析失败分类仍然错位。**  
   [doctor.py:83](F:/codist/src/codist/doctor.py:83)：用原文是否包含键名猜解析状态。

   ```python
   D('not valid yaml')
   # 实际 record key absent，应 unparsable

   D('# client-connection/browser-session\nrecords:\n')
   # 实际 unparsable；这是合法的缺记录文件
   ```

   区分原因值得保留，能分别指导修复权限、格式或记录配置；但当前分类不可靠。`unparsable` 分支**可达**，并非死代码。建议从同一次读取、解析结果取得原因，避免再次读取及子串猜测；公共状态继续只有 `set/unset`。

5. **p2｜实现缺陷｜F2：路径表自身读取失败仍未点名文件。**  
   [portability.py:142](F:/codist/src/codist/portability.py:142)：被列出的文件读取失败已正确退 3、点名且不泄露；路径表自身失败仅输出 `path table is unreadable/not valid UTF-8`。

   ```python
   with patch.object(p, "load_exemptions", return_value=()), \
        patch.object(Path, "read_text", side_effect=PermissionError("R7_MARK")):
       p.main(["check", "--paths-from", "specific-table.txt"])
   # 退 3，但没有 specific-table.txt；未泄露 R7_MARK
   ```

   建议附上用户指定的路径表名称，并补路径表坏编码测试。

6. **p2｜文档缺陷，另有合同口径边界｜F4/F7：新增了错误的校验器事实。**  
   [HANDOFF-SUPERVISOR.md:131](F:/codist/docs/HANDOFF-SUPERVISOR.md:131) 声称 `drawing check` 的盘符规则已加左边界，HTTP 不再误判；实际 [drawing_checks.py:188](F:/codist/src/codist/drawing_checks.py:188) 仍使用旧正则。

   ```python
   from codist.drawing_checks import _portable
   _portable("{python} -m codist.dsh_bridge --base http://127.0.0.1:55087")
   # False；实际产生 E_CMD_NOT_PORTABLE
   ```

   本轮应先把文档写准确：改的是仓库扫描器。是否同步修改图纸命令判据，应由督导补授权及合同口径，不能要求 worker 越权修改其他校验器。

7. **p3｜收据错误｜冻结分类数字不符。**  
   [receipt.md:214](F:/codist/dispatch/DRW-0002/T06/receipt.md:214) 写路径 14、凭据 12、主机名 3；实测是 **16、18、3，总计 37**。

   ```python
   from collections import Counter
   Counter(x.code for x in p.check(all_files=True)[1])
   ```

   建议按实测更正；总数 37、文件数 13 正确。

其余验收结果：

| 项目 | 独立复验结果 |
|---|---|
| F1 基础例 | 无 `kind`、普通畸形值均 `set/0`；空文件、其他记录 `unset/2` |
| F2 被扫描文件 | 坏 UTF-8、PermissionError 均退 3，点名文件，不回显内容或异常标记 |
| F3 指定基础例 | 四种明文、Bearer、私钥均报；四种指定占位均不报；输出未泄露假值 |
| F4 URL/盘符 | 两种 URL 不报；`F:\…`、`C:/…` 仍报 |
| F6 | `..`、绝对路径、同盘及跨盘路径均退 3；合法相对路径可读；模拟链接解析到 root 外退 3 |
| F7/F8 | 原裁决基础反例已进入测试；上述新增边界缺少覆盖 |

真实 junction 创建会写盘，因此本轮仅模拟其解析结果，未创建或实跑链接。仓库已包含 Windows junction 测试。

与 `90e8b58` 对照，DSH 的 HTTP、YAML `secret:`、HTTPS clone 和解释器事实已恢复原意；其他位置参数化未发现新增历史事实。例外就是上述 `HANDOFF-SUPERVISOR.md:131`。

豁免表逐项重算：

- 删除的三条当前均 **0 命中**；保留九条分别命中 **2、6、4、3、1、1、2、1、17**，合计 37。
- `--all` 实测 **退 0，清理 0 处，冻结 37 处**。
- 路径级豁免确实会隐藏新增真凭据：内存注入豁免文件的明文后，结果仍是待清理 0、冻结 1。这是现有合同边界，应登记更细的冻结约束；不是本轮新增实现 p1。
- 三条删除不能反过来证明检测没有放宽；`dsh_bridge.py` 的部分不命中依赖 F3 的过宽排除。

本轮 11 个变更文件均在裁决授权内；两个声明缺口复现，不判越界。`AGENTS.md`、图纸、PRD、账本未改。`doctor.py` **149 行**、`portability.py` **266 行**。

验证限制明确如下：夹具 `doctor`、`portability --all`、`ledger verify --full` 原逻辑均退 0；两图和 `plan --check` 在禁用锁文件及提交写入后退 0。现有只读测试 **13 通过、0 skip**；发现测试数为 **691**，但未执行会写临时文件的全量测试，不能声称本轮独立证实“691 全绿”。

收据 §R3.6 中，二进制处理、路径豁免、跨平台 junction 未验证、位置参数化和声明缺口基本成立；其中 F3 漏报与 F1 兜底错误应修，不能只列风险。另需澄清：非 UTF-8 输入退 3；`due=2026-11-06` 当日仍有效，**11 月 7 日**才拒绝。

不能收：p1＝F1 canonical 键判定双向错误；F3 括号/逗号上下文漏报；F3 占位值前缀导致凭据漏报。
