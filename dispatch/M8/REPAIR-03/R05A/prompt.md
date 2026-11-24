# R05-A 派工：ADR 编号归一 + `E_ARCH_STALE` 诊断拆分 + 干跑头收紧 + `reviews` 占位禁写

你是**施工 worker**。唯一工作区 `F:\codist`（下面简称「仓库」）。工具源码在 `src/codist/`，测试在 `tests/`。

**开工先读**（只读，不许改）：
1. `docs/M8C-CONVERGENCE-DESIGN.md` 的 **§6 督导裁定**——正文与 §6 冲突时，一律以 §6 为准（本节已纠正正文三处错误，照正文做必翻车）。
2. `worker/management.md`、`docs/WORKER.md` 的「禁止写集」「先审后签」两节。
3. 你要改的六个源文件 + 对应测试。

## 本轮只做两个任务（T02 先做，T03 后做）

### T02 ADR 编号归一 + 同版假阳性诊断拆分（债务 `M9-ARCH-STALE-ADR`）

**现场**：`arch/ARCH-0001.md` 的 **rev1 快照**用两位 `ADR-01..05`；`drawing_schema.ADR_ID_PATTERN` 只收三位 `ADR-\d{3}`。图纸按 schema 写 `ADR-001` 后，`slice_digest._arch_slice` 的精确匹配失败 → 返回 `None` → `missing_subscribed_item` → `drawing_arch_pin.stale_between` 在 **`pinned_revision == newest`（都是 rev1）** 时仍报 `E_ARCH_STALE`，且 `drawing_codes` 的 fix 叫你"升 revision 重钉"——同版让你升版，自相矛盾。我已实测：不带 `adr` → `slice_equal`；`ADR-01..05` → `slice_equal`（但 schema 拒）；`ADR-001..005` → `missing_subscribed_item`。

**要改成**：
1. `src/codist/drawing_schema.py:76`：`ADR_ID_PATTERN` 从 `r"ADR-\d{3}"` 改为 `r"ADR-\d{2,3}"`（与 `prd_schema.py:56-57` 的 `REQ-\d{2,3}` / `AC-\d{2,3}` 同口径）。**净增 0 行**（原行替换）。一位 `ADR-1` 仍然不收。
2. `src/codist/slice_digest.py`：加 ADR 序号归一（`ADR-01` 与 `ADR-001` 视为同一序号；只对 `ADR-` + 纯数字的规范串归一，其它串原样）。`_arch_slice` 里订阅 adr 先按原串精确匹配，未命中再按归一化键**唯一**匹配；同一 ARCH 里同号多义（同时存在 `ADR-01` 与 `ADR-001`）必须 fail-closed（返回 `None`，不许静默挑一个）。预算 **+12 行以内**（现 350/400）。
3. `src/codist/drawing_codes.py:73-76`：`E_ARCH_STALE` 的 fix 文案改成两因并列：
   - 上游 ARCH 确实升版 → 图纸升 revision 重钉到最新已注册 revision；
   - 同版（pin 与最新同 revision）但消费切片对不上 → 核对 `architecture.adr` 编号（两位/三位等价）与 `modules`/`req_refs` 订阅，**同版不要升 revision**。
   **净增 0 行**。
4. `src/codist/drawing_arch_pin.py`：**一行都不改**（713/713 冻结）。取消正文 §2.2-3 的"点名缺失 ADR 编号"——那需要 +行，见 §6-3。

**测试**（必须真跑）：
- `tests/test_slice_digest.py` 加：同一 ARCH block（只有 `ADR-01`）下，订阅 `adrs=["ADR-01"]` 与 `["ADR-001"]` 两种写法都 `PinVerdict.equivalent is True`、`reason == "slice_equal"`；ARCH 同时含 `ADR-01` 与 `ADR-001` 且订阅 `ADR-1`? —— 不允许，改测 `ADR-001` 命中精确项、`ADR-01` 命中另一项时不得串号；同号歧义（构造两份同号不同 suffix）必须 `equivalent is False`。
- 新增 `tests/test_adr_id_format.py`：`architecture.adr[].id` 为 `ADR-01`、`ADR-001` 过 schema；`ADR-1` 仍报 `E_ID_FORMAT`；`ADR-0001` 仍报 `E_ID_FORMAT`。
- 一条**端到端回归**：用 `tests/change_support.py` 的夹具（或 `tests/test_drawing_relations.py` 现有 `codes(block, root)` 风格）构造「ARCH rev1 只有 `ADR-01`、图纸 pin rev1 且订阅 `ADR-001`」，断言 `check_relations` / `drawing_arch_pin` 的 findings 里**不再**出现 `E_ARCH_STALE`。

### T03 干跑记录头收紧 + `reviews` 占位禁写（债务 `M9-DRYRUN-SELFWRITE`）

**现场**：`drawing_relations._check_dry_run` 首注册只查全文含不含 8 位哈希子串，Worker 可自写 `dispatch/<id>/dry-run.md` 过门（RUN11 就这么过的）；`worker._protected` 只保护 `ledger/**` 与 `REGISTRY.json`，`reviews/*.placeholder.json` 可被 Worker 手写。

