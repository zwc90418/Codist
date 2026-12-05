# DRW-0004 rev6 独立评审任务（A①-7，第 5 轮）

你是独立评审者。**只读**，不跑测试套件，不改任何文件，不用 Git。仓库根是 `F:\codist`。

第 4 轮（`dispatch/A1-DRW-0004/codex-r4.md`）结论 fail，3 条 finding；本轮已改：

- **F-02（损坏账本 fail-open）**：`ownership._settled_sources` 区分“没有账本文件”（兼容夹具，不过滤）
  与“账本文件存在但不可验证”（返回空集，fail-closed）。`ac92_probe.py` 增加损坏 `HEAD.json` 下
  `owner_of` 仍判 `E_OWNER_DUPLICATE` 的反例。
- **F-10（root 未传递）**：`owner_of` 的 root 现在沿 `judge_file` → `_global_owner_drift`、
  `declaration_issues` → `_check_created_global`、`scope_drift.judge` → `scope_drift.check` 传递；
  `ac92_probe.py` 增加“目标 root 有 `milestone.closed` 时移交生效”的反例。
- **F-11（ownership.py 未入合同）**：T03 增补 `src/codist/ownership.py` 交付物（REQ-73 回指、
  `infrastructure{owner,reason}`），生成脚本同步；21 步与 C-02 已重跑。

## 对象

- `drawings/DRW-0004.md`：`codist/drawing@7`、`revision=6`、`drawing_hash=6de2cad78e0d517319cd120ee1852ca8574cb66ec4540a40803221f88491dbb4`，pin PRD-0001 rev33 / ARCH-0001 rev19。
- `dispatch/DRW-0004/dry-run.md`（末段是第 4 轮定稿 hash 与重跑说明）、`dispatch/A1-DRW-0004/run/dryrun/`。
- `dispatch/A1-DRW-0004/codex-r1..r4.md`、`tools/ac92_probe.py`、`tools/ac94_probe.py`、`tools/build_rev6.py`。
- `src/codist/ownership.py`、`drawing.py`、`dispatch.py`、`closure.py`、`closure_model.py`、`scope_drift.py` 的本轮改动。
- `tests/test_drawing_lifecycle.py`、`test_expect_code.py`、`test_owner_handover.py`、`test_event_payload_shapes.py`。
- `arch/ARCH-0001.md` 的 `modules`/`layers`；`prd/PRD-0001.md` 的 REQ-39/73/74/75 与 AC-55/92/93/94。

## 要判什么

1. **F-02 / F-10 / F-11 是否真正关闭**：fail-closed 分支是否只在“账本存在且不可验证”时触发；
   root 是否沿所有全局属主调用链传到 `owner_of`，cwd 与 root 不同时是否按目标仓库判；
   `ownership.py` 交付物是否覆盖实际改动且 REQ 回指正确。
2. **`@7` 迁移**：步骤三件套、交付物索引、wiring 负例码、created 覆盖、入口/模块可达；
   没有删除/改弱既有断言、case、交付物、scope。
3. **生产改动风险**：`_settled_sources` 是否误伤没有 milestone 的合成夹具；损坏账本是否会让
   正常注册/检查意外全红；`close_drawing` 收口任务门是否只对有收口任务的图生效；
   `dispatch.once` 收口门与重开顺序；`expect_code` 未声明分支。
4. **上游 pin 与签名**：PRD rev33 / ARCH rev19 与机器块、账本一致；`drawing_hash` 与
   `confirmation.drawing_hash` 一致；`confirmation.at` 晚于 dry-run mtime。
5. **新引入的 P0/P1/P2**。

## 输出

- 第一行 `CONCLUSION: pass` / `pass-with-notes` / `fail`；
- 然后 `FINDINGS: N`；
- 每条 finding 用表格：`severity | id | path:line | 证据 | 为什么 | 怎么修`；severity 只用 P0/P1/P2/P3；
- 没有 finding 就写 `FINDINGS: 0`，不要凑数；
- `NOTES:` 可写非阻断说明。

不要运行 `unittest` / `pytest` / 任何写盘命令；不要用 Git；只读文件、`--help` 与文本检索。
