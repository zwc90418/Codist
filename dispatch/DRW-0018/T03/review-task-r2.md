# DRW-0018 / T03 自评审任务（r2）

你是只读评审者。仓库 `F:\codist`，评审 **DRW-0018 / T03「@7 升为首次注册强制版本」** 的 **r2**。
**不要跑测试套件**。先读 `dispatch/DRW-0018/T03/codex-r1.md`（你上一轮的结论），逐条核对
本轮处置是否成立；再按 P0/P1/P2/P3 给结论（每条 `file:line` + 修法），最后 `可收/不可收`。

## 1 r1 findings 与本轮处置

### P2-1（c3 入口假阳性）→ 已改

- r1：`validate_machine` 不调用 `register_check`，且 `_promotion_block` 缺 `architecture.arch` 会结构短路。
- 现在 `tests/test_m5c_rules.py::SchemaPromotion.test_c3`：保留直接 `register_check` 断言后，追加
  **`drawing.check_file` 全链**用例：
  - 取 `tests.test_check_registry.registered_block()`（真实 PRD/ARCH/milestone 根的同源夹具），
    把 schema 降为 `@6`、移除 @7 才登记的 `do` 键、按降级后的块重签 `confirmation.drawing_hash`；
  - `add_event` + `add_registry` 造“已注册 @6”，`write_block` 写盘；
  - `drawing.check_file(path, root=root)`（六项检查器不替换）断言 `[]`；
  - `Ledger(root).verified_events()` 前后条数相等（幂等重放不追加注册事件）。
- 注意：`check_file` 的第 694–696 行结构短路仍存在，但本用例的结构门是过的（@6 块、有 pin），
  且 `register_check` 在 `check_file:972` 真被调用；请核对这一路径。

### P2-2（RUN6 收据缺失）→ 已补规则侧收据，边界请裁定

- 采用 RUN5 冻结沙箱 `E:\codist_run5` 与 RUN5 的 agent 输出图 `drawings/DRW-0001.md`
  （@7，8 任务 / 89 步 / 43 交付物），只换当前规则与工具，`--stage list` 只读：
  - `py -m codist.drawing check E:\codist_run5\drawings\DRW-0001.md --stage list --root E:\codist_run5`
    → **exit 0**，0 条 `E_*`，14 条 `W_ORDER_DECLARED_ONLY`（warning，逐条可解释：该图
    `depends_on` 只有声明顺序、确实没写 consumes）。
  - RUN5 阻塞的 `E_CREATED_COVERAGE 79`、`E_TECH_SUBSET 143` 已由 T01/T02/T03 消掉。
  - 输出原文：`dispatch/DRW-0018/T03/run6-check.log`；方法：`receipt.md` §1 RUN6 小节。
- 边界：这是**同一输出图的规则侧复验**，没有再派 agent 用新 skill 从头生成。
  重新生成要新沙箱（`E:\`）与 `dispatch/RUN6` 写入，越出 T03 允许路径；已在 `receipt.md` §5/§6
  列为督导裁决项。请判定：这份规则侧 RUN6 是否满足 REQ-126 的收据要求，还是必须新派实验。

### P2-3（`src/codist/drawing_codes.py` 越界）→ 保留，待督导裁决

- 只改 2 行 fix 文案（`E_SCHEMA_UNSUPPORTED`、`E_CHECK_MISSING`），原因是
  `tests/test_drawing_codes_have_fix.py::test_document_is_a_projection_of_the_constants`
  逐字比对 docs/DRAWING-CODES.md 与常量；只改 docs 会新增 2 条失败。
- 已在 `receipt.md` §5/§6 写 propose(repair) 与文件清单，请判定技术必要性是否成立、
  是否接受“先同步、后追认”。

### P3（迁移数量表述）→ 已改

- `receipt.md` §2.3 改为「137 个文件，其中 45 个 `.md` = 25 个图纸/候选稿 + 20 个 `dry-run.md`」。

## 2 本轮证据（全部实跑）

| 命令 | 退出码 | 摘要 |
|---|---|---|
| `py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c1` | 0 | 1 test OK |
| `...test_c2` | 0 | 1 test OK |
| `...test_c3` | 0 | 1 test OK（含 check_file 全链 + 幂等） |
| `...test_c4` | 0 | 1 test OK |
| `...test_c5` | 0 | 1 test OK |
| `py -m unittest tests.test_m5c_rules` | 0 | 17 tests OK |
| `py -m codist.drawing check drawings/DRW-0018.md --stage list` | 0 | pass |
| `py -m codist.drawing check drawings/DRW-0017.md --stage list` | 0 | pass（已注册 @6 不回溯） |
| RUN6：`py -m codist.drawing check E:\codist_run5\drawings\DRW-0001.md --stage list --root E:\codist_run5` | 0 | 0 block / 14 warning |
| 全量 `py -m unittest discover -s tests -t .` | 1 | 2494 tests；仅既有失败 `test_real_root_with_real_record_has_zero_findings`（任务书已注明） |

原始输出：`evidence-r2.txt`、`run6-check.log`、`full-suite4.log`。

## 3 请重点核对

1. c3 新用例是否真的经过 `register_check`（`drawing.py:972`）且断言了幂等；是否有“结构短路后什么都没证明”的残留。
2. RUN6 规则侧收据的边界说明是否诚实、是否足以支撑 REQ-126；警告是否都能解释成真缺陷。
3. 保留 @6 样本（8 个 py 文件 22 处 + 3 个只读夹具图纸）是否仍是最小必要；`upgrade_to_v7` 有没有伪造与测试语义相关的事实。
4. `drawing_codes.py` 两行同步是否可收。
5. 是否还有 P0/P1/P2；P3 请列出但不必阻断。

收据：`dispatch/DRW-0018/T03/receipt.md`。上一轮：`codex-r1.md`。
