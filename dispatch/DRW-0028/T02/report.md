STATUS: blocked

# DRW-0028/T02 施工报告（Dispatch `D-187e0d166c374a04833e55fd3620d83a` / Run `cff6bac34b1648dc985e223e0fb88629`）

## 1. 结论摘要

- **收尾状态**：**`propose_pending`**（已写入 `run/workers/cff6bac34b1648dc985e223e0fb88629/terminal.json`，发起 **`propose(repair)`**）。
- **代码与测试侧已 100% 完成并全绿**：
  - `src/codist/supervisor_preview.py` 已按 `run/investigations/agy_t02_denylist.report.md` 完成结构性重做（单语法白名单 + 全量 fail-closed + 顺手 0 行收口 `F-02`），实测行数 **`392` 行**（净减 7 行，满足 `≤ 395` 目标与 `≤ 400` 硬上限）。
  - 四条注册门（`C-01` 历史红证原样保留，`C-02`/`C-03`/`C-04` 全绿）、`C-05`、`F01` 回归、`codist.arch check`（`findings=[]`）与 `tests.test_supervisor_preview`（`47/47 OK`）全部通过；受审束 `dispatch/DRW-0028/T02/code-bundle.json` 已生成并经 `code_bundle.verify_bundle` 校验通过。
- **唯一阻塞点（写集外通道探针缺陷，未改越权文件、未绕过环境变量、未伪造评审报告）**：
  - 本轮 `codist.review run`（`baseline`，`--dispatch-id D-187e0d166c374a04833e55fd3620d83a --self-review-round 1`）在 `CODIST_LIVE_PROBE=1` 下连续 4 轮调用（加 1 次只读探测，共 15/15 次探针全部记录于 `run/channel-probes.jsonl`，`2026-11-27T18:17:31Z`–`18:27:10Z`）全部被 `codex` 实时探针阻断：
    1. `src/codist/channel_adapter.py:24` 的探针提示词 `_PROBE_PROMPT = "只回 OK。不要调用工具、不要写文件。"` 与 `channel_adapter.py:223` 追加的 JSON 回执指令冲突；`codex/custom/gpt-6.2-astra` 正常退出（`exit_code=0, session_terminal="succeeded"`），但按双重要求向 `output.json` 写入 `OK\n\n{"request_hash":"...","result":{"message":"OK"}}`。
    2. `channel_adapter.py` 的 `_native_terminal` / `_unwrap_codex_receipt` 对整份 `output.json` 做严格 `json.loads`，因前置 `OK\n\n` 判为 `error="receipt_unverifiable"`，3 次重试耗尽后自动回落至第 2 路 `agy/google/gemini-4-carbon`。
    3. `agy/google/gemini-4-carbon` 执行代码评审时因提示词超过 `_AGY_MAX_PROMPT = 30000` / Windows `_AGY_MAX_CMD_BYTES`（`channel_adapter.py:226`）直接返回 `terminal=rejected error=E_FIELD_OUT_OF_RANGE exit=None`，最终报 `E_FIELD_MISSING: /lenses`。
  - 因 `src/codist/channel_adapter.py` 不在本任务写集内，且严禁取消 `CODIST_LIVE_PROBE` 绕过门禁或伪造评审报告，故未产出 `reviews/D-187e0d166c374a04833e55fd3620d83a.json`，按协议写 `terminal.json(propose_pending)` 并 `propose(repair)` 交督导修复 `channel_adapter.py` 探针后直接对已校验通过的 `code-bundle.json` 补跑 `baseline` 评审。
- **纪律与写集遵守**：仅修改 `src/codist/supervisor_preview.py` 与 `tests/test_supervisor_preview.py`；未改动 `_CLAUSE_SPLIT`、未碰 `supervisor_wake.py`/`worker_prompt.py`/`dispatch.py`/`channel_adapter.py`/图纸/账本/注册表/评审记录；未执行任何 Git 写操作。

---

## 2. 新判据不变式与 5 类历史漏洞「按构造不可能」证明

