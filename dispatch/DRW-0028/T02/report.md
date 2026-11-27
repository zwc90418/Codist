STATUS: blocked

# DRW-0028/T02 施工报告（Dispatch `D-b1ccbac47f6442cf883692b5d8870a0b` / Run `710d0cb1c41848ffbda7f70ef1f8a74e`）

## 1. 结论摘要

- **收尾状态**：**`max_rounds_reached`**（已达自审上限 `self_review.limit=3`，已写入 `run/workers/710d0cb1c41848ffbda7f70ef1f8a74e/terminal.json`，建议 `propose(continue)` 进入下一轮定向收口 `F-11`）。
- **最终轮评审结论（Round 3 / delta）**：
  - 评审记录：`reviews/D-b1ccbac47f6442cf883692b5d8870a0b-r3.json`（SHA-256 `e48a304e17ccf0c635db1062c7f8d5aeb6cdd8322c72b5560c8901d6e9d00ec3`）
  - `mode`：`delta`（`round=3`，`at=2026-11-28T01:45:05+08:00`，前序 `reviews/D-b1ccbac47f6442cf883692b5d8870a0b-r2.json`）
  - 计数：**开放 `P0=0, P1=1, P2=8, P3=0`**（本派发累计核销 4 条：P1 `F-01` 与 P2 `F-07`、`F-09`、`F-10`；仍开放 1 条新引入 P1 `F-11` 与 8 条 P2 `F-02`、`F-03`、`F-04`、`F-05`、`F-06`、`F-08`、`F-12`、`F-13`）
  - 结论：**`fail`**（三透镜 `arch=accepted / biz=accepted / break=accepted`；阻断项仅剩 `F-11`）
  - 机器校验：`codist.review check reviews/D-b1ccbac47f6442cf883692b5d8870a0b-r3.json --blast --json` 退出码 **`0`**（`records="ok"`）
- **本轮任务完成情况**：
  - 原阻断项（`_YAML_BLOCK_DENY` 冒号后仅注释/空行、下一行方括号列表跳过核验）已先写红证（`07-C-05.red.out`，退出 `1`）后改 fail-closed 转绿（`08-C-05.out`，退出 `0`），在 Round 1 baseline 评审确认通过。
  - Round 1/2 评审新开同源 P1 `F-01`（内嵌禁写字段取非数组值及 JSON 成员名 Unicode 转义绕过）已在 Round 3 核销（`status="resolved"`），同步核销 `F-07`、`F-09`、`F-10`；但 Round 3 改用 `line.split(" #", 1)[0]` 去行尾注释时引入 1 条新 P1 `F-11`（YAML 引号内的 ` #` 截断整行导致同行后续字段漏检），且已达 3 轮自审上限，故未在 Round 3 报告后修改代码，按协议写入 `terminal.json(max_rounds_reached)` 收尾。
- **写集外文件检查**：三轮全部 finding 均落在本任务写集内（`src/codist/supervisor_preview.py` 与 `tests/test_supervisor_preview.py`），**无指向写集外文件的 finding**。
- **代码侧与约束遵守**：
  - 仅修改本任务写集：`src/codist/supervisor_preview.py` 与 `tests/test_supervisor_preview.py`；未碰任何禁写集、未碰 `supervisor_wake.py`/`worker_prompt.py`/`review_lenses.py`/`review_debt.py`/`review.py`/`submit.py`/图纸/账本/注册表；未执行任何 Git 写操作。
  - `src/codist/supervisor_preview.py` 实测行数：**`399`** 行（硬上限 `<= 400`，`codist.arch check` `findings=[]`）。

---

## 2. 注册门与新增回归实测证据

### 2.1 红步骤证据表（严格六列，供机器核验）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_preview.Preview.test_custom_prompt_recorded | 1 | run/01-C-01.out | 03086e87d2444e24754bcc38f52d186b36420f3e53aa55b61eeb692ac4944d9c |

### 2.2 新增回归用例（红/绿）

