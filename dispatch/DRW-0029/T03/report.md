STATUS: ready-for-review

# DRW-0029/T03 施工报告（Dispatch `D-33595e519efb41369de7d2d20e109a92` / Run `396ccb91bac64220a5d8b6ce72156b47`）

## 1. 结论摘要

- **本轮收尾状态**：本派发完成第 1–3 轮独立代码评审，最终报告 `reviews/D-33595e519efb41369de7d2d20e109a92-r3.json` 结论为 **`pass-with-notes`**（`check_release_basis` 0 阻断、`codist.review check` 返回 `records=ok`；**0 P0、0 P1**、2 条非阻断 P2 提示 `F-11`/`F-12` 供督导登记或后续跟进）。待督导按账本与证据复核验收（本会话不宣布验收）。
- **前置两项遗留（上棒 R3 `F-10` P1 / `F-11` P2）与本棒新增发现全闭环**：
  - 注：上棒遗留 `F-10`（`src/codist/supervisor.py:262`）与 `F-11`（`src/codist/supervisor.py:272`）实际位于 `src/codist/supervisor.py`（授权声明 `declarations.modified` 明确包含该文件且上限 `<= 400` 行）。本棒先腾再增完成全部修复并将 `src/codist/supervisor.py` 压降至 **`397 / 400` 行**，`src/codist/supervisor_authority.py` 保持 **`400 / 400` 行**。
  - **原 `F-10`（P1）+ 本棒 `F-01`/`F-02`/`F-04`/`F-08`（P1）+ `F-09`（P2）**：在 `src/codist/supervisor_authority.py` 落地纯域校验器 `verify_journal_entry`（零 IO），在 `committed` 重放与 `pending` 恢复任何写操作前统一校验：`result_base` 与 `record`/`decision`/`allowed`/`ok`/`input_hash` 的完整派生一致性、`ops_data`/`ops_level`/`ops_event` 与三层载荷完全一致、`journal.at`/`record.at`/`decision.at` 按带偏移时间点一致（兼容生产 CLI 默认 UTC 时钟与 `+08:00` 记录）、以及 `snap_seq <= base_seq <= head_seq` 且 `(snap_seq, base_seq]` 内事件严格晚于裁决时刻（防合法范围内前移 `base_seq` 重复追加）；`committed` 重放同时校验 `ops_entry.at == _format_iso(rec_at)` 与完整 `ops_entry.data`；不符立即抛 `/journal conflict` 且零写入。
  - **原 `F-11`（P2）+ 本棒 `F-06`（P2）**：首次提交预检改为按最坏 18 位序号宽度 `max(base_seq + len(planned), 10**18 - 1)` 为 `sim_ops` 与最终 `committed` journal 预留容量，且 `pending` 恢复在补写账本/ops 前先干跑匹配并按真实 `pred_seqs` 复检 `ops_log.max_bytes` 与 `MAX_REVIEW_REPORT_BYTES`；C-02 新增同键 `seq 8 -> 9 -> 10` 跨十进制位数边界测试（先验证按 `seq=9` 可装下但按预留宽度前置拒写，再验证安全上限崩溃后跨 `seq=9` 恢复至 `seq=10` 落盘并一致重放）。
  - **本棒 `F-03`（P1）**：非代码 `@2` 评审报告验收在 `supervisor_authority._eval_accept_review` 与 `supervisor._load_verified_review` 双层强制绑定 `report.input.artifact.id == request.target`（且不与显式 `drawing_id`/`prd_id`/`arch_id` 冲突），拦截跨图纸/跨制品复用通过报告。
  - **本棒 `F-05`/`F-10`（P2）**：`AdjudicationRecorder.plan(..., idempotency_key=idem)` 在全部 5 类计划事件的 `payload["reason"]` 前缀持久写入操作身份标签 `[op:<sha256(idem)[:16]>] `，并彻底移除跨兄弟 `adj-*.json` 目录扫描：即便两笔同内容同时间戳操作同时处于 `pending`（尚无 `ops` 也无 `committed`）且存在损坏的无关兄弟 journal，双方恢复亦互不抢占账本序号、互不阻断。
  - **本棒 `F-07`（P3）**：`supervisor._parse_positive_int` 改为先去前导零再校验 `<= 18` 位有效数字，恢复 `run`/`wait`/`logs` 对长前导零正整数（如 18 个零加 `1`）的兼容性。