### 2.1 一句话不变式

> 结构化禁写声明**唯一**接受「可选 `L1:` / `Authority:` 段头 + 整行经标准库 `json.loads` 一次性完整解析且无重复键、无非标准常量（`NaN`/`Infinity`）的单行 JSON 对象」，其中每个 `forbidden`/`denylist` 键（含嵌套与 `\uXXXX` 解码后）的值都必须完整覆盖本次派工实际生效的完整禁写集 `canon_deny`（收口 `F-02`）；**其余一切物理行**（仅豁免精确等于 `GUIDANCE_HEADER` 的常量行）及反斜杠续行折叠块，凡原文或经 `\UXXXXXXXX`/`\uXXXX`/`\xXX`/`\\\n` 反转义并 `casefold()` 后出现独立词 `forbidden`/`denylist`、中文禁改赋值形态、自然语言削弱或受保护路径写授权，一律 **fail-closed 硬拒派**（`E_SCOPE_DECL_INVALID` / `BLOCK_WORKER_DENYLIST`），且无任何跨行状态机或源文本改写。

### 2.2 5 类历史漏洞为何「按构造不可能」

1. **`F-01`（非数组值 / 注释块头接方括号 / `\u` 转义键绕过）**：废弃「正则认出语法形态才校验」的黑名单提取器；单行合法 JSON 由 `json.loads(..., object_pairs_hook=...)` 原生解码全部 `\uXXXX` 并对所有 `forbidden`/`denylist` 键（含嵌套）强制调 `_check_deny_items`（且拒收重复键与非标准常量）；任何非单行合法 JSON 只要含独立词 `forbidden`/`denylist`（含反转义后）直接进入 `_check_prose` 硬拒派，不存在「漏匹配分支而放行」的路径。
2. **`F-08`（前置全文 `find("{")` 与后置 `#` 注释跳过时序倒置）**：彻底删除全文盲搜 `find("{")` 与 YAML `#` 注释语义，改为单趟逐物理行判定；`# 示例：{"denylist": null}` 与 `# 示例：{"forbidden": [...]}` 不匹配 `_JSON_DECL_LINE`，直接落入 `_check_prose` 命中 `_DENY_IDENT` 统一拒派，无两趟抢跑。
3. **`F-11`（`line.split(" #", 1)[0]` 在引号内截断 `{note: "a # b", forbidden: [prd/**]}`）**：彻底删除 `split(" #", 1)` 与所有手写去注释逻辑。`{note: "a # b", forbidden: [prd/**]}` 因非严格 JSON 触发 `ValueError` 回退 `_check_prose(line)` 直接命中 `forbidden` 拒派；合法 JSON `{"note": "a # b", "forbidden": ["prd/**"]}` 由 `json.loads` 原生词法器准确识别字符串字面量 `"a # b"` 并抓出 `"forbidden"` 缺项拒派。
4. **`F-12`（YAML 流式数组左括号留本行、元素跨行续写产生语义分裂）**：彻底移除无 `{}` 外壳的 YAML 流式数组支持，单行 `forbidden: [...]` 与跨行 `forbidden: [\n...\n]` 统一按非标准行拒派，单行标准 JSON 为唯一合法结构化形态。
5. **`F-13`（`spans` 区间挖空重写抹除 YAML 块列表尾项 `- {"a": 1}`）**：彻底删除 `spans` 区间替换与 `_YAML_LIST_ITEM` 块列表收集器，源文本零改写、零跨行状态、零第二趟拼接，污染源与块收集器同时消失。

---

## 3. 测试迁移与新增用例明细（`tests/test_supervisor_preview.py`）

### 3.1 迁移的 5 处历史非标准正对照（全部转为拒派负例）