| 用例 | 意图 | 命令 | 退出码 | run 目录证据文件名 | SHA-256 |
|---|---|---|---|---|---|
| C-05（红证） | red | `{python} -m unittest tests.test_supervisor_preview.Preview.test_yaml_block_comment_flow_denylist_rejected` | `1` | `07-C-05.red.out` | `2b31be7892e1d9f67a033d12d238d2fa0429c5048f3657c3c47339cb30c95f1e` |
| C-05（绿证） | green | `{python} -m unittest tests.test_supervisor_preview.Preview.test_yaml_block_comment_flow_denylist_rejected` | `0` | `08-C-05.out` | `26e1338dfc6f53a321c9ad5026185d5a3effcbe0bcc45ebe96e1c74885531a3f` |
| F-01 非数组/转义键回归 | green | `{python} -m unittest tests.test_supervisor_preview.Preview.test_embedded_denylist_non_array_rejected` | `0` | `11-F01-nonarr.out` | `62df04e61a8f15285686e1271008a545dc3e36ca5068b01e2aac600dab589d95` |

### 2.3 全部四条注册门汇总（`run/workers/710d0cb1c41848ffbda7f70ef1f8a74e/gate-results.json`）

| 门禁 | 意图 | 退出码 | run 目录证据文件名 | SHA-256 | 说明 |
|---|---|---|---|---|---|
| C-01（历史红证） | red | `1` | `01-C-01.out` | `03086e87d2444e24754bcc38f52d186b36420f3e53aa55b61eeb692ac4944d9c` | 历史红证原样保留（mtime `2026-11-28T00:51:27+08:00`，严格早于本轮实现改动，字节零修改） |
| C-02 | green | `0` | `02-C-02.out` | `5c4ca6af784080a45a73bda936f2959fe8ada32c51b5286454f195ea4604c632` | `AC-201/c3` & `EP-03` 实测通过（已镜像至 `dispatch/DRW-0028/T02/run/02-C-02.out`） |
| C-03 | green | `0` | `03-C-03.out` | `06bd94c8a7fe30e314e9f8a91071b863c681185f4977d43c497b914d076abd77` | `AC-201/c4` & `W-03` 负例实测通过（已镜像至 `dispatch/DRW-0028/T02/run/03-C-03.out`） |
| C-04 | green | `0` | `04-C-04.out` | `b9e7447d0178eeecda040a84924a2f67536b8b6d68b3d2009d3b465bded3c6cd` | `AC-201/c5` & `W-04` 负例实测通过（已镜像至 `dispatch/DRW-0028/T02/run/04-C-04.out`） |

### 2.4 辅助检查、全模块回归与实测行数

- `codist.arch check arch/ARCH-0001.md --root . --json`：退出码 **`0`**，`findings=[]`（`run/workers/710d0cb1c41848ffbda7f70ef1f8a74e/05-arch-check.out`，SHA-256 `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2`）
- `tests.test_supervisor_preview`：退出码 **`0`**，47/47 通过（`run/workers/710d0cb1c41848ffbda7f70ef1f8a74e/06-preview-full.out`，SHA-256 `f9567635b287399450210fdee4edf6e27201ff992b0be4a03f639ec497da8555`）
- `src/codist/supervisor_preview.py` 实测行数：**`399` 行**（上限 `<= 400`，余量 1 行）

---

## 3. 受审束与本轮评审流水

- **最终受审束与 Diff（仅含本任务两个文件）**：
  - `dispatch/DRW-0028/T02/task.diff`：`120,746` 字节，SHA-256 `2d185cbb7260ef1cf1290e322964bcd8d1e26767cc57c7e12d44b6efbd11cc95`（`changed=["src/codist/supervisor_preview.py","tests/test_supervisor_preview.py"]`，`undeclared=[]`）
  - `dispatch/DRW-0028/T02/code-bundle.json`：`3,871` 字节，SHA-256 `5155c1e9930543a35f16a41eeed864d54bf4e9ec70398639a296e0a1f34638fd`（`code_bundle.verify_bundle` 通过）
- **三轮评审记录**：

