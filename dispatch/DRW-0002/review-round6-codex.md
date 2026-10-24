71,802
**不能收。本轮发现 3 条实现类 p1、1 条口径类 p1。未发现凭据值泄漏。** 评审范围为 `3ef8d72..6e81343`，全程只读、离线，工作区状态未变。

1. **p1｜实现缺陷：存在记录键仍被判为缺失。**  
   [dsh_bridge.py:192](/F:/codist/src/codist/dsh_bridge.py:192) 调用 `_record_keys`，额外要求记录含有 `kind`，违反 [图纸 D-02:2797](/F:/codist/drawings/DRW-0002.md:2797)“只看记录键在不在”。最小反例是合法 YAML：
   ```yaml
   records:
     client-connection/browser-session:
   ```
   内存假文件实跑：`credential_state → unset`，doctor 文本及 JSON 均退 **2**；合同应为 `set`。建议只在新增的 `credential_state` 中按规范记录键判存在，不改变既有签名、取密钥或投递逻辑。

2. **p1｜实现缺陷：扫描失败被当成扫描干净。**  
   [portability.py:166](/F:/codist/src/codist/portability.py:166) 将 `OSError/UnicodeError` 吞掉并返回空 findings。最小反例：被选中文件的 `Path.read_text` 抛出 `PermissionError` 或 UTF-8 解码错误。本轮注入两类异常后，CLI 均输出 **“清理 0 处，冻结 0 处”并退 0**，应按输入错误退 **3**。建议抛出静态消息的 `InputError`，点名文件，不回显原异常内容；若需要跳过二进制文件，应先明确跳过合同。

3. **p1｜实现缺陷：行内明文凭据漏检。**  
   [portability.py:37](/F:/codist/src/codist/portability.py:37) 的行首锚点使以下最小反例均返回零命中：
   ```text
   GET /?token=FAKE
   x = "password=FAKE"
   ```
   §5 规定这些键后跟非空值应命中，没有“只能位于行首”的限制。建议使用键边界识别赋值，覆盖行内、引号和查询参数场景，继续只输出位置与静态说明。

4. **p1｜合同／督导口径问题：URL 误报不能靠改文档解决。**  
   [portability.py:30](/F:/codist/src/codist/portability.py:30) 忠实执行了 [任务书:54](/F:/codist/dispatch/DRW-0002/T06/prompt.md:54) 钉死的正则，因此不能单归责 worker；但该口径错误：
   ```text
   http://127.0.0.1:55087   → 匹配 p:/
   https://example.com     → 匹配 s:/
   ```
   两例实跑均报 `E_PORT_PATH`。把 [DSH-BRIDGE.md:66](/F:/codist/docs/DSH-BRIDGE.md:66) 改成相对请求路径，本身可以是合法 HTTP 写法，但**不能作为修复误报的办法**；其他地方删除 scheme 已丢失协议说明。最小修法是由督导修正 §5，例如盘符模式增加左边界：
   ```python
   r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/]"
   ```
   然后恢复正常 URL 文档、删除因此产生的豁免，重算冻结数。此问题应按 **p1** 处理，因为当前门禁在迫使合法内容迁就错误规则。

5. **p2｜实现缺陷：凭据占位符误报。**  
   [portability.py:40](/F:/codist/src/codist/portability.py:40) 对 `password=set`、`secret: unset` 均报 `E_PORT_SECRET`，已实跑确认。建议解析匹配值后排除完整的 `set/unset` 占位符，并补相应反例测试。

6. **p2｜实现缺陷：`--root` 缺少解析后边界检查。**  
   [portability.py:143](/F:/codist/src/codist/portability.py:143)、[165](/F:/codist/src/codist/portability.py:165) 只拼接路径，未检查符号链接／Windows junction 的最终目标。最小反例：表内为 `link.txt`，它指向 root 外文件；`is_file/read_text` 会跟随链接。建议统一解析 root 和目标，拒绝最终目标越界，退 **3**。本轮仅静态确认，未创建链接、未读取越界文件。路径表文件本身相对 cwd 定位，则符合现有夹具调用方式。

