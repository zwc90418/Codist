# 派工：DRW-0002 / T01「声明闭集、schema 升位与注册口」

> 你是施工 worker。工作区 `F:\codist`（Windows，PowerShell 7）。只做这一件事：按已注册的施工合同完成 **T01**，并逐条交回收据。
> 合同：`drawings/DRW-0002.md` **rev14**，`drawing_hash = 953991a67afbe233a59d71fc13601a82f07255663434110d73bc982c7fba8c12`，账本 seq 60，钉 PRD-0001 **rev11**。
> 只读参考：`AGENTS.md`、`prd/PRD-0001.md`（rev11）、`docs/MILESTONES.draft.md`、`dispatch/DRW-0002/review-rev12-*.md`（上一轮评审）。

## 0. 环境（照抄，别猜）

- Python：`E:\python\python.exe`（3.12.9）；`PYTHONPATH=F:\codist\src`；`PYTHONIOENCODING=utf-8`。
- 命令一律 `{python} -m codist.<模块>`；只用标准库。
- 只本地提交，**永不 push**；一次提交只含本任务的精确文件。
- 不重启、不停 DSH 服务。

## 1. 你在造什么

T01 是 M1 契约语言的地基：**声明闭集、schema 升位与注册口**。交付物（合同 D-01…D-05）：

| id | 交付物 | 关键要求 |
|---|---|---|
| D-01 | `src/codist/declarations.py` | 21 键闭集（含 owners/decisions/decision_refs/checklist，删 `forced`），每键登记 `req_refs/ac_refs/since_schema`；未登记键 `E_DECL_UNKNOWN`；新增键缺 REQ/AC、缺收据或缺升位 `E_DECL_NOT_REGISTERED` |
| D-02 | schema 版本表与门控 | 支持 `@1`/`@2`：`@1` 只读兼容、不判闭集；新 revision **首次注册**必须 `@2`；`@2` 里 `forced` 报 `E_DECL_UNKNOWN`；未知值 `E_SCHEMA_UNSUPPORTED`；`@2` 复验在隔离副本（临时 root 备 PRD 产物、registry、账本夹具与本块重签后的 @2 副本），真仓库字节 sha256 前后不变 |
| D-03 | `drawing#register_check` 与 `CHECK_MODULES` | 门禁只对**首次注册**生效：已注册 = **有效账本链**里有同 `(drawing_id, revision)` 且 `drawing_hash` 匹配的 `drawing.validated` 事件；`REGISTRY` 只是索引，冲突 `E_REGISTRY_MISMATCH`（以账本为准）；已注册版本重复校验放行；否则必须 `@2` + 六项齐全，缺一项 `E_CHECK_MISSING`；同 rev 改内容 `E_REVISION_REWRITTEN` |
| D-04 | `docs/DRAWING-CODES.md` 与终态码表预登记 | 码表文档移出 `reqdiscuss/**`；每码一行（码、组、fix、归属任务）；规模从闭集常量派生、不写字面量；本图新码一次登记，**必须含 `E_REGISTRY_MISMATCH`**，每个都带 fix 与归属任务 |
| D-05 | 声明夹具与三份收据测试 | `tests/fixtures/declarations/` 三份 @2 最小图纸；`tests/test_declaration_model.py`、`tests/test_declaration_at2.py`、`tests/test_check_registry.py` **五条断言**：①仅 registry 无事件→拒 ②仅事件→放行 ③hash 冲突→`E_REGISTRY_MISMATCH` ④同 rev 改内容→`E_REVISION_REWRITTEN` ⑤已注册版本（如 rev12）带 `--require-checks` 缺一项→2 |

## 2. 步骤（每条都要真跑、留收据）

| C | 命令 | 期望退出码 |
|---|---|---|
| C-01 | `{python} -m codist.plan --write` | 0 |
| C-02 | `{python} -m codist.plan --check` | 0 |
| C-03 | `{python} -m unittest tests.test_declaration_model` | 0 |
| C-04 | `{python} -m unittest tests.test_declaration_at2` | 0 |
| C-05 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 |
| C-06 | `{python} -m codist.drawing check drawings/DRW-0001.md` | 0 |
| C-07 | `{python} -m unittest tests.test_drawing_codes_have_fix` | 0 |
| C-08 | `{python} -m unittest tests.test_drawing_contract` | 0 |
| C-09 | `{python} -m unittest discover -s tests -t .` | 0 |
| C-10 | `{python} -m unittest tests.test_check_registry` | 0 |
| C-11 | `{python} -m unittest tests.test_registration_idempotent` | 0 |

C-01 先跑（本图注册后进度表已过期）；C-09 是终局全量回归，前面每条都必须先绿。

## 3. 写权限（只许这些）

- `authority_of`：`drawing#main`、`drawing_schema#check_structure`、`drawing_codes#spec`、`declarations#check`（对应 `src/codist/drawing.py`、`drawing_schema.py`、`drawing_codes.py`、新建 `declarations.py`）。
- `created`：`docs/DRAWING-CODES.md`、`tests/fixtures/declarations/` 下三份夹具、`tests/test_declaration_model.py`、`tests/test_declaration_at2.py`、`tests/test_check_registry.py` 等（以合同 `declarations.created` 为准）。
- `writes`：`docs/PROGRESS.md`（只经 `plan --write`）。
- **禁止**：改 `prd/**`、`reqdiscuss/**`、`drawings/**`、`ledger/**`（`drawing.validated` 只能由校验器写）、别的任务的文件。
- 发现合同缺口：**不要自裁**，写 `dispatch/DRW-0002/T01/proposal-<n>.md`（gap / options / 影响 / 建议），停下等督导裁。

## 4. 交付与报告

- 每完成一条 C，在 `dispatch/DRW-0002/T01/receipt.md` 追加一行：`C-xx | 命令 | 退出码 | 输出摘要`。
- 提交：小步提交（每步一个），提交信息写清 C 编号；不要混格式化。
- 最后交回一份报告（正文即可）：
  1. 每条 C 的命令、退出码、关键输出（失败也要贴首行码）；
  2. 变更文件清单（新增/修改）；
  3. 提交哈希列表；
  4. 未决/风险（没有就写“无”）；
  5. 自检：`{python} -m unittest discover -s tests -t .` 的最终条数与结果。