**要改成**：
1. `src/codist/worker.py` 的 `_protected`（第 184-189 行那段谓词）：把 **`reviews/*.placeholder.json`** 与 **`dispatch/**/dry-run.md`** 纳入受保护路径（运行前后增删改即 `BLOCK_WORKER_DENYLIST`）。
   **绝对不许**把整个 `reviews/**` 拉进来：`_verify` 是整段前后快照 diff（`worker.py:252-268`），而 `codist.review run` 的报告就写在 `reviews/` 下（`review.py:272`），整片禁写会掐死合法的每任务自审（见 §6-1）。
   **净增 ≤ 0 行**（现 400/400）：允许把谓词合并成单表达式，不许新增分支行。
2. `src/codist/drawing_relations.py` 的 `_check_dry_run`（295-306 行）：首次注册时要求 dry-run 文本里出现**完整 64 位** `<drawing_hash>` 与**带时区的 `at:` 行**（`dry_run._format_record` 的产出形状，见 `dry_run.py:313-320`），且 hash 必须等于本块 `drawing_hash(block)`；不满足仍报既有 `E_DRY_RUN_OPEN`（**不新增错误码**）。已注册版本的重复校验保持 DEC-08 现状（`_registered` 时整段跳过）。预算 **+15 行以内**（现 341/400）。
3. `tests/change_support.py:118 write_dry_run`：补一行合法 `at: 2026-11-24T20:00:00+08:00`（否则 amend/check 系列测试会全红）。

**测试**：
- `tests/test_drawing_relations.py`：8 位前缀但 hash 不符 → `E_DRY_RUN_OPEN`；完整 64 位 hash 但缺 `at:` → `E_DRY_RUN_OPEN`；完整 64 位 + 合法 `at:` → 不报；已注册版本重复校验行为不变。
- `tests/test_worker_entry.py`：追加一例——托管运行期间新增 `reviews/<x>.placeholder.json` 判 `BLOCK_WORKER_DENYLIST`；新增 `reviews/<x>.report.md` **不**判（这条是防回归，必须写）。

## 硬规矩（违反任一，本轮作废）

1. **写集只许这些**：`src/codist/{drawing_schema.py,slice_digest.py,drawing_codes.py,worker.py,drawing_relations.py}`、`tests/{test_slice_digest.py,test_drawing_relations.py,test_worker_entry.py,change_support.py}`、新增 `tests/test_adr_id_format.py`、`dispatch/M8/REPAIR-03/R05A/{report.md,receipt.md,codex-r1.md,review-task-r1.md}`。
   **不许**碰：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`docs/**`（含 `docs/M8C-CONVERGENCE-DESIGN.md`）、`dispatch/M8/OPS-LOG.md`、`teaching.py`、`drawing_arch_pin.py`、`impact_cone_inputs.py`、`drawing.py`。
2. **不新增错误码、不新增 CLI 子命令、不新增账本事件、不改 `drawing check --stage` 默认值**。
3. **行数水位**：改完用 `py -X utf8 -c "from pathlib import Path;print(len(Path(p).read_text(encoding='utf-8').splitlines()))"` 逐个数，写进 receipt 的「改前/改后」对照表。超预算就停下写 `STATUS: blocked`，不许自行申请棘轮例外。
4. **证据命令**（`PYTHONPATH` 一律写绝对路径，相对路径会让子进程 `-m codist.*` 找不到模块）：
   ```powershell
   $env:PYTHONPATH="F:\codist\src"
   py -X utf8 -m unittest tests.test_slice_digest tests.test_drawing_relations tests.test_worker_entry tests.test_adr_id_format -q
   py -X utf8 -m unittest discover -s tests -t . -q
   py -X utf8 -m codist.drawing check drawings/DRW-0024.md --stage list
   py -X utf8 -m codist.doctor
   ```
   全量套件必须 **0 failures / 0 errors**；不许为变绿删断言、改判据、放宽既有测试。
5. **不做 Git 提交**（督导验收后提交）。不许 `git reset/checkout/clean`。
6. **自评审**：两任务都改完后
   ```powershell
   codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o F:\codist\dispatch\M8\REPAIR-03\R05A\codex-r1.md -
   ```
   题目先写进 `review-task-r1.md`：① 改动是否真解决两种 ADR 写法的同版假阳性、有没有引入串号；② `reviews` 只保护 placeholder 是否真的不误伤 `review run` 的报告；③ 干跑头收紧会不会让 amend/新版本流程死锁；④ 行数是否守预算、有没有偷偷加错误码/CLI/事件。P0/P1 修到 0 再复审一次，P2/P3 记录即可。
7. **完工写 `report.md`**（第一行 `STATUS: done` 或 `STATUS: blocked`），≤1 屏：改了哪几处、行数对照、测试命令与结果（条数）、自评审轮次与最终 P0/P1/P2 计数、未解问题。再写 `receipt.md`：逐条命令 + 退出码 + 关键输出摘要。