| 轮次 | `mode` | 报告路径 | `at` | 开放计数（P0/P1/P2/P3） | 结论 | 校验 |
|---|---|---|---|---|---|---|
| Round 1 | `baseline` | `reviews/D-b1ccbac47f6442cf883692b5d8870a0b.json` | `2026-11-28T01:32:51+08:00` | `0 / 1 / 6 / 0` | `fail` | `records="ok"` |
| Round 2 | `delta` | `reviews/D-b1ccbac47f6442cf883692b5d8870a0b-r2.json` | `2026-11-28T01:38:46+08:00` | `0 / 1 / 9 / 0` | `fail` | `records="ok"` |
| Round 3 | `delta` | `reviews/D-b1ccbac47f6442cf883692b5d8870a0b-r3.json` | `2026-11-28T01:45:05+08:00` | `0 / 1 / 8 / 0` | `fail` | `records="ok"`（核销 `F-01`、`F-07`、`F-09`、`F-10`） |

---

## 4. 阻断项与开放 P2 逐条清单

### 4.1 阻断 P1（1 条，触发 `max_rounds_reached`）

| 编号 | 级别 | 文件与行 | 阻断断言与现象 |
|---|---|---|---|
| `F-11` | `P1`（`BIZ_AC_MISMATCH`） | `src/codist/supervisor_preview.py:281` | 非 JSON 的 YAML 行扫描直接执行 `line.split(" #", 1)[0]` 无条件按首个 ` #` 截断整行；若行内引号标量包含 ` #`（如 `{note: "a # b", forbidden: [prd/**]}`），同一映射中后续真实禁写字段被截断漏检，未触发 `BLOCK_WORKER_DENYLIST`。 |

### 4.2 开放 P2（8 条，交督导落账）

| 编号 | 文件与行 | 一句话现象 |
|---|---|---|
| `F-02` | `src/codist/supervisor_preview.py:353` | 提示词正文校验与匹配器使用 `req_deny` 而非调用方完整声明的 `canon_deny`，附加保护路径在正文中冲突授权不触发同一检查。 |
| `F-03` | `src/codist/supervisor_preview.py:18,300-302` | 同一分句里的并列只读动词未拆开（如 `edit ... and read ledger/...`），`read` 后的受保护路径仍误拒派（按任务指导本轮未改）。 |
| `F-04` | `src/codist/supervisor_preview.py:18` | 逗号分句前瞻用词边界识别 `read`/`check` 等词，会把首段同名的受保护路径切断到右段而漏拒（按任务指导本轮未改）。 |
| `F-05` | `src/codist/supervisor_preview.py:375` | 锁内图纸引脚已按注入时刻 `locked_at` 过滤，但关闭/重开检查仍传未过滤的全账本 `store`（R17）。 |
| `F-06` | `src/codist/supervisor_preview.py:382` | 落账失败后的回滚按 `root / rel` 重新解析并 `unlink`，未绑定创建时的目录句柄或文件身份。 |
| `F-08` | `src/codist/supervisor_preview.py:272-274` | 合法 YAML 注释内若写成完整 JSON 对象示例（如 `# 旧格式示例：{"denylist": null}`），前置全文 JSON 解码钩子先于注释跳过触发误拒。 |
| `F-12` | `src/codist/supervisor_preview.py:284` | 不带外层 JSON 对象的 YAML 行内数组将左方括号留在键行、数组元素续写到下一行时，仅看本物理行后缀导致完整清单被误报格式错误。 |
| `F-13` | `src/codist/supervisor_preview.py:277` | 遮蔽已核验单行 JSON 对象时替换为空串而非占位符，导致完整 YAML 块列表末尾的非字符串对象项被抹除而跳过类型检查。 |

### 4.3 写集外文件说明

- 无指向写集外文件的 finding。

### 4.4 建议下一步（`propose(continue)`）

- 已达本轮 `self_review.limit=3`，未在 Round 3 报告后修改受审文件（`code-bundle.json` 与 `reviews/D-b1ccbac47f6442cf883692b5d8870a0b-r3.json` 保持逐字节绑定）。
- 下一轮只需做一个极小改动即可 1 轮清空 `F-11` 并同步关闭 `F-08`：在 `_check_custom_prompt_denylist` 中改为**仅在引号外剥离行尾 ` #` 注释**（约 3 行辅助扫描或直接去掉 `line.split(" #", 1)[0]` 仅保留整行 `#` 注释跳过，对 `forbidden: # note` 已由 `after.startswith("#")` 分支天然覆盖！），并补充 `{note: "a # b", forbidden: [prd/**]}` 回归用例。
