# toolfix-b9 · 增量复审（r5–r8，判据 N1–N7）

只读评审。**不改文件、不写 Git、不碰账本**。允许 `git diff`/`git status`、读文件、纯内存调用、跑单个用例。

## 对象

`dispatch/M10/toolfix-b9/` 的 r5–r8 四轮改动。完整报告：`report-r5.md`、`report-r6.md`、`report-r7.md`、`report-r8.md`。
起因是收尾评审 `carbon-final.md`（36 行）判 fail：P0×2、P1×4、P2×1。r5 修那七条；r6–r8 修「只有跑全仓套件才看得见」的五个回归。

需要重点看的文件（其余 75 个测试文件只是夹具迁移，r1–r4 已审过）：

| 文件 | r5–r8 改了什么 |
|---|---|
| `src/codist/registration_transaction.py` | 铸币口收进 `_Transaction._commit`；`_check_binding` 绑 payload 身份字段；drawing 的 `legacy_required` 自己算 |
| `tests/registration_support.py` | 夹具改为伪造历史字节（不再借用生产许可） |
| `src/codist/ledger_core.py` | 新增 `revocation_refs`（唯一撤销解析）、`DRAWING_TASK_IDS`/`DRAWING_JSON_HASH` 常量、`validate_append_at` |
| `src/codist/ratchet_inputs.py` | `_segments()` 容忍「只有锁文件的空账本」 |
| `src/codist/grant.py` / `supervisor_queue.py` | 两者都改为导入 `revocation_refs` |
| `src/codist/milestones.py` | confirm 时钟：`max(--now, 锁内)` 判门、入账用锁内时点 |
| `src/codist/drawing.py` / `drawing_rituals.py` | `today` 注入恢复；`verify_signed_source` 派生校验；完整重放短路 |
| `src/codist/codes.py` / `drawing_codes.py` / `review_record_gate.py` | 三枚码从 PRD 表迁到正确的表 |
| `docs/DRAWING-CODES.md` | 补三行码表记录（督导手改） |

## 判据

**N1 铸币口唯一**：`src/` 里 `_registration_permit.set(` 只能出现在 `registration_transaction.py`；模块级 `_append_with_permit` 必须已不存在；测试能证明这件事（找那个源级扫描用例，确认它真会红——例如临时把 set 调用复制到别处）。
**N2 payload 绑定**：`_check_binding` 是否真能拒四种矛盾——`task_ids` 越界、`json_hash` 不符、`object.id` 与 payload id 不符、`rev` 不符；不许只比主摘要。
**N3 空账本容忍没有副作用**：`_segments()` 的新分支必须仍拒「`HEAD.json` 或 `archive/` 存在却缺 `current.jsonl`」；且不能让「目录里有其它残留文件」被当成空账本。
**N4 时钟**：`--now` 合法时门拿 `max(claimed, 锁内)`；缺 `--now`/非 ISO 时**原样**交给门（不得替换成锁内时点）；事件 `at` 恒为锁内时点。特别检查：有没有哪条路径能让 `--now` 把判定窗口往回拨。
**N5 `today` 注入**：`check_file` 在 `today` 非空时必须保留调用方日期（RUN-DEBT 判定日），不得再与锁内时点做一致性检查而抛 `ValueError`；同时不能因此让写路径的判定日被改写。
**N6 码表**：`codes.py` 的 `CODES` 恰好 35 条且全部以 `E_` 开头；三枚码在 `drawing_codes.py`；`docs/DRAWING-CODES.md` 三行与码表一致（码名、fix、归属）。
**N7 没有靠削断言换绿**：`tests/test_registration_r4.py`、`tests/test_audit_impact_grant_gate.py`、`tests/test_audit_impact_channel.py`、`tests/test_arch_v4_gates.py` 的**断言强度**有没有被放宽（把精确比对改 `assertTrue`、删掉反例、删 `assertIn` 的码）。抽查这四份＋`tests/test_milestones_confirm.py` 的新增断言是否真的锁住「回拨被拒」。

## 已知的、不要当缺陷报

- `tests/test_contract_e2e.py` 很重（整仓拷贝 + 16 次子进程），本轮单独跑，不在这次判据内。
- supervisor 八套是**既有红**（26F+2E，与 `git archive HEAD` 基线逐条同名），不是本轮回归。
- `arch check` 的两条告警（`W_ARCH_PLANNED_MATERIALIZED`、`W_ARCH_BUDGET_UNCALIBRATED`）是收口前预期，`registration_transaction` 转正安排在本轮之后。

## 交回

逐条给结论 + `文件:行` 证据；不通过的给**最小修法**（不要提大改架构）。最后一行 `VERDICT: pass | fail`，fail 时列 P0/P1 清单（P2 单列）。
