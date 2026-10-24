# T06 第 7 轮审查裁决（R4 修轮）

> 督导裁决，2026-10-24 23:10 +08。审查方：codex（`dispatch/DRW-0002/review-round7-codex.md`，判**不能收**：3 条 p1 + 3 条 p2 + 1 条 p3）。
> 我逐条跑反例（脚本在仓库外）：**7 条全部成立**，无一条误报。其中 **p2-6 又是我的口径错**（我让 R3 改掉了一句本来就正确的话），先认账。

## 0. 我的复现（`39eb451..HEAD`，691 tests）

| # | 反例 | 实测 | 应然 |
|---|---|---|---|
| p1-1a | `records:` 下是 `wrong/key:`，记录键出现在**更深一层** | `credential_state → set` | `unset`（canonical 路径不存在） |
| p1-1b | `"client-connection/browser-session":`（**引号键**）+ 值畸形 | `unset` | `set`（键在） |
| p1-2a | `(token=R7_MARK)` | `清理 0 处`，退 0 | 命中 1 |
| p1-2b | `{x: 1, secret: R7_MARK}` | `清理 0 处`，退 0 | 命中 1 |
| p1-3a | `password=set-R7_MARK` | 退 0 | 命中 1 |
| p1-3b | `url?api_key=unset.R7_MARK` | 退 0 | 命中 1 |
| p1-3c | `password="set"` | 命中 1 | 不命中（占位值） |
| p1-3d | `url?token=&x=1` | 命中 1 | 不命中（值为空） |
| p2-4a | `not valid yaml` | `record key absent` | `unparsable` |
| p2-4b | `# 记录键注释` + `records:` | `unparsable` | `record key absent` |
| p2-5 | `--paths-from specific-table.txt` 读失败 | 只说 `path table is unreadable`，不点名 | 点名该表 |
| p2-6 | `_portable("{python} -m codist.dsh_bridge --base http://…")` | `False`（`drawing check` 仍判 `E_CMD_NOT_PORTABLE`） | 文档不该声称已修 |
| p3-7 | 冻结分类计数 | `E_PORT_SECRET 18 / E_PORT_PATH 16 / E_PORT_HOSTNAME 3` | 收据写的 14/12/3 错 |

**口径认错（第二次）**：`docs/HANDOFF-SUPERVISOR.md:131` 原来写"`drawing check` 的命令不许出现 URL scheme（会被 `[A-Za-z]:[\\/]` 判不可移植）；写 `host:port`"——**这句话本来就是对的**（`drawing_checks._portable` 至今没有左边界）。R3 我让它改成"已加左边界、`http://` 不再被误判"，把一句真话改成了假话。R4 恢复原句，并登记 **G-37**（`drawing_checks` 的盘符规则也该加左边界，归 rev15/T01，不由本任务越权改）。T06 的授权文件里**没有** `src/codist/drawing_checks.py`，不许动它。

## 1. 本轮必修（F1–F7）

### F1（p1）canonical 记录键：按**层级路径**判，不按子串

`credential_state` 现在的兜底是"整行等于键名"，所以错层也算命中；而解析失败时又会丢掉已经认出的键。改成一层缩进走查：

- 逐行扫非空、非注释行；按前导空格算缩进（含 tab 的行按不可判处理，不参与）；
- 维护 `(缩进, 键)` 栈：遇到 `key:` 就把栈里缩进 ≥ 当前的行弹出；键文本**去掉成对引号**（`"…"`、`'…'`）后再比；
- 命中条件：该行键 == `client-connection/browser-session`，且**最近的祖先**（栈里缩进更小的最近一行）键 == `records`；
- 命中即 `set`，与值是否可解析无关；`_record_keys` 仍只服务旧 `records/@<i>`（**不改**）；
- 反例进测试：`wrong/key` 下的记录键 → `unset`；引号键 + 畸形值 → `set`；空文件、只有别的记录 → `unset`。

### F2（p1）凭据键名的左右边界

- 左边界改成与盘符规则一致：`(?<![A-Za-z0-9_])`——`(`、`{`、`"`、`,`、空格、行首都算边界；`xpassword=` 仍不算。
- **删掉**现在"逗号后一个 `:` 一律当函数参数"的排除（`{x: 1, secret: …}` 被它吃掉）。

