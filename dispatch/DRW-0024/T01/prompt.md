# T01：code_bundle —— 唯一受审对象清单（REQ-159 / AC-185）

你是施工 worker。按 `drawings/DRW-0024.md`（**rev1**，`drawing_hash=5063bb63…`）的 **T01** 施工，只交付 `AC-185/c1`、`AC-185/c2`。
`code_bundle` 是 type=code 评审的**唯一受审对象**：本地机器预筛生成一份确定性清单，报告只认它。

## 派工前置（督导已落账，先自查）

- `DRW-0024` rev1 已激活；`current_task = DRW-0024/T01`（`py -m codist.next --json` 应给「派工 DRW-0024/T01」）。
- 01 与 02…05 之间**串行**：你只做 T01，不要提前改 T02+ 的文件。

## 硬规矩

1. **只申请不自裁**：图里说不清就 `propose(repair|fix-only|continue)` + 理由并停手。
2. **禁止写**：`prd/**`、`arch/ARCH-0001*.md`、`drawings/DRW-*.md`、`ledger/**`、`reviews/**`、`docs/prd-contract-baseline.json`、`review_debt.py`、`arch_ratchet.py`、`closure_model.py`、`portability.py`。
3. **不许写 Git**；不许跑 `codist.drawing check --stage full`；不许写账本。
4. **先红后绿**：C-01 必须是**真失败**（测试已存在、调用真实接缝、因指定断言失败——不是 `ModuleNotFoundError`、不是恒真断言）。
5. **越界即报**：要改 rev1 没列的既有文件，先 `propose(repair)` 点名。

## 要读

- `drawings/DRW-0024.md` 机器块里 `"T01"`（`deliverables` / `declarations.modified` / `wiring W-01` / `entrypoint EP-01`）。
- `prd/PRD-0001.md`：`REQ-159`、`AC-185`（c1/c2 的命令逐字就是验收命令）。
- 现有实现：`src/codist/review.py`（`review run --type code` 的现路径、`--artifact` 参数）、`src/codist/submit.py`
  （`accept_code` 与 `_report` 的放行前检查）、`src/codist/review_schema.py`（`input.artifact` 字段闭集）、
  `src/codist/review_store.py`（报告绑定）。
- 干跑处置：`dispatch/M8/M8B/dry-run-disposition3.md` 的 P1-3、P2-1（本任务必须遵守）。

## 交付

1. `src/codist/code_bundle.py`（新，service）：
   - **生成**：`build_bundle(root, drawing_id, task_id, changed, declared, code_facts, at)` →
     `codist/code-bundle@1`：`{schema, drawing_id, task_id, files[{path,sha256,bytes_len}], diff_hash,
     changed[], declared[], code_facts{...}, at}`；
   - **确定性**：同一输入重建**逐字节一致**（canonical JSON、键序固定、LF、无 BOM；`at` 由调用方注入，不读墙钟）；
   - **定位**：`--artifact <清单路径>` 与 `--task <DRW-xxxx/Txx>` 必须定位到**同一制品**（同一 `(drawing_id, task_id)` 与同一 `files`/`diff_hash`）；
   - **stale**：报告 `input.artifact`（path+sha256+bytes_len）或 `input.materials` 与清单任一受审字节不符 → 判 stale；
     磁盘上的旧清单与旧报告**字节不动**，只是重算绑定不匹配。
2. `src/codist/review.py`（改）：`review run --type code --artifact <清单>` 走清单定位；跑评审前用清单核受审字节。
3. `src/codist/submit.py`（改）：`accept_code` 与 `review run` **共用同一处**束内字节重验（同一函数、同一哈希口径），
   不许两条路径各写一份。
4. `tests/test_code_bundle.py`：类 `CodeBundle`，方法名必须逐字是
   `test_reproducible_bundle_and_locator`、`test_changed_reviewed_byte_is_stale`。

**本任务的两条 AC 义务不能错位**（干跑 P1-3）：
- `X-01`（C-02）只验：确定性重建字节一致 + 两种定位同一制品；
- `X-02`（C-03）才验：**改受审代码、或改任务证据**任一字节 → 两条路径（`review run` 与 `accept_code`）都判 stale。

**行数预算**：`src/codist/review.py` 现 2044 行、棘轮基线 2052；`src/codist/submit.py` 同理贴线。
只许**等量替换**（先把要腾的行腾出来），不许把新逻辑堆成增长；新文件 `code_bundle.py` 按 400 行硬限。

## 证据（回执里逐条给命令 + 退出码 + 关键输出）

```
py -m unittest tests.test_code_bundle.CodeBundle
py -m codist.review run --help
py -m codist.arch check arch/ARCH-0001.md      # 0 error；W_ARCH_PLANNED_MATERIALIZED 只应多 code_bundle 一条
```

## 自评审（P0/P1/P2 清零才写回执）

`py scripts/review.py --prompt-file <你的 review 任务书> --out dispatch/DRW-0024/T01/review-rN.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`

## 回执 `dispatch/DRW-0024/T01/report.md`

结论；改了哪些文件（逐个列，含 `review.py`/`submit.py` 的净行数变化）；C-01 的真红证据（断言信息）；
C-02/C-03 命令+退出码+关键输出；确定性重建的字节证据（两次 build 的 sha256）；定位同一制品的证据；
`review run` 与 `accept_code` 共用重验的证据（同一函数的调用点或同一断言）；自评审轮次与最终结论；
未做/不确定项。最后一行写 `STATUS: done` 或 `STATUS: propose`。

## 督导裁定一（先读 dispatch/DRW-0024/T01/ruling-1.md）

1. **授权**改 	ests/test_worker_contract.py、	ests/test_agents_config.py、	ests/test_review_channel.py 三个文件：
   只准把裸文件夹具迁移到 code-bundle 清单，原命令与断言保留；不许删用例、不许放宽断言。
2. 这三个路径没进图 rev1 的 modified（图已注册），授权凭据就是裁定一；补齐挂账到下一次自然升版，不用你管。
3. 其余授权集不变：src/codist/code_bundle.py（新）、	ests/test_code_bundle.py（新）、src/codist/review.py、src/codist/submit.py。