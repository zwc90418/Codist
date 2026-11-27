# C10-B1：drawing_relations + sources_model + drawing_arch_pin 读盘迁移（① 第二轮）

## 0. 任务与边界

仓库根 `F:\codist`。接 `C10-A1`（已完成 `checklist` + `review_model` 的迁移，并新增
`checklist_inputs`、`review_inputs` 两个 io 模块）。本轮完成剩余三个 service 模块的读盘迁移：
`drawing_relations`（2 处）、`sources_model`（2 处）、`drawing_arch_pin`（2 处）。
目标：读盘收敛到 `io` 层，**判定结果逐字不变**。

硬规矩：
- 不写 Git；不跑整仓 `discover`；不嵌套 `codex exec`（被拒写 `blocked.md` 后停）。
- 不碰 `ledger/` `prd/` `arch/` `drawings/` `reviews/` `milestones/` `docs/`。
- 不新增 REQ；不改既有模块的层；不改检查器对外函数名/签名语义。
- 本轮会再新增一个 io 模块 `sources_inputs`；`arch check` 预期报 **3 条**
  `E_ARCH_MODULE_UNMAPPED`（`checklist_inputs`、`review_inputs`、`sources_inputs`），由
  ARCH rev22 统一登记。**不要改 ARCH、不要为了过门把模块塞进别处。**

## 1. 已定分解（照 astra 设计）

### 1.1 `drawing_relations`（2 处）

- `drawings/<id>.md`（`drawing_relations.py:321`）→ `drawing_inputs.read_repo_drawing(root, drawing_id) -> dict | None`
  （沿用文本 parser；路径/解析/hash 不匹配时返回 `None`，调用方按原逻辑跳过非仓库图）。
- `dispatch/<id>/dry-run.md`（`:341`）→ `drawing_inputs.dry_run_input(root, drawing_id) -> tuple[Path, str | None]`
  （同时返回原诊断路径；读取失败返回 `(path, None)`，由 service 判 `E_DRY_RUN_MISSING`）。
- `check_relations(block, findings, root)` 保留为适配器：把磁盘块、注册事实与干跑文本交给
  `_check_dry_run`；保留“先匹配仓库图、再读干跑记录”“registry 命中即返回、否则查已验证事件”的顺序；
  已注册重验跳过新鲜度但仍判现有记录中的未处置缺口。

### 1.2 `sources_model`（2 处）

- 新模块 `sources_inputs.py`（**component=`spec-sources`、layer=`io`、status=`existing`**）：
  `project_dirs(root) -> list[Path]`、`document_paths(directory) -> list[Path]`、
  `read_document_text(path) -> str`、`read_coverage_json(directory) -> tuple[bool, Any]`；
  保留 `document_anchors(path, project)` 兼容入口，内部调用纯函数
  `anchors_from_text(path, project, text)`。
- 行为：项目目录与文档分别排序；锚点继续用项目名、`path.stem`、同文档序号和原文行号，
  围栏内标题忽略。coverage 区分“不存在 / JSON `null` / 坏 JSON / 缺 `anchors`”：
  只有不存在返回 `{}`；仅 `JSONDecodeError` 翻为原 `SourcesError`；其它读错照旧传播；
  保留“先检查存在、随后读取”的异常口径。

### 1.3 `drawing_arch_pin`（2 处）

- `arch/<id>.md` 工作稿（`drawing_arch_pin.py:91`）→
  `arch_snapshot.read_working_block(root, arch_id) -> dict | None`（历史 revision 仍单独走 `body_for`）。
- 被签图纸字节（`:613`）→ `drawing_readers.read_review_bytes(path) -> bytes`（**透传 `OSError`**，
  不要用吞异常的 `_read_bytes` 替代）。
- service 继续负责把一次读出的原始字节绑定到本次提交、UTF-8 解码、块与提交对象核对、生成原
  findings；**不要重编码**（CRLF 等字节必须保持原样）；`snapshot=lambda` 的惰性保留。

## 2. 允许 / 禁止改动

- 允许：`src/codist/drawing_relations.py`、`src/codist/sources_model.py`、
  `src/codist/drawing_arch_pin.py`、`src/codist/drawing_inputs.py`、`src/codist/drawing_readers.py`、
  `src/codist/arch_snapshot.py`、新建 `src/codist/sources_inputs.py`、对应测试
  （`tests/test_drawing_relations.py`、`tests/test_sources.py`、`tests/test_drawing_arch_pin.py`，
  可新增小测试）。
- 禁止：其它 `src/codist/*.py`、`arch/`、`ledger/`、`drawings/`、`docs/`、`reviews/`。
- 行数：不得让任何已有文件越过各自棘轮基线（`arch/ratchet.json`）；`drawing_inputs.py` 不得超 400；
  新文件 <400。

## 3. 证据（`dispatch/C10-B1/run/NN-*.out`）

1. 改动前基线：`{python} -m unittest tests.test_drawing_relations tests.test_sources tests.test_drawing_arch_pin -v`
2. 改动后同一组 → OK。
3. 真实仓库差分（至少 `DRW-0005` 的 relations 检查与一次 `sources` coverage 判定）：
   改动前/后同输入输出逐字对比。
4. 补回归（至少）：
   - 不可解码的 dry-run、coverage 缺失与 `null`；
   - 被签字节含 CRLF（证明没有重编码）；
   - 错误路径与块不一致；
   - 同一函数用两个不同 root 连续调用、同一 root 替换文件后重验（防全局缓存串根/陈旧）。
5. 行数打印（三个改动的 service 文件 + `drawing_inputs`）。
6. `{python} -m codist.arch check arch/ARCH-0001.md`：预期 **3 条** `E_ARCH_MODULE_UNMAPPED`
   （`checklist_inputs`/`review_inputs`/`sources_inputs`），其它 findings 与改动前一致；
   存改动前/后两份对比。**不要修 ARCH**。
7. `git status --short` + `git diff --stat`。

## 4. 交付

- `dispatch/C10-B1/report.md`，格式照 `dispatch/C9-A/report.md`；末尾 `STATUS: done|blocked`。
- 自评审：写 `review-task-r1.md` 并尝试外层命令（预期执行策略/沙箱失败），写 `blocked.md` 后停；
  复审由督导发。
- 若某处无法在不改行为的前提下搬走，**停下来**写进 report 的“未决”，不要硬改语义。