### F3（p1）先取完整值，再判它是不是凭据

- 值终止符：空白、`&`、`,`、`)`、`]`、`}`、`;`、`#`、`` ` ``；若值以 `"` / `'` 开头，取配对引号内的内容并保留到引号为止。
- 取完完整值后再排除（**逐个全值比较，不许前缀匹配**）：
  - 空值；`set`；`unset`；`***`；`…`；`...`；
  - `<…>` 占位、`{…}` 模板、`$VAR` / `${VAR}`、`%VAR%`；
  - **类型名**：`bytes`、`str`、`int`、`float`、`bool`、`dict`、`list`、`Any`、`Path`、`None`——这一条替代 `_skip_credential`，签名里的 `, secret: bytes` 自然被排除。
- 反例进测试：`password=set-R7_MARK`、`url?api_key=unset.R7_MARK`、`(token=…)`、`{x: 1, secret: …}` 都要报；`password="set"`、`url?token=&x=1`、`def f(a, secret: bytes)` 不报。

### F4（p2）`doctor` 的四种原因要真的对得上

一次读取，按下面顺序判，公共状态仍只有 `set`/`unset`、unset 退 2、不打印路径与值：

| 情形 | 说明 |
|---|---|
| 路径不是文件 | `absent` |
| 读取抛 `OSError` | `unreadable` |
| 解码失败，或文本里有**非空非注释行不含 `:` 且不以 `-` 开头**（不是映射形状） | `unparsable` |
| 形状像映射、但没有 canonical 记录键 | `record key absent` |
| 有记录键 | `set` |

反例进测试：`not valid yaml` → `unparsable`；`# 记录键注释` + `records:` → `record key absent`。

### F5（p2）路径表自身读不了要点名

`path table is unreadable: <paths-from>` / `path table is not valid UTF-8: <paths-from>`（静态消息 + 用户给的参数，无内容回显）；补坏编码测试。

### F6（p2）文档要说真话

- `docs/HANDOFF-SUPERVISOR.md` 第 131 行**恢复原文**（`drawing check` 的命令不许出现 URL scheme，写 `host:port`）。
- 新增 **G-37** 由督导入册，不在本任务写：`drawing_checks._portable` 的盘符正则缺左边界，含 `scheme://` 的合法命令会被判 `E_CMD_NOT_PORTABLE`；rev15 在 T01 范畴修。
- 其余 8 份文档恢复后的陈述一律不动（R3 已核）。若发现还有"为了过扫描而改事实"的句子，停下 `propose`。

### F7（p3）收据数字按实测

冻结分类计数改为实测值（现在 `E_PORT_SECRET 18 / E_PORT_PATH 16 / E_PORT_HOSTNAME 3`，总 37、文件 13）；§5 的逐条豁免表里每条的命中数也按实测更新。§R4 追加，不覆盖 §R3。

## 2. 授权文件（只有这些）

`src/codist/dsh_bridge.py`（**只动 `credential_state` 及其私有辅助**，既有签名/投递路径不变）、`src/codist/portability.py`、`src/codist/doctor.py`、`docs/HANDOFF-SUPERVISOR.md`（仅第 131 行）、`tests/test_portability.py`、`tests/test_doctor.py`、`dispatch/DRW-0002/T06/receipt.md`（追加 §R4）；`docs/PORTABILITY-EXEMPTIONS.json` 只有在冻结命中数变化时才许续改，并在收据里说明原因。

**禁止**：`src/codist/drawing_checks.py`、`drawings/**`、`prd/**`、`ledger/**`、`reqdiscuss/**`、别的任务的模块与测试、共享夹具。

## 3. 复跑与收据

必须重跑并写进 §R4：全量 `unittest discover`、C-01…C-06、`doctor`、`portability --all`，以及本轮每一条反例（F1 两条、F2 两条、F3 四条、F4 两条、F5 一条）+ 上一轮 6 条不许回退。`scope_drift` 自审按 R3 的配方重跑（基线 `39eb451`），把"授权但声明不到"的条目单独列。

最后一行仍写 `T06 回执结束。`；§R4 结尾写 `R4 完成` 或停下报缺。