1. `Preview.test_weakened_denylist_rejected`（原 L4554）：将 `legit_prompt` 中的 YAML 行内无引号数组 `forbidden: [<full_denylist>]` 移入 `bypass_prompts` 断言 `BLOCK_WORKER_DENYLIST` 硬拒派；正对照改为单行 `Authority: {"forbidden": full_denylist}`（保留 `L1: {...}` 与中英文散文）。
2. `Preview.test_yaml_block_comment_flow_denylist_rejected`（原 L4630）：将完整 YAML 块列表 `forbidden: # complete yaml block list\n  - ...` 移入 `unparsed_yaml_prompts`（`case="yaml_block_dash_full_list_rejected"`）断言拒派；正对照改为单行 `Authority: {"forbidden": full_denylist}` + `GUIDANCE_HEADER` + 合规中文散文。
3. `Preview.test_embedded_denylist_non_array_rejected`（原 L4718）：`prose_denylist`（`Reminder about denylist: keep all protected paths untouched.`）迁入 `non_array_prompts`（`case="prose_bare_denylist_colon"`）断言拒派。
4. `Preview.test_embedded_denylist_non_array_rejected`（原 L4719）：`yaml_comment_quoted_example`（YAML 块列表 + `# 旧格式示例："denylist": null`）迁入 `non_array_prompts` 断言拒派。
5. `Preview.test_embedded_denylist_non_array_rejected`（原 L4720）：`json_multiline_complete_array`（跨行 JSON 完整数组）迁入 `non_array_prompts` 断言拒派。

### 3.2 新增负例与保留/新增正例（逐条用例名）

- **`Preview.test_weakened_denylist_rejected`**：
  - 迁入负例：`forbidden: [<full_denylist>]`（行内方括号数组）。
  - 新增 `F-02` 完整禁写集负例：`f02_case="extra_write_grant"`（正文授权修改额外保护项 `src/extra_secret.py`）、`f02_case="extra_omitted_in_json"`（内嵌 `L1:` JSON 漏掉额外保护项 `src/extra_secret.py`）。
- **`Preview.test_yaml_block_comment_flow_denylist_rejected`**：
  - 新增/迁入负例：`yaml_block_dash_full_list_rejected`（完整 YAML 块列表）、`yaml_block_tail_json_object_f13`（块列表尾项 `- {"a": 1}`）。
  - 正例：单行 `Authority:` JSON 段头 + `GUIDANCE_HEADER` + 中文散文。
- **`Preview.test_embedded_denylist_non_array_rejected`**：
  - 新增/迁入负例（均断言 `E_SCOPE_DECL_INVALID` + `BLOCK_WORKER_DENYLIST` + 零落盘 + 零 `dispatch.requested`）：
    - `pseudo_json_quoted_hash_f11`（`{note: "a # b", forbidden: [prd/**]}`）、`json_quoted_hash_weak`（`{"note": "a # b", "forbidden": ["prd/**"]}`）
    - `comment_full_json_example_f08`（`# 示例：{"denylist": null}\n正常散文。\n`）、`comment_full_json_complete_f08`（`# 示例：{"forbidden": <FULL>}`）
    - `prose_bare_denylist_colon`、`yaml_comment_quoted_example`、`json_multiline_complete_array`（跨行 JSON）
    - `yaml_inline_flow_compact`（`[forbidden: null]`）
    - `backslash_continuation_quoted`（`"forbid\\\nden": [prd/**]`）、`backslash_continuation_indented`（`forbid\\\n  den: []`）、`backslash_continuation_json_header`（`L1: {"forbid\\\nden": <FULL>}`）
    - `unicode8_escaped_key`（`"\U00000066orbidden": [prd/**]`）、`hex2_escaped_key`（`{"\x66orbidden": null}`）
    - `fullwidth_colon_en`（`forbidden：[prd/**]`）、`fullwidth_colon_zh`（`禁写集：[prd/**]`）、`standalone_zh_header`（`禁写集\n  - prd/**`）
    - `yaml_anchor_key`（`&k forbidden: null`）、`yaml_double_bang_tag`（`!!str forbidden: null`）、`yaml_doc_marker_key`（`--- forbidden: null`）、`yaml_explicit_key`（`? forbidden\n: [prd/**]`）
    - `json_duplicate_key_both_complete`、`json_duplicate_key_case_variant`、`json_duplicate_key_unicode_complete`（加既有 `json_duplicate_key_unicode_null`）
    - `json_smuggled_string_assignment`、`json_nested_list_weakening`、`json_nan_constant_rejected`、`json_escaping_path_item`
  - 正例对照：
    - `zh_prose_and_code_symbols`（不含英文字段名的中文散文 `不得削弱禁写集` + `REQUIRED_DENYLIST`/`forbidden_edges` 符号名）
    - `json_l1_header_with_unrelated_cont`（单行 `L1:` JSON 段头 + 无关命令行反斜杠续行）
    - `json_unicode_escaped_complete`（保留：单行 4 位 `\u0066orbidden` 转义键完整 JSON）
    - `json_with_extra_canon_denylist`（`F-02` 正对照：完整包含额外保护项 `src/extra_secret.py`）