- **行数与模块约束核对**：
  - `src/codist/supervisor.py`（`cli` 层）：**`397` 行**（上限 `<= 400`）
  - `src/codist/supervisor_authority.py`（`domain` 层）：**`400` 行**（上限 `<= 400`，零 IO / 零墙钟 / 零 `service`/`io`/`cli` 导入）
  - `tests/test_supervisor_authority.py`：**`3,571` 行**

---

## 2. 注册门与架构检查证据

### 2.1 红步骤证据表（严格六列，文件名与回执哈希一一对应）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_authority.LedgerView.test_adjudication_rebuilds_l1_to_l3_normal_and_l4_on_close_with_debt | 1 | run/01-C-01.out | f596b8bf657b839eb28239f2466167ab4e5546ed7b5e26da7c69a03f43ce3add |

> 红证说明：`dispatch/DRW-0029/T03/run/01-C-01.out`（`841` 字节，mtime 早于实现文件）原样保留并镜像至 `run/workers/396ccb91bac64220a5d8b6ce72156b47/01-C-01.out`，字节哈希完全一致。

### 2.2 全部注册门、整模块回归与架构检查汇总（`run/workers/396ccb91bac64220a5d8b6ce72156b47/gate-results.json`）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_authority.LedgerView.test_adjudication_rebuilds_l1_to_l3_normal_and_l4_on_close_with_debt | 1 | run/01-C-01.out | f596b8bf657b839eb28239f2466167ab4e5546ed7b5e26da7c69a03f43ce3add |
| C-02 | green | {python} -m unittest tests.test_supervisor_authority.LedgerView.test_adjudication_rebuilds_l1_to_l3_normal_and_l4_on_close_with_debt | 0 | run/02-C-02.out | 4753519cb8d1dfd018ed3779b98f5c241481c6c277723c7a826126f92759f571 |
| C-03 | green | {python} -m unittest tests.test_supervisor_authority.Denied.test_no_self_signed_review | 0 | run/03-C-03.out | fcef124981ec880a78233b5b4839110b6ba4319aa64eeb9baa0d78c176576813 |
| C-04 | green | {python} -m unittest tests.test_supervisor_authority.Denied.test_supervisor_direct_code_edit_rejected | 0 | run/04-C-04.out | be41d040d80e8612894186377a4d38ebf482eb83033e5ca9de572a0c5ab2e218 |
| C-05 | green | {python} -m unittest tests.test_supervisor_authority.Allowed.test_authorized_prd_arch_neighbor_and_repair_exception | 0 | run/05-C-05.out | 5cdbffd31b7242c44d28acfa6df9d4c4c928766eb021c07f23aba7494e68479e |
| ALL | green | {python} -m unittest tests.test_supervisor_authority tests.test_supervisor_judge tests.test_supervisor_adhoc tests.test_supervisor_budget tests.test_supervisor_handover tests.test_supervisor_preview -v | 0 | run/06-unittest-all-authority.out | f4105a7f80024e9fc724b4c7b58c0a025bd14e7fa20ec622be925989ee85bc52 |
| ARCH | check | {python} -m codist.arch check arch/ARCH-0001.md --root . --json | 0 | run/07-arch-check.out | 49c58e9f99710bc82be4444ecb1644950c26f338ae80f7e1c66bcd7a6dac9523 |

---

## 3. 受审束与三轮独立代码评审轨迹

