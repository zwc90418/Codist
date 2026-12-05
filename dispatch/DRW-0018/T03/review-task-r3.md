# DRW-0018 / T03 自评审任务（r3）

你是只读评审者。仓库 `F:\codist`，评审 **DRW-0018 / T03「@7 升为首次注册强制版本」** 的 **r3**。
先读 `codex-r1.md`、`codex-r2.md`，逐条核对 r2 的 5 条 finding 是否成立/已处置；
再按 P0/P1/P2/P3 给结论（每条 `file:line` + 修法），最后 `可收/不可收`。
**不要跑测试套件。**

## 1 r2 findings 与本轮处置

### P2-1（c3 仍替换五项检查器）→ 已改为真实六项全链

- `tests/test_m5c_rules.py` `SchemaPromotion.test_c3` 不再用 `all_checkers()` / `make_root`，改为：
  - `_clean_at7_root()`（M5B 的真实临时根：注册 PRD、review record、测试 ARCH、里程碑、dry-run）；
  - 取其 @7 正例块降为 `@6`、移除 `do` 键、重签 `confirmation.drawing_hash`；
  - `add_event` + `add_registry` 预置“已注册 @6”，`write_dry_run` 重写干跑记录；
  - `drawing.check_file(path, root=root)` **不替换任何检查器**，断言 `[]`；
  - `Ledger.verified_events()` 前后条数相等（幂等重放不追加）。
- 实跑：`py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c3` exit 0；`tests.test_m5c_rules` 17 tests exit 0。

### P2-2（RUN6 必须重新生成）→ 不能由 worker 完成，转督导派工

- r2 的判定成立：规则侧复验（`run6-check.log`：同一 RUN5 输出图，exit 0、0 block、14 warning）
  无法验证“新 skill 的生成过程”，且 `--stage list` 不经过首次注册门。
- 从头重跑需要：新沙箱（`E:\`）、`dispatch/RUN6` 写入、一次 agent 生成；这些均越出 T03
  允许路径（prompt 只允许 `dispatch/DRW-0018/T03/` 等）。按任务书硬规矩，worker 只能
  `propose(repair)` + 文件清单，不能自行开新派工。
- 当前处置：`receipt.md` §5/§6 明确写为**未闭环的督导裁决项**，不把 REQ-126 标成完整验收；
  `report.md` 把它列为需要督导裁决/续作的第一项。

### P2-3（`drawing_codes.py` 越界）→ 维持追认请求

- 两行 fix 文案同步是投影测试（`tests/test_drawing_codes_have_fix.py:85`）的硬约束；
  撤回会让 docs 与常量漂移、或新增 2 条失败。
- 已在 `receipt.md` §5/§6 写 `propose(repair)` + 精确文件/行；请判定是否接受“先同步、后追认”。

### P3-1（收据未更新到 r2）→ 已更新

- 证据改为 `evidence-r3.txt` / `full-suite5.log`；c3 描述改为 `check_file` 真实六项链；
  保留样本计数改为 **8 个 py 文件 / 23 处**（`test_m5c_rules.py` 7 处）；137 文件 = 25 图纸/候选 + 20 dry-run。

### P3-2（警告解释过大）→ 已限定

- `receipt.md` RUN6 段改为：14 条 `W_ORDER_DECLARED_ONLY` 逐条对应 **T02–T06 的具体
  `depends_on` 边缺匹配 `consumes`**；图中入口与 T08 确有 `consumes`，不是“全图都没写”；
  该警告只证明声明证据不足，不自动证明执行顺序错误。

## 2 本轮证据（全部实跑）

| 命令 | 退出码 | 摘要 |
|---|---|---|
| `py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c1`…`test_c5` | 0×5 | 每条 1 test OK |
| `py -m unittest tests.test_m5c_rules` | 0 | 17 tests OK |
| `py -m codist.drawing check drawings/DRW-0018.md --stage list` | 0 | pass |
| `py -m codist.drawing check drawings/DRW-0017.md --stage list` | 0 | pass（已注册 @6 不回溯） |
| RUN6：`py -m codist.drawing check E:\codist_run5\drawings\DRW-0001.md --stage list --root E:\codist_run5` | 0 | 0 block / 14 warning |
| 全量 `py -m unittest discover -s tests -t .` | 1 | 2494 tests；仅任务书注明的既有失败 |

原始输出：`evidence-r3.txt`、`run6-check.log`、`full-suite5.log`。

## 3 请判定

1. P2-1 是否真的闭环（真实六项、无替换、过 register_check、幂等）。
2. P2-2 / P2-3 是否接受“worker 已尽到 propose、等待督导裁决”的状态；若仍判不可收，
   请明确这是**无法在 T03 允许文件内闭环**的阻塞，而不是判据/实现缺陷。
3. 是否还有 P0/P1/P2；P3 请列出但不阻断。

收据：`dispatch/DRW-0018/T03/receipt.md`；report：`dispatch/DRW-0018/T03/report.md`。
