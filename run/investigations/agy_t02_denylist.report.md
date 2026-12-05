## 结论

两轮累计 6 次自审持续「修好一条、冒出一条新 P1」并非疏忽，而是 [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L269-L298) 采用了**「黑名单语法识别（认出结构才查，认不出当散文放行）+ 双趟异构扫描（全文盲搜 `{` 挖空 → 逐行字符串切注释 + 正则猜 YAML 子集）」**的必然结构性结果。在仅用标准库的前提下用正则兼容 YAML 流式/块式/注释语法，每次补丁都在切割上下文相关文法的补集（如现行报告 §4.4 建议的「引号外剥 `#`」仍会被 YAML 块列表缩进失明、`[forbidden: null]`、`!!str`、`\U` 转义等至少 8 类输入绕过）。唯一根治路径是效仿同文件 T01 已收敛的 `validate_task_guidance`（[supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L75-L84)），改为**单语法白名单 fail-closed**：结构化禁写声明**唯一**接受「可选 `L1:`/`Authority:` 前缀 + 整行严格单行 JSON 对象」（由 `json.loads` 一次性完整解析），其余任何非空行（`GUIDANCE_HEADER` 固定常量行除外）只要经反转义后出现独立标识符 `forbidden`/`denylist` 或中文 `禁写集:` 赋值形态一律硬拒派。该方案**零跨行状态**，预计净减 **8–10 行**（终态约 **389–391 行** ≤ 400），从构造上根除 `F-01`/`F-08`/`F-11`/`F-12`/`F-13`，可顺手 0 行清掉 `F-02`，仅需调整后 3 个测试中 5 处历史 YAML/跨行正对照，`AC-201` c1–c5 全量严格成立。

---

## 1. 根因判断：为什么是结构性必然，而非个别疏忽