- **最终受审束（Round 3，评审后零改动，字节绑定完好）**：
  - `dispatch/DRW-0029/T03/task.diff`：`376,289` 字节，SHA-256 `932587d3b8ef43f10d9dd0b8bb2b3d87c4f9a761194abb4dfb64dc6fdc416fef`
  - `dispatch/DRW-0029/T03/code-bundle.json`：`3,994` 字节，SHA-256 `e520ab031196a4ded5577819fd65138c076158acd367e4008ac8b6c6e8d59644`（`changed = declared = ["src/codist/supervisor.py", "src/codist/supervisor_authority.py", "tests/test_supervisor_authority.py"]`，`undeclared = []`）
  - `run/workers/396ccb91bac64220a5d8b6ce72156b47/gate-results.json`：`956` 字节，SHA-256 `ea809f9c85c08930c89999651f05f5e34a5da7588bfb60daf89ef7a5f3453f4c`
- **三轮评审轨迹（均带 `+08:00` 时区 `--at`，`codist.review check` 均为 `records=ok`）**：
  - Round 1（`baseline`，`at="2026-11-28T18:41:34+08:00"`）：`reviews/D-33595e519efb41369de7d2d20e109a92.json`（SHA-256 `146efb998ad5039585ee7f917729c1667fa31f42355700b234654ab9320d1396`）— `fail`（4 P1 `F-01`–`F-04` + 2 P2 `F-05`–`F-06` + 1 P3 `F-07`），日志 `08-review-run-1.out` / `09-review-check-1.out`。
  - Round 2（`delta`，`at="2026-11-28T18:52:14+08:00"`）：`reviews/D-33595e519efb41369de7d2d20e109a92-r2.json`（SHA-256 `366e8404f1b787b4584d4f6018f2d58a262ac34ebcc8479edf38526f14ec093a`）— `fail`（`F-01`/`F-02`/`F-03`/`F-04`/`F-06`/`F-07` 全部核销 `resolved`；剩余 1 P1 `F-08` + 3 P2 `F-05`/`F-09`/`F-10`），日志 `10-review-run-2.out` / `11-review-check-2.out`。
  - Round 3（`delta`，`at="2026-11-28T18:59:25+08:00"`）：`reviews/D-33595e519efb41369de7d2d20e109a92-r3.json`（SHA-256 `54f18612153f72d5cf79ab0d0566c7252765eccd817e1accf2dc2a083742912d`）— **`pass-with-notes`**（`F-08`/`F-05`/`F-09`/`F-10` 全部核销 `resolved`；**0 P0、0 P1**；`check_release_basis` 无阻断），日志 `12-review-run-3.out` / `13-review-check-3.out`。

---

## 4. 非阻断 P2 提示记录（供督导登记 `P2-DEBT` 或后续收口）

| ID | 级别 | 位置 | 摘要 | 说明 |
|---|---|---|---|---|
| `F-11` | P2 (open) | `src/codist/supervisor_authority.py:399` | 无 `[op:...]` 标签的旧版按键 journal 升级后重放返回 `/journal conflict` | 本模块为 T03 首次合入，尚未发布生产按键 journal；若后续有跨版本兼容需求可在下一阶段增补无标签 committed 只读兼容 |
| `F-12` | P2 (open) | `src/codist/supervisor_authority.py:399` | 拒绝回执校验 `decision.ledger_events` 与 `planned` 时未比对除 `reason` 外的业务 payload 字段 | 可在后续由同一标签构造器对 `decision.ledger_events` 生成带标签预期 payload 后做整字典相等比较 |

---

## 5. 纪律核对

- 仅修改声明集合内文件（`src/codist/supervisor.py`、`src/codist/supervisor_authority.py`、`tests/test_supervisor_authority.py`）及本任务运行产物（`dispatch/DRW-0029/T03/*`、`run/workers/396ccb91bac64220a5d8b6ce72156b47/*`）；`reviews/D-33595e519efb41369de7d2d20e109a92*.json` 仅由 `codist.review run` 生成。
- 零触碰任何禁写集文件（`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reqdiscuss/**`、`docs/plan.milestones.json`、`src/codist/supervisor_wake.py`、`src/codist/ledger_view.py`、`src/codist/ledger_query.py` 等均未改动）。
- 报告在最终评审落盘后写出；未执行任何 Git 写操作；未修改账本/注册表；未启用宿主 Goal / 自循环；未宣布验收。