7. **p2｜文档实现缺陷：清理包含行为与历史事实变化。**  
   [HANDOFF_TWO_MACHINES.md:9](/F:/codist/docs/HANDOFF_TWO_MACHINES.md:9) 把 HTTPS clone 改成 SSH，引入 SSH 认证要求，超出了去机器路径。  
   [HANDOFF.md:173](/F:/codist/docs/HANDOFF.md:173) 把“当时某解释器可用”改成“本机用启动器解析”，新增了未经原文证明的事实；该历史交接文档还明确记载启动器未实现。  
   [DSH-BRIDGE.md:37](/F:/codist/docs/DSH-BRIDGE.md:37) 删除 YAML 的 `secret` 字段，也改变了展示的结构；保留 `secret: # 格式说明` 即可。  
   建议恢复协议和历史事实，只参数化机器位置。`HANDOFF-REV18/REV21` 其余改动保留了版本、脚本名及主要结论，但应明确外部资产定位占位符，避免把“照抄”说明变成未定义模板。

8. **p2｜诊断不足：读取失败被描述为记录不存在。**  
   [doctor.py:77](/F:/codist/src/codist/doctor.py:77) 在权限、编码、解析失败时都输出 `record key absent`。本轮注入这些异常均复现。建议保留 `set/unset` 公共状态，同时用静态原因区分“不可读取／不可解析／记录缺失”，无需新增本轮已移交的 `shape_bad` 状态。

豁免表逐条核对如下；**没有文档路径被豁免，也未发现真实凭据**：

| 条目 | 判定 |
|---|---|
| `src/codist/drawing_codes.py` | fix 文案必要字面量；当前命中属于正则误报 |
| `src/codist/dsh_bridge.py` | URL 合法；应修正正则后删除豁免 |
| `src/codist/portability.py` | 检测正则必要；当前命中属于正则误报 |
| `tests/fixtures/dsh/` | 合理；密钥均对应公开的 `bytes(range(32))` |
| `tests/fixtures/portability/leaky/` | 合理；刻意构造的反例 |
| `tests/test_dsh_bridge.py` | 合理；协议、坏输入及假凭据 |
| `tests/test_dsh_bridge_rev22.py` | 合理；凭据解析夹具 |
| `tests/test_ownership.py` | 合理；非法路径反例 |
| `tests/test_prd_checks.py` | 合理；不可移植命令反例 |
| `tests/test_scope_drift.py` | 合理；盘符、UNC 反例 |
| `tests/test_scope_drift_rev22.py` | 合理；diff 控制字符反例 |
| `tests/test_portability.py` | 合理；扫描器反例 |

**整文件豁免 `dsh_bridge.py` 比收紧正则更差**：它会把将来新增的真实问题一起冻结。当前 path 级豁免符合既定表结构；若要限定到具体规则或字面量，需要督导调整豁免合同。已用内存表验证：缺 `reason/due`、重复路径、绝对路径均拒绝；模拟 **2026-11-07** 时现有表被拒绝。

其余验证结果：

- 标记假凭据全部在内存中构造，覆盖正常、缺记录、畸形内容及读取异常；文本、JSON、错误输出均不含标记。未读取真实凭据。
- 四项摘要键序、正常退 0、缺项退 2、参数错误退 3 均通过；离线且未写盘。
- `dsh_bridge.py` 差异确实只有新增 `credential_state` 的 **14 行**；既有签名、返回结构和投递路径未改。
- `AGENTS.md` 确实只改第 **10 行**；两个新增模块分别 **141／239 行**，均低于 400。
- `--all` 确实排除两个目录，实跑为 **清理 0 处，冻结 36 处／退出 0**；leaky 夹具为 **6 处／退出 2**。
- 发现 **680 项测试、无声明跳过**；原样实跑 **46 项只读测试全部通过**，另有 4 项 bridge 测试以内存文件适配通过。未原样运行会写临时文件的全量测试，因此不把收据的“680 OK”冒充独立实跑。
- scan、ledger full verify、两图 list CLI 均退 0；两图 full 校验及注册门禁函数零 findings。`plan --check` 在仅替换磁盘锁为内存上下文后退 0；未执行会落盘的 full drawing CLI。
- `.tmp-secret.txt` 不存在，未重新引入。

**不能收；p1 清单：①记录键存在性判错；②扫描读取失败放行；③行内凭据漏检；④URL／盘符口径错误及文档绕行。**