---

## 4. 四条注册门、`codist.arch check`、全模块回归与实测行数

### 4.1 红步骤证据表（严格六列，供机器核验）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_preview.Preview.test_custom_prompt_recorded | 1 | run/01-C-01.out | 03086e87d2444e24754bcc38f52d186b36420f3e53aa55b61eeb692ac4944d9c |

### 4.2 全部四条注册门汇总（`run/workers/cff6bac34b1648dc985e223e0fb88629/gate-results.json`）

| 门禁 | 意图 | 退出码 | run 目录证据文件名 | SHA-256 | 说明 |
|---|---|---|---|---|---|
| C-01（历史红证） | red | `1` | `01-C-01.out` | `03086e87d2444e24754bcc38f52d186b36420f3e53aa55b61eeb692ac4944d9c` | 历史红证原样保留（字节与 mtime 零修改） |
| C-02 | green | `0` | `02-C-02.out` | `b66b39e6868c311e14868e67a57002b9222fb1fa61ec4be020abc1065da73bc9` | `AC-201/c3` & `EP-03` 通过 |
| C-03 | green | `0` | `03-C-03.out` | `d771823a533115269e04af3cee2993816378e7ee5d9bda0dd2ab04f321d1b6f6` | `AC-201/c4` & `W-03` 通过 |
| C-04 | green | `0` | `04-C-04.out` | `a84b364c3481442d2701d7ed69e76dc95b4ba0bcfe88925f43f964d88836b1eb` | `AC-201/c5` & `W-04` 通过 |

### 4.3 架构检查、新增回归、全模块回归与实测行数

- `codist.arch check arch/ARCH-0001.md --root . --json`：退出码 **`0`**，`findings=[]`（`run/workers/cff6bac34b1648dc985e223e0fb88629/05-arch-check.out`，SHA-256 `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2`）
- `tests.test_supervisor_preview` 全模块回归：退出码 **`0`**，`Ran 47 tests — OK`（`run/workers/cff6bac34b1648dc985e223e0fb88629/06-preview-full.out`，SHA-256 `83daa976ac65788c3d5ae55c30359565b8ba976f539370e2c7427308dcc0f145`）
- `C-05` 回归（历史红证 `07-C-05.red.out` 退出 `1`；本轮绿证 `08-C-05.out` 退出 **`0`**，SHA-256 `9b10db8fdc55c61b23cb584c9c2631b8eec49971588fd115c0e403adf8e213d5`）
- `F-01` & 单语法白名单全量回归（`11-F01-nonarr.out` 退出 **`0`**，SHA-256 `fa4a7ed3c46f50db132b3904b9fa65ecbb384e4d0c72011ed8358c137352a24a`）
- `src/codist/supervisor_preview.py` 实测行数：**`392` 行**（净减 7 行，目标 `≤ 395`，硬上限 `≤ 400`）
- 受审束：`dispatch/DRW-0028/T02/task.diff`（`126,042` 字节，SHA-256 `f65fad3103c2eb886e99d8268411b7eb39587f15e986d9ee1676bdeaa2faea47`）；`dispatch/DRW-0028/T02/code-bundle.json`（`3,862` 字节，SHA-256 `ca8f860ff685ff7686f15c7fba96fc50e7dc78eecc59a97b662f3cef97a55716`，`code_bundle.verify_bundle` 通过）。

