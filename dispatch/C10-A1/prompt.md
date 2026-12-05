# C10-A1：checklist + review_model 读盘迁移（① 第一轮）

## 0. 任务与边界

仓库根 `F:\codist`。这是 `arch/ARCH-0001.md:409` 登记的存量债：5 个 `service` 模块仍直接
`read_text`/`read_bytes`。本轮只做其中两个：**`checklist`（7 处）+ `review_model`（2 处）**。
目标：读盘收敛到 `io` 层，**判定结果逐字不变**。

硬规矩：
- 不写 Git；不跑整仓 `discover`；不嵌套 `codex exec`（被拒写 `blocked.md` 后停）。
- 不碰 `ledger/` `prd/` `arch/` `drawings/` `reviews/` `milestones/` `docs/`。
- 不新增 REQ；不改既有模块的层；不改检查器对外的函数名/签名语义。
- **本轮会新增两个 io 模块，`arch check` 会因此报 `E_ARCH_MODULE_UNMAPPED`（预期，ARCH rev22
  才登记）；不要改 ARCH、不要为了过门把模块塞进别处。**

## 1. 已定的分解（照 astra 设计，不要另起方案）

### 1.1 `checklist` 的 7 处

| 现读点 | 落点 |
|---|---|
| `docs/plan.milestones.json`（`checklist.py:233`） | `plan_inputs.read_milestone_json(root) -> Any` |
| `docs/capability-baseline.json`（`:334`） | 新模块 `checklist_inputs.read_baseline_json(root) -> Any` |
| `src/codist/*.py` 两次 AST 扫描（`:366`、`:394`） | `checklist_inputs.source_paths(root|None) -> list[Path]` + `read_source(path) -> str` |
| `drawings/DRW-*.md`（`:624`） | `drawing_inputs.working_drawing_paths(root) -> list[Path]` + `drawing_readers.read_working_text(path) -> str` |
| `prd/*.md`（`:653`） | `plan_inputs.first_claim_prd(root) -> dict|None` |
| `dispatch/<M>/manual.jsonl`（`:1150`） | `checklist_inputs.read_manual_text(root, relative_path) -> str` |

- 新模块 `checklist_inputs`：**component=`gates`、layer=`io`、status=`existing`**（名字固定为
  `checklist_inputs.py`）。
- 原始读取只做 I/O 与解码，JSON/AST/解析异常由原策略所在层映射；不要把“坏 JSON/缺文件”的
  语义搬到 io 层改变。
- 行为必须锁住（逐条来自现有代码）：
  - plan 缺失/坏 JSON/非对象 → `None`；
  - 能力基线保留 `(None, 原因)` 与原文案；
  - AST 保留两遍读取、顶层 `def main`、排序、第二遍失败时仍保留模块能力；
  - 已注册图精确匹配 `(id, rev, hash)`；
  - PRD 按路径取**第一个可解析且无 findings** 的块；
  - manual 只在 `OSError` 时返回 `([], [])`，非法 UTF-8 仍抛出（行号诊断不变）。

### 1.2 `review_model` 的 2 处

- 评审制品文本（`review_model.py:166`）→ 新模块 `review_inputs.read_draft_text(root, artifact) -> str`
  （**component=`review`、layer=`io`、status=`existing`，名字固定 `review_inputs.py`**）。
  `_artifact_path` 的寻址（绝对路径原样用、相对路径相对 root）搬进该模块；读取失败仍映射 `None`。
- `docs/plan.milestones.json`（`:311`）→ 复用 `plan_inputs.read_milestone_json`。
- `_machine_block` 改为消费文本；JSON 取 `machine` → `block` → 顶层对象，Markdown 沿用现有 parser；
  计划不可读 → `[]`，合法 ID 保持原顺序与重复项。
- **不要复用 `plan_inputs.load_editorial`**（坏 `plan.gaps.json` 会改变评审阶段）。

## 2. 允许 / 禁止改动

- 允许：`src/codist/checklist.py`、`src/codist/review_model.py`、`src/codist/plan_inputs.py`、
  `src/codist/drawing_inputs.py`、`src/codist/drawing_readers.py`、新建
  `src/codist/checklist_inputs.py`、`src/codist/review_inputs.py`、以及对应测试
  （`tests/test_contract_checklist.py`、`tests/test_review_model.py`、
  `tests/test_code_capability_trace.py`、`tests/test_capability_claim_binding.py`，可新增小测试）。
- 禁止：其它 `src/codist/*.py`、`arch/`、`ledger/`、`drawings/`、`docs/`、`reviews/`。
- 行数：`checklist.py` 不得超 1245、`review_model.py` 不得超 620（棘轮基线，超了 `arch check`
  会报 `E_ARCH_RATCHET_GROWTH`）；`drawing_inputs.py` 不得超 400；新文件本身 <400。

## 3. 证据（`dispatch/C10-A1/run/NN-*.out`）

1. **改动前基线**：`{python} -m unittest tests.test_contract_checklist tests.test_review_model tests.test_code_capability_trace tests.test_capability_claim_binding -v`
2. **改动后同一组**（必须同样 OK）。
3. **真实仓库差分**：自己选 2–3 个 checklist 的公开入口（如能力盘点/图纸与 PRD 扫描）与
   review_model 的 `axes`/阶段判定，在**改动前**把同一输入的输出（JSON 或文本）落一份
   `01-before-*.json`，改动后落 `02-after-*.json`，用 `python -c`/`diff` 证明逐字一致；
   若输出含时间戳/临时路径，先固定输入或替换成 `<tmp>` 再比。
4. **行数**：`python -c` 打印 `checklist.py`、`review_model.py`、`drawing_inputs.py` 的行数。
5. **arch check**：`{python} -m codist.arch check arch/ARCH-0001.md`；预期新增两条
   `E_ARCH_MODULE_UNMAPPED`（`checklist_inputs`/`review_inputs`），其它 findings 与改动前一致
   （把改动前/后各存一份对比；**不要修 ARCH**）。
6. `git status --short` 与 `git diff --stat`。

## 4. 交付

- `dispatch/C10-A1/report.md`，格式照 `dispatch/C9-A/report.md`；末尾 `STATUS: done|blocked`。
- 自评审：写 `review-task-r1.md` 并尝试外层命令（预期执行策略/沙箱失败），写 `blocked.md` 后停；
  复审由督导发。
- 若发现某处读取无法在不改行为的前提下搬走，**停下来**写进 report 的“未决”，不要硬改语义。