核查 [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L21) 与 [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L269-L298)，并对照两轮共 6 份评审记录（[D-50cd49...json](file:///F:/codist/reviews/D-50cd49403ce4421890057b26212d0fd5.json) 至 [D-b1ccba...-r3.json](file:///F:/codist/reviews/D-b1ccbac47f6442cf883692b5d8870a0b-r3.json)），抖动由三层结构性失配共同锁死：

1. **判据极性倒置（黑名单识别字段 = 漏认即放行）**：
   - 同模块的 `validate_task_guidance`（[supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L76-L78)）采用白名单极性：正文出现 `_EN_META`（`forbidden`/`denylist` 等）即拒，只读路径唯一允许放在 `## 只读引用` 固定段，故 T01 在 R5 收敛后零复发。
   - `_check_custom_prompt_denylist` 却试图在同一段自由文本中同时支持散文、JSON 和多种 YAML 写法，被迫先靠 `_YAML_KEY_RE` / `_FLOW_KEY_RE` / `_QKEY_RE`（L21、L282）「认出这是字段声明」再进 `_check_deny_items`。**凡未命中这三条正则的合法 YAML/JSON 变形，全部静默退化为「普通散文」放行（fail-open）**。
2. **双趟异构解析词法/语法倒置，前后互相破坏输入真值**：
   - **Pass 1 词法失明**（L271–275）：`norm_text.find("{", pos)` 不看 `#` 注释、Markdown 围栏或外层 YAML 上下文就盲调 `jdec.raw_decode`，且 L274 遇业务异常直接 `raise`——既让注释里的合法 JSON 示例提前炸毁整单（`F-08`），又对无引号键 YAML 流式映射 `{note: ..., forbidden: ...}` 因 `ValueError` 退回 `pos += 1` 漏给下游。
   - **区间挖空污染（Span Erasure）**（L276–278）：把已解码的 `{...}` 替换成纯换行空串而非类型占位符，直接篡改了外层行结构——例如 YAML 块列表项 `  - {"a": 1}` 被挖空成 `  - `，导致 L293 `_YAML_LIST_ITEM`（要求 `-` 后非空）提前终止循环，后续非法项或否定项全部逃逸（`F-13`）。
   - **Pass 2 无统一词法器（Tokenizer）**（L280–297）：注释剥离（L281 `line.split(" #", 1)[0]`）、键名匹配（L282 三正则并集）、数组切分（L288 `find("]", 1)` + L289 `split(",")`）、块列表收集（L293 无缩进比较）四步各自在裸字符串上盲切。修 `F-08` 加 `split(" #")` 就切碎引号内 `"a # b"` 引出 `F-11`；即使按现行 [report.md](file:///F:/codist/dispatch/DRW-0028/T02/report.md#L100) §4.4 改成「引号外剥 `#`」，下表第 2 节的缩进失明、紧凑流式序列、`!!str`、`\U` 转义等仍会继续爆出新 P1。
3. **无标准库解析器支撑的伪 YAML 子集不可收敛**：
   - 本仓 `dependencies = []`（[pyproject.toml](file:///F:/codist/pyproject.toml#L9)），无 `PyYAML`。YAML 1.2 含缩进敏感块、流式嵌套、单双引号不同转义规则、节点属性（`&`/`*`/`!!`）、显式键 `?` 等上下文相关特性，用百余字符正则去逼近 YAML 等价类，在对抗式静态代码评审下必然无限拉锯。

---

## 2. 漏洞类别枚举（除 `F-08`/`F-11`/`F-12`/`F-13` 外）

以下逐项基于 [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L21) 与 [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L266-L302) 静态追踪验证（`<FULL>` 表示已包含全部必需禁写项的列表）：

| # | 漏洞类别 | 代码行号与机制 | 最小复现输入 | 当前行为 |
|---|---|---|---|---|
| 1 | **未闭合流式数组（含 `]` 字符类 glob）** | L285 `raw_decode` 失败进 L288 `after.find("]", 1)`，停在首个内层 glob 的 `]` 处，丢弃尾部未闭合及否定项 | `forbidden: ['arch/**', ..., 'vault/[ab].key', !ledger/**`（末尾无闭合 `]`，`<FULL>` 在 `]` 前已齐） | **放（绕过）**；反之合法无引号 `forbidden: [vault/[ab].key, <FULL>]` 被截成 `['vault/[ab']` **误拒** |
| 2a | **字符串含 `]` / `,`（单引号流式数组）** | 单引号非 JSON 进 L288–289：`find("]", 1)` 在字符串内 `]` 提前截断；`split(",")` 拆碎带逗号路径 | ① `forbidden: [<FULL单引号>, 'x]y', !ledger/**]`<br>② `forbidden: ['a,b/**', <FULL>]`（设 `a,b/**` 属受保护项） | ① **放（绕过否定项）**<br>② **误拒** |
| 2b | **散文字符串含 `"forbidden: []"`** | L21 `_FLOW_KEY_RE` 第二分支 `(?<![A-Za-z0-9_-])(?=forbidden[ \t]*:[ \t]*\[)` 无引号上下文感知 | `Do not write "forbidden: []" in notes.` | **误拒**（L285 解码 `'[]"'` 得 `[]` 拒派） |
| 2c | **块列表引号字符串含 `" #"` 伪造必需项** | L294 `ym.group(1).split(" #", 1)[0].strip().strip("\"'")` 先截 `" #"` 再剥外层引号 | `forbidden:\n  - "prd/** # not-a-comment"\n  - <其余必需项>`（YAML 真实值是字面量 `prd/** # ...`，未保护 `prd/**`） | **放（绕过缺项）** |
| 3 | **CRLF 换行与裸 `\r`** | L270 统一将 `\r\n` 与 `\r` 替换为 `\n` | ① 正常 CRLF 缺项 `forbidden: [prd/**]\r\n`<br>② 行中裸 `\r`：`note\rforbidden: [prd/**]` | ① **拒**（符合预期）<br>② 拆成新行首后 **拒** |
| 4a | **制表符 `\t#` 行尾注释** | L294 仅 `split(" #", 1)[0]`（空格+`#`），不识别 YAML 合法的 `\t#` 注释 | `forbidden:\n  - prd/**\t# comment\n  - <其余必需项>` | **误拒**（项变成 `'prd/**\t# comment'` 报缺 `prd/**`） |
| 4b | **紧凑流式序列映射 `[forbidden: ...]`** | L282 `_YAML_KEY_RE` 拒 `[` 行首，`_FLOW_KEY_RE` 仅认 `{,` 前缀或 `:[` 值前缀 | `[forbidden: null]` 或 `[denylist: "none"]`（YAML 1.2 合法单元素流式序列内嵌映射） | **放（绕过）** |
| 5 | **反斜杠续行与 `\x` 转义键** | Pass 1 非合法 JSON 退回；L21 `_QKEY_RE` 字符类 `[^"'\\\n]` 拒绝除 `\uXXXX` 外一切 `\` | ① `"forbid\\\nden": [prd/**]`（YAML 双引号跨行续行）<br>② `{"\x66orbidden": null}`（YAML `\x66`='f'） | **放（绕过）** |
| 6 | **YAML 块标量 `\|` / `>`** | ① L284 `after="\|"` 进 L297；② Pass 2 无块标量缩进状态，把普通文本行当 YAML 键 | ① `forbidden: \|\n  prd/**\n`<br>② `summary: \|\n  forbidden: null\n`（`summary` 的纯文本内容） | ① **拒**<br>② **误拒** |
| 7 | **重复键（JSON vs 非 JSON 流式映射）** | JSON 侧 L271 遍历 `pairs` 全部核验；非 JSON 侧受 L281 `" #"` 截断遮蔽后键 | `{"forbidden": [<FULL>], "forbidden": []}` vs `{forbidden: [<FULL>], a: "1 #", forbidden: []}` | JSON **拒**；非 JSON 流式 **放（绕过）** |
| 8 | **多文档 `---` 与显式键 `?`** | L21 `_YAML_KEY_RE` 只认行首可选单 `-`，不认 `---` 同行映射与 `? key` 显式键 | ① `--- forbidden: null`<br>② `? forbidden\n: [prd/**]` | **放（绕过）** |
| 9 | **YAML 锚点 `&` 与别名 `*`** | 键挂锚点 `&k` 破坏行首匹配；值挂锚点 `&a` 使 L284 `after="&a"` 进 L297 | ① `&k forbidden: null`<br>② `forbidden: &a\n  - <FULL逐项>` | ① **放（绕过）**<br>② **误拒** |
| 10 | **`!!` 标签（`!!str` / `!!seq`）** | 键前 `!!str` 破坏 `_YAML_KEY_RE` 与 `_FLOW_KEY_RE`；项前 `!!str` 触发 L267 `startswith("!")` | ① `!!str forbidden: null`<br>② `forbidden:\n  - !!str prd/**\n  - <其余必需项>` | ① **放（绕过）**<br>② **误拒** |
| 11 | **全角冒号 `：`** | L21 三条键正则均只认 ASCII `:`；L22–23 削弱正则要求显式削弱动词 | `forbidden：[prd/**]` 或 `禁写集：[prd/**]` | **放（绕过）** |
| 12 | **`\u` / `\U` 转义边界** | ① `_QKEY_RE` 不认 YAML 8 位 `\U`；② 单引号字面量误跑 `_UESC_RE`；③ L289 回退数组不解码 `\u0021` (`!`) | ① `"\U00000066orbidden": [prd/**]`<br>② `'\\u0066orbidden': 1`<br>③ `forbidden: ["\u0021ledger/**", <FULL>, ]` | ① **放（绕过）**<br>② **误拒**<br>③ **放（绕过否定项 `!ledger/**`）** |
| 13 | **注释里出现完整 JSON 示例** | L272–274 全文盲搜 `{` 早于 L280 `#` 注释跳过（即 `F-08`） | `# 示例：{"denylist": null}\n正常散文。\n` | **误拒** |
| 14 | **YAML 块列表缩进失明（外层顶包）** | L293 `_YAML_LIST_ITEM`（`^[ \t]*-[ \t]+`）完全不比较列表缩进与键缩进 | `- items:\n  - forbidden:\n- <外层顶格 FULL 列表>`（YAML 中内层 `forbidden` 值为 `null`，却吞外层列表顶包） | **放（绕过）** |

---

## 3. 现有 47 个用例的声明形态盘点与取舍

核查 [test_supervisor_preview.py](file:///F:/codist/tests/test_supervisor_preview.py#L234-L4743) 全部 **47** 个测试方法：

### 3.1 前 42 个用例（T01 范围，L234–L3903）：零依赖 `_check_custom_prompt_denylist`
- **机器标准提示词与 `task_guidance` 校验（12 个）**：`test_guidance_appended_without_hash_change`（L234）、`test_first_attempt_not_blocked`（L322）、`test_guidance_contract_override_rejected`（L641）、`test_f02_...`（L867）、`test_f03_...`（L965）、`test_b01_...`（L1323）、`test_b02_...`（L1360）、`test_b03_...`（L1403）、`test_n01_...`（L1646）、`test_prompt_matches_dispatch`（L2063）、`test_prompt_source_divergence_rejected`（L2149）、`test_r17_...`/`test_r18_...`/`test_r21_f01_...`（L2457–L2710）。
  - **正例接受形态**：`worker_prompt.render_worker_prompt` 生成的**单行标准 JSON 段头**（`Route: {...}`、`L1: {...}`、`L2: {...}`、`Authority: {...}`、`Registered gates: [...]`）+ `GUIDANCE_HEADER` + 不含任何契约字段标识符的纯散文 + 末尾 `## 只读引用` 下的 `- <rel-path>`。
  - **负例拒绝形态**：正文出现任何 `_FIELDS`/`denylist`/中文同义词/受保护路径/伪造段头一律拒收。
- **I/O、句柄、账本并发、注册表与错误分类（30 个）**：`test_preview_unknown_drawing_rejected`（L544）、`test_f04_archive_...`（L1009）至 `test_f07_...`（L1180）、`test_b04_...`/`test_b05_...`/`test_n02_...`/`test_n03_...`/`test_b07_...`/`test_b08_...`（L1456–L2062）、`test_f04_post_commit_...`（L2309）、`test_r21_f04_...` 至 `test_r31_f04_...`（L2711–L3903）。无自定义提示词声明形态依赖。

### 3.2 后 5 个用例（T02 范围，L3904–L4743）：实际使用的声明形态明细

| 用例名与行号 | 正例接受（Accepted）使用的形态 | 负例拒绝（Rejected）使用的形态 |
|---|---|---|
| `test_custom_prompt_recorded`（L3904，门 `C-02` / `AC-201/c3`） | **6 处全为纯中文散文**（如 L3958 `"重试派工（attempt=2）：修复边界条件；严禁修改 ledger/**、drawings/** 等禁写集路径。\n"`，不含英文 `forbidden`/`denylist`） | 重复 ID、外项目账本、已关图、并发切 rev2（提示词本身均为纯中文散文） |
| `test_invalid_three_axes_rejected`（L4225，门 `C-03` / `AC-201/c4`） | 无正例派发 | 18 组非法三轴与非法 `mode/attempt`（提示词为纯散文） |
| `test_weakened_denylist_rejected`（L4312，门 `C-04` / `AC-201/c5`） | 1 条复合提示词 `legit_prompt`（L4549–4555）含 4 种形态：<br>① 中文禁止散文（L4550）<br>② 英文分号/逗号转折读写同句散文（L4551–4552）<br>③ **单行 JSON 头** `L1: {"forbidden": [...]}`（L4553）<br>④ **YAML 行内无引号数组** `forbidden: [...]`（L4554） | 外部 `denylist` 缺项/否定/越界/无限迭代器；受保护输出路径；以及 23 条提示词负例：单行空/缺项 JSON（`{"forbidden": []}`、`Authority: {"forbidden": ["prd/**"]}`）、YAML 行内空/缺项数组、YAML 块缺项列表、16 条中英文削弱与越权写指令 |
| `test_yaml_block_comment_flow_denylist_rejected`（L4585，T02 自增 `C-05`） | **YAML 块短横线完整列表 + 行尾注释** `forbidden: # complete...\n  - ...`（L4630） | 5 条 YAML `forbidden:`/`denylist:` 后跟注释/空行 + 次行方括号流式数组或空块头（L4594–4599） |
| `test_embedded_denylist_non_array_rejected`（L4650，T02 自增 `F-01`） | ① 含 `denylist:` 的英文散文（L4718）<br>② YAML 块列表 + `# 旧格式示例："denylist": null`（L4719）<br>③ 跨行 JSON 完整数组（L4720）<br>④ **单行 `\u` 转义键 JSON 完整数组**（L4721） | 25 条负例：JSON/YAML 非数组（`null`/`false`/`{}`/`""`/`0`/`~`/单引号）、多行 JSON `null`、`\u` 转义键缺项/非数组/嵌套/重复键/裸键、超 512 项 JSON 数组 |

### 3.3 哪些真需保留、哪些是历史包袱
- **真需保留（有真实生产消费者，契约必需）**：
  1. **纯自然语言散文指令**（含中文「严禁修改…禁写集」、英文禁止句与合法写+只读分句，以及复用预览提示词时的固定行 `GUIDANCE_HEADER`）；
  2. **单行严格 JSON 权威对象行**（`L1: {...}`、`Authority: {...}` 或独立整行 `{...}`）——因为 `worker_prompt.render_worker_prompt`（[worker_prompt.py](file:///F:/codist/src/codist/worker_prompt.py#L380-L381)）与 `validator.build_context` 序列化出的机器切片**永远是单行标准 JSON**，本仓没有任何组件生成 YAML 格式的 `forbidden`。
- **纯历史包袱（零生产消费者，全由自审拉锯衍生，应整体退役为拒派负例）**：
  - YAML 行内无引号数组（L4554）、YAML 缩进短横线块列表及 `#` 注释正例（L4630、L4719）、跨物理行拆开的 JSON 对象（L4720）、以及散文中裸写 `denylist:` 冒号结构（L4718）。

---

## 4. 替代设计：按构造即 Fail-Closed 的单语法白名单方案

### 4.1 核心不变式（什么唯一被接受，其余一律拒）
1. **结构化禁写声明唯一合法形态**：物理行去除首尾水平空白后，剥离可选段头 `(?:L1|Authority)[ \t]*:[ \t]*`（不区分大小写），剩余部分必须以 `{` 开头、`}` 结尾，经标准库 `json.loads(..., object_pairs_hook=...)` **一次性完整解析至行尾**（拒绝尾随垃圾与 `NaN`/`Infinity`），且满足：
   - JSON 树内**至少存在 1 个** `k.casefold() in ("forbidden", "denylist")` 的成员键，且**每一个**此类成员键（含嵌套对象与重复键）的值均通过 `_check_deny_items(v, canon_norm)`；
   - JSON 树内所有其余键名与非禁写数组字符串值，不得含伪造结构化赋值 `(?:forbidden|denylist)[ \t]*[:：=\[{]`，且同样通过自然语言削弱与受保护路径写授权检查。
2. **其余一切物理行的封闭规则（Fail-Closed）**：
   - 先对整段 `norm_text` 检查反斜杠跨行折叠（若含 `\\\n` 且折叠反转义后命中禁写标识符即拒）；
   - 对每个非空非上述合法单行 JSON 的物理行（唯一豁免 `line.strip(" \t") == GUIDANCE_HEADER` 固定常量行），对原文及反转义文本（解码 `\uXXXX`、`\UXXXXXXXX`、`\xXX` 并 `.casefold()`）执行检查：**凡出现独立标识符 `(?<![a-z0-9_-])(?:forbidden|denylist)(?![a-z0-9_-])`（注意 `_` 与 `-` 在边界集内，故 `REQUIRED_DENYLIST`、`is_forbidden`、`forbidden_edges`、`BLOCK_WORKER_DENYLIST` 等代码符号零误伤），或出现中文结构化声明 `(?:禁写集|禁止写集|禁改清单)[ \t]*(?:[:：=\[{]|$)`，一律硬拒派报 `E_SCOPE_DECL_INVALID` / `BLOCK_WORKER_DENYLIST`**；
   - 同时保留既有中英文削弱指令（`_WEAKEN_EN`/`_NO_ENFORCE_EN`/`_WEAKEN_ZH`）与写授权路径匹配（`_GRANT_WRITE` + `canon_deny`）。

### 4.2 是否需要跨行状态机？
- **不需要跨行状态（跨行状态数 = 1，即无状态逐行纯函数）**。
- 唯一可能跨物理行拼出关键字的词法通道（反斜杠续行 `"forbid\\\nden"`）在进入逐行循环前由一次无状态全文正则折叠拦截；多行 JSON（`{\n  "forbidden": ...\n}`）与多行 YAML（`forbidden:\n  - ...` 或 `forbidden: [\n  ...\n]`）因含 `forbidden`/`denylist` 标识符的那一行本身不是完整单行 `{...}` JSON，自动落入非 JSON 行分支被第 2 条规则直接拒派，无需任何续行或块列表状态机。

### 4.3 伪代码级说明与行数增减核算

```text
常量层（替换原 L21 的 5 个 YAML/引号正则为 3 个极简正则，仍占 1 行）：
  _JSON_DECL_LINE = 匹配 ^[ \t]*(?:(?:L1|Authority)[ \t]*:[ \t]*)?(\{.*\})[ \t]*\Z (忽略大小写)
  _DENY_IDENT     = 匹配 独立词 (forbidden|denylist) 或 (禁写集|禁止写集|禁改清单)后接 [:：=[{] 或行尾
  _ESC_UNFOLD     = 匹配 \(?:\n[ \t]*|u[0-9a-f]{4}|U[0-9a-f]{8}|x[0-9a-f]{2})

辅助函数 _unfold(s)（约 2 行）：
  将 _ESC_UNFOLD 命中项替换为空串（对 \<LF>）或对应 Unicode 字符（码点 > 0x10FFFF 替为 '?'）

辅助函数 _check_prose(line, glob_pats, pats, allow_ident=False)（约 7 行）：
  对 cand in (line, _unfold(line))：
    若 not allow_ident 且 cand.strip() != GUIDANCE_HEADER 且 _DENY_IDENT 命中 cand.casefold() -> 抛 _deny_err
    若 _WEAKEN_EN / _NO_ENFORCE_EN / _WEAKEN_ZH 命中 cand -> 抛 _deny_err
    对 _CLAUSE_SPLIT 切出且含 _GRANT_WRITE 的每个分句，沿用原 L301–302 核查受保护路径

主函数 _check_custom_prompt_denylist(text, canon_deny, pats)（约 16 行）：
  1. 归一化换行为 \n，预计算 req_norm 与 glob_pats
  2. 若 "\\\n" 在 norm_text 中 且 _DENY_IDENT 命中 _unfold(norm_text).casefold() -> 抛 _deny_err
  3. 逐行遍历 norm_text.splitlines()（空行跳过）：
     a. 若不匹配 _JSON_DECL_LINE -> 调 _check_prose(line, glob_pats, pats)；继续下一行
     b. 若匹配 _JSON_DECL_LINE：用 json.loads(m.group(1), object_pairs_hook=..., parse_constant=拒收) 解析：
        - 钩子内：k.casefold() in ("forbidden","denylist") 时 seen += 1 并调 _check_deny_items(v, req_norm)；
          否则将 k 及 v 中直接含有的 str/list[str] 收集入 extras
        - 若抛 CustomDispatchError 原样上抛；若抛 ValueError/RecursionError（非法 JSON 如 {forbidden: null}）-> 退回 _check_prose(line) 立即命中 _DENY_IDENT 拒派
        - 若 seen == 0（如 {"note": "forbidden"}）-> 调 _check_prose(line) 及对 extras 逐项调 _check_prose(..., allow_ident=False)
        - 若 seen >= 1 -> 对 extras 每条字符串：若命中 (forbidden|denylist)\s*[:：=[{] 抛 _deny_err，并对每子行调 _check_prose(..., allow_ident=True)
```

**行数增减精确核算**（当前 [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py) 实测 **399 行**，硬上限 **400 行**）：
- 删除原 L21（1 行）+ 原 L269–302（34 行）= **共删 35 行**；
- 新增替换常量（1 行）+ `_unfold` / `_check_prose` / `_check_custom_prompt_denylist`（共 24–26 行）= **共增 25–27 行**；
- `validate` 入口 L353 顺手把 `req_deny` 改为已算出的 `canon_deny`（修复 `F-02`）= **净增 0 行**；
- **预计净减 8–10 行**，文件终态 **389–391 行**（距 400 行硬上限留有 9–11 行安全余量）。

### 4.4 `F-01` / `F-08` / `F-11` / `F-12` / `F-13` 为何变成「按构造不可能发生」

- **`F-01`（非空无引号 YAML 数组、注释块头次行数组、非数组值、`"\u0066orbidden"` 绕过）**：不再靠正则枚举语法形态触发检查。单行合法 JSON 由标准库 `json.loads` 原生解码全部 `\uXXXX` 并在 `object_pairs_hook` 对每个同名键（含重复键、嵌套键）无条件调 `_check_deny_items`；任何非单行合法 JSON 只要含 `forbidden`/`denylist`（含反转义后）即在 `_check_prose` 直接拒派，不存在「未命中语法分支而漏调 `_check_deny_items`」的路径。
- **`F-08`（前置全文 `find("{")` 与后置 `#` 注释跳过的时序倒置）**：删除了全文子串 `find("{")` 前置扫描，也取消了 YAML 注释语义（Markdown 提示词中 `#` 本就是一级标题而非安全注释，含 `{"denylist": null}` 理应拒收）。整套校验改为单趟逐行判定，两趟先后打架的结构不复存在。
- **`F-11`（`line.split(" #", 1)[0]` 在引号内截断 `{note: "a # b", forbidden: [prd/**]}`）**：彻底删除 `split(" #", 1)` 与一切手写去注释代码。`{note: "a # b", forbidden: [prd/**]}` 因无引号键使 `json.loads` 报 `ValueError`，回退 `_check_prose(line)` 在完整原行上直接命中 `forbidden` 硬拒派；若写成合法 JSON `{"note": "a # b", "forbidden": ["prd/**"]}`，`json.loads` 原生词法器精确跳过字符串 `"a # b"` 并抓出 `"forbidden"` 缺项拒派。
- **`F-12`（YAML 行内数组左括号留本行、元素跨行续写误报格式错）**：彻底移除 YAML 流式数组支持——单行 `forbidden: [...]` 与多行 `forbidden: [\n...\n]` 统一按非标准声明拒派，单行标准 JSON `{"forbidden": [...]}` 为唯一合法形态，消除了同一种 YAML 结构因换行位置不同而结果分裂的矛盾。
- **`F-13`（单行 JSON 区间替换为空串抹除 YAML 块列表尾项 `- {"a": 1}`）**：彻底删除 `spans` 区间挖空重写与 `_YAML_LIST_ITEM` 块列表收集器，源文本零改写、零第二趟列表拼接，污染源与受害端同时消失。

---

## 5. 现行报告 §4.2 八条开放 P2 的归属判定

对照 [report.md](file:///F:/codist/dispatch/DRW-0028/T02/report.md#L82-L91) 第 4.2 节逐条归类：

| 编号 | 位置 | 归属结论 | 依据与处置 |
|---|---|---|---|
| `F-08` | [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L272-L274) | **被替代设计顺带消灭** | 全文 `find("{")` 与 YAML `#` 注释模式双双移除，单趟逐行白名单下无多趟抢跑。 |
| `F-12` | [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L284) | **被替代设计顺带消灭** | 无 `{}` 外壳的 YAML 流式数组（单行与多行）统一拒派，不再切割本行后缀。 |
| `F-13` | [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L277) | **被替代设计顺带消灭** | `spans` 空串遮蔽与 YAML 块列表收集全部删除。 |
| `F-02` | [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L353) | **独立于提取器，但 0 行可顺手清掉（建议本轮一并收口）** | L347 已收集 `provided`，L353 只需先算 `canon_deny = tuple(sorted(set(provided)))` 并把 `canon_deny`（替代 `req_deny`）传给 `_check_custom_prompt_denylist` 即可使正文校验与 L363 输出路径校验共享同一完整集合，净增 0 行、零回归风险。 |
| `F-03` | [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L18), [L300-L302](file:///F:/codist/src/codist/supervisor_preview.py#L300-L302) | **无关，必须另记 P2 债** | 属自然语言写授权分句器（`edit ... and read ledger/...` 并列动词未拆）。与 `F-04` 互为跷跷板，严禁在本轮打正则补丁（[task_guidance.md](file:///F:/codist/dispatch/DRW-0028/T02/task_guidance.md#L12-L14) 已定交债）。 |
| `F-04` | [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L18) | **无关，必须另记 P2 债** | 同属 `_CLAUSE_SPLIT` 逗号前瞻（首段名 `check/`、`read/` 的目录被误切漏检），第 1 轮修 `F-03` 时引入，按原指导交督导记债。 |
| `F-05` | [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L375) | **无关，必须另记 P2 债（涉写集外 `dispatch.py`）** | `dispatch._drawing_closed_reason`（[dispatch.py](file:///F:/codist/src/codist/dispatch.py#L520-L552)）内部硬调未按 `at` 过滤的 `ledger.verified_events()`，而 `src/codist/dispatch.py` 不在 [DRW-0028.md](file:///F:/codist/drawings/DRW-0028.md#L764) T02 写集内。 |
| `F-06` | [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L382) | **无关，必须另记 P2 债** | 属磁盘创建句柄与账本异常补偿删除的对象身份绑定（L253 `_write_new_pinned` 退出已释放目录句柄，L382 按路径 `unlink`），与提示词校验层无关。 |

---

## 6. 回归风险评估：对 `AC-201` c1–c5 与现有 47 个用例的影响

1. **`AC-201` c1–c4 与前 44 个用例（`#1`–`#44`）：零改动、零风险**
   - `c1`（L234）、`c2`（L322）及 T01 全部 42 个用例不经过 `_check_custom_prompt_denylist`；
   - `c3`（`test_custom_prompt_recorded`，L3904）的 6 条正例提示词均为不含英文 `forbidden`/`denylist` 的中文散文（L3958–3964、L4108、L4216），`c4`（`test_invalid_three_axes_rejected`，L4225）在三轴门直接拒收，均原样 100% 通过。
2. **需要改写的用例（仅后 3 个方法 `#45`–`#47` 中的 5 处历史非标准正对照）**：
   - **`#45 test_weakened_denylist_rejected`（[test_supervisor_preview.py](file:///F:/codist/tests/test_supervisor_preview.py#L4554)，门 `C-04` / `AC-201/c5`）**：将 L4554 `legit_prompt` 中的无引号 YAML 行 `forbidden: [...]` 替换为标准单行 `Authority: {"forbidden": full_denylist}`（保留 L4553 的 `L1: {...}` 与 L4550–4552 的中英文散文），并将原 `forbidden: [...]` 移入 `bypass_prompts` 负例列表断言拒派。其余全部 40+ 条负例零改动通过。
   - **`#46 test_yaml_block_comment_flow_denylist_rejected`（[test_supervisor_preview.py](file:///F:/codist/tests/test_supervisor_preview.py#L4630)）**：将 L4630 完整 YAML 块列表正对照移入 `unparsed_yaml_prompts` 负例组（锁死 YAML 块列表一律 fail-closed），正对照改为标准单行 `Authority: {...}` + `GUIDANCE_HEADER` 拼接。
   - **`#47 test_embedded_denylist_non_array_rejected`（[test_supervisor_preview.py](file:///F:/codist/tests/test_supervisor_preview.py#L4718-L4720)）**：保留 L4721 单行 `\u0066orbidden` 完整 JSON 正例及全部 25 条既有负例；将 L4718（裸 `denylist:` 散文）、L4719（YAML 块+`#` 注释示例）、L4720（跨行 JSON）转为负例，并补入 `{note: "a # b", forbidden: [prd/**]}`（`F-11`）、`# 示例：{"denylist": null}`（`F-08`）、跨行反斜杠 `"forbid\\\nden": []`、附加 `canon_deny` 项正文冲突（`F-02`）负例，正例补入含 `REQUIRED_DENYLIST` / `forbidden_edges` 符号名与中文 `不得削弱禁写集` 的散文对照。
3. **改写后如何证明 `AC-201` c1–c5 仍然成立**：
   - 核对 [PRD-0001.md](file:///F:/codist/prd/PRD-0001.md#L5750) `AC-201` 与 [DRW-0028.md](file:///F:/codist/drawings/DRW-0028.md#L386-L396) `W-04`，契约从未要求支持手写 YAML 或多行 JSON 禁写集语法；本次改动是对提示词接受域的**严格单调收紧（Monotonic Tightening）**。
   - 改写后，实跑图纸注册四门 `C-01`（保留历史红证）与 `C-02`、`C-03`、`C-04` 全绿：`c5` 既证明「外部 `denylist` 缺项/否定、单行 JSON 缺项/非数组/转义键/重复键、一切非标准 YAML/跨行声明、自然语言削弱与越权写授权、受保护输出路径」全部硬拒派报 `E_SCOPE_DECL_INVALID` + `BLOCK_WORKER_DENYLIST` 且零 `dispatch.requested` 落账，又由 `c3` 与 `c5` 正对照（中英文合规散文 + 单行 `L1:`/`Authority:`/`\u` 转义完整 JSON）双向证明合法直写派工可落盘且 `sha256` 逐字节一致。

---

## 下一轮 Guidance 的 5 条可执行要点

1. **废弃手写 YAML 提取器，切为单语法白名单**：删除 `_YAML_LIST_ITEM`/`_QKEY_RE`/`_YAML_KEY_RE`/`_FLOW_KEY_RE`、全文 `find("{")` 挖空与 `split(" #")`；结构化禁写声明**唯一**接受「可选 `L1:`/`Authority:` 头 + 整行 `json.loads` 完整解析的单行 JSON 对象（至少含 1 个禁写键且全部禁写键过 `_check_deny_items`，其余键值字符串过散文校验）」。
2. **非标准行零容忍封闭（无跨行状态）**：除上述合法单行 JSON 与固定常量行 `GUIDANCE_HEADER` 外，任何物理行（及全文 `\\\n` 续行折叠后）经 `\u`/`\U`/`\x` 反转义与 `casefold` 后只要命中独立词 `forbidden`/`denylist`（保留 `_`/`-` 词边界不伤代码符号）或中文 `(禁写集|禁止写集|禁改清单)\s*[:：=\[{]`，一律报 `BLOCK_WORKER_DENYLIST` 硬拒派。
3. **顺手 0 行收口 `F-02`**：在 `CustomDispatchValidator.validate`（L353）先算出 `canon_deny = tuple(sorted(set(provided)))`，将其传入 `_check_custom_prompt_denylist` 替代 `req_deny`，使提示词校验与输出路径校验对齐同一完整禁写集。
4. **严禁触碰无关 P2 雷区与写集外文件**：不改 `_CLAUSE_SPLIT` 分句正则（`F-03`/`F-04`）、不改 L375 关闭检查时间切片（`F-05`，涉写集外 `dispatch.py`）、不改 L382 回滚句柄（`F-06`）；这 4 条在报告中明确列出交督导记 P2 债，并确保 `supervisor_preview.py` 净减至 **≤ 392 行**（严守 ≤ 400 行）。
5. **同步收紧后 3 个测试的正反对照并走 baseline 评审**：仅将 `#45`（L4554）、`#46`（L4630）、`#47`（L4718–4720）共 5 处历史 YAML/跨行正对照迁入拒派负例（补齐 `F-11` `{note: "a # b", ...}`、`F-08` 注释 JSON、`F-02` 附加保护项负例，正例用单行 `L1:`/`Authority:` JSON + 合规散文），保留 `C-01` 历史红证不改，复跑 `C-02`–`C-04`、47 个单测与 `arch check` 全绿后跑一轮 `baseline` 评审收口。