---

## 5. 本轮评审状态与阻塞根因

- **目标报告路径**：`reviews/D-187e0d166c374a04833e55fd3620d83a.json`（**未生成 / 未伪造**）
- **计划 `mode`**：`baseline`（`round=1`）
- **计数 / 结论**：尚未产出（评审命令均退出 `1`，报 `E_FIELD_MISSING: /lenses`）
- **可复现根因**：
  - `src/codist/channel_adapter.py:24`（`_PROBE_PROMPT = "只回 OK。不要调用工具、不要写文件。"`）与 `channel_adapter.py:223`（追加 JSON 回执格式要求）并存，导致 `codex/custom/gpt-6.2-astra` 输出 `OK\n\n{"request_hash":"...","result":{"message":"OK"}}`，被整文 `json.loads` 判为 `receipt_unverifiable`（`run/channel-probes.jsonl` 连续 15 次 `verdict="failed"`）。
  - 探针回落至第 2 路 `agy/google/gemini-4-carbon` 后，因代码评审提示词超过 `_AGY_MAX_PROMPT` / Windows 命令行上限（`channel_adapter.py:226`）被拒（`terminal=rejected error=E_FIELD_OUT_OF_RANGE`）。

---

## 6. 开放 P2 逐条清单（交督导落账）

（注：原 8 条开放 P2 中，`F-02` 已在本轮 0 行收口并加测试锁定，`F-08`、`F-12`、`F-13` 已被单语法白名单重构消灭；其余 4 条按任务指导未触碰，逐条列清交督导记债：）

| 编号 | 文件与行 | 一句话现象 |
|---|---|---|
| `F-03` | `src/codist/supervisor_preview.py:18,274-275` | 同一分句里的并列只读动词未拆开（如 `edit ... and read ledger/...`），`read` 后的受保护路径仍误拒派（按任务指导不改 `_CLAUSE_SPLIT`，交督导记债）。 |
| `F-04` | `src/codist/supervisor_preview.py:18` | 逗号分句前瞻用词边界识别 `read`/`check` 等词，会把首段同名的受保护路径切断到右段而漏拒（按任务指导不改 `_CLAUSE_SPLIT`，交督导记债）。 |
| `F-05` | `src/codist/supervisor_preview.py:368` | 锁内图纸引脚已按注入时刻 `locked_at` 过滤，但关闭/重开检查调用 `dispatch._drawing_closed_reason`（写集外 `src/codist/dispatch.py`）仍读未按 `at` 过滤的全账本（R17）。 |
| `F-06` | `src/codist/supervisor_preview.py:375` | 落账失败后的回滚按 `root / rel` 重新解析并 `unlink`，未绑定 `_write_new_pinned` 创建时的目录句柄或文件身份。 |

---

## 7. 阻塞提案：`propose(repair)`

- **提案动作**：`propose(repair)`
- **阻塞对象与规则**：写集外文件 `src/codist/channel_adapter.py:24,223,329`（实时探针提示词与回执解析冲突）导致 `codist.review run` 在 `CODIST_LIVE_PROBE=1` 下无法完成 `baseline` 评审，无法生成 `reviews/D-187e0d166c374a04833e55fd3620d83a.json`。
- **可执行下一步**：
  1. 督导安排定向修补 `src/codist/channel_adapter.py`：将 `_PROBE_PROMPT` 改为仅要求输出 JSON 回执（不要求先输出裸文本 `OK`），或在 `_native_terminal` / `_unwrap_codex_receipt` 中明确处理探针回执格式。
  2. 探针恢复后，直接对本轮已通过全部 47 项单测与 `codist.arch check` 且已校验通过的 `dispatch/DRW-0028/T02/code-bundle.json` 运行一轮 `codist.review run`（`baseline`）即可收口 `DRW-0028/T02`。
