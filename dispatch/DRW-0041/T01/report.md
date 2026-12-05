STATUS: ready-for-review

# DRW-0041/T01 施工报告（Dispatch `D-dda81180d03144b2843f5ccc3f564d2d` / Run `8fabcfc41f794062949c8c3456999c59`）

## 1. 结论摘要

- **本轮收尾状态**：本派发完成第 1 轮独立代码评审，最终报告 `reviews/D-dda81180d03144b2843f5ccc3f564d2d.json` 结论为 **`pass-with-notes`**（三透镜 `arch`/`biz`/`break` 全部 `accepted`，`trace_coverage = "verified"`，`codist.review check` 返回 `records=ok`，`review_schema.check_release_basis` 返回空列表；**0 P0、0 P1**、2 条非阻断 P2 提示 `F-01`/`F-02` 供督导登记或下游跟进）。待督导按账本与证据复核验收（本会话不宣布验收）。
- **核心交付实现**（`REQ-179`、`AC-205`、`EP-01`、`W-01`）：
  - **修改 `src/codist/supervisor_authority.py`（`domain` 层，`400 / 400` 行，零 IO / 零墙钟 / 零 `service`/`io`/`cli` 导入）**：
    1. 将 `src/codist/supervisor_authority.py:178-183` 原 `_effective_amend_budget` 的 `capability_ref` 判定从仅查非空字符串收紧为 `_is_valid_prd_auth(p.get("capability_ref"))`（严格匹配 `^operator@[^:\s]+:\S.*\Z` 且拒 `\r`/`\n`/`\0`）；
    2. 暴露公共权威读者 `effective_amend_budget(ordered, drawing_id, *, now=None)`，保留 `_effective_amend_budget = effective_amend_budget` 同对象别名确保单一权威零双实现，并在 `AuthorityPolicy._eval_repair_amend`（`src/codist/supervisor_authority.py:345`）直接调用 `effective_amend_budget(ordered, drw_id)`；
    3. 公共入口对非序列 `ordered`、非法 `drawing_id`（不匹配 `^DRW-[0-9]+\Z`）及无时区 `now` 统一抛出 `AuthorityError(E_FIELD_OUT_OF_RANGE, ..., "input_error")`，并按 `seq` 排序、校验 `actor.role in ledger_core.allowed_roles("operator.override")` 与带时区 `at`，无旁路且未放宽任何四禁区/冻结字段/预算门禁；通过合并顶部 `import`/常量赋值腾出 5 行，未删任何现有判据。
  - **新建 `tests/test_supervisor_amend_budget.py`（`477` 行）**：交付 `BudgetAuthority` 四项用例（红转绿用例 `test_invalid_capability_ref_does_not_raise_budget`、正例 `test_valid_operator_capability_still_raises_budget`、多类无效授权/反向伪造/跨图/非 `int`/`bool`/伪造角色/未来事件/通配符用例 `test_invalid_override_variants_and_reverse_spoof_ignored`，以及 `W-01` 负例 `test_invalid_inputs_fail_closed_with_field_out_of_range`）。
  - **追加 `tests/test_supervisor_authority.py`（`3,619` 行）**：在文件末尾追加 `AmendBudgetAuthority.test_effective_amend_budget_valid_invalid_and_converge_parity` 覆盖有效/无效授权串及与收敛守卫双入口同值断言；既有 AC-204 全部用例零改动。
  - **只读回归跑道零改动**：`tests/test_supervisor_converge.py` 与 `tests/test_supervisor_judge.py` 一行未改，原样纳入 `C-04` 全绿。
- **行数与模块约束核对**：
  - `src/codist/supervisor_authority.py`（`domain` 层）：**`400` 行**（上限 `<= 400`，`codist.arch check` 0 findings）
  - `tests/test_supervisor_amend_budget.py`：**`477` 行**
  - `tests/test_supervisor_authority.py`：**`3,619` 行**

---

## 2. 注册门与架构检查证据

### 2.1 红步骤证据表（严格六列，红证在首次源码修改前采集并原样保留）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_amend_budget | 1 | run/01-C-01.out | e7ff1699bea8cf236753d764b4037ee3827652954f8297fb7f99debc38597632 |

> 红证说明：`dispatch/DRW-0041/T01/run/01-C-01.out`（`692` 字节，mtime `1795871718.78` 严格早于 `src/codist/supervisor_authority.py` mtime `1795871803.19`，以 `AssertionError: 9 != 3 : invalid capability_ref must not raise amend budget (got 9)` 失败）原样保留并镜像至 `run/workers/8fabcfc41f794062949c8c3456999c59/01-C-01.out`，字节哈希完全一致。

### 2.2 全部注册门与架构检查汇总（`run/workers/8fabcfc41f794062949c8c3456999c59/gate-results.json`）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_amend_budget | 1 | run/01-C-01.out | e7ff1699bea8cf236753d764b4037ee3827652954f8297fb7f99debc38597632 |
| C-02 | green | {python} -m unittest tests.test_supervisor_amend_budget | 0 | run/02-C-02.out | 223e06d17dfb6c32bd67ca7c62b915cb03e0a1189bad193f723662e346b75b55 |
| C-03 | green | {python} -m unittest tests.test_supervisor_amend_budget | 0 | run/03-C-03.out | 4a203f958ef9d765ff1f89816631e1bdf553b4acf1d56449f1d10ad92bb46ff3 |
| C-04 | green | {python} -m unittest tests.test_supervisor_authority tests.test_supervisor_converge tests.test_supervisor_judge | 0 | run/04-C-04.out | c87b110286c0957b69ea69f880cbe7fb6b4195b3b4e58455f63961afde60b41a |
| ARCH | check | {python} -m codist.arch check arch/ARCH-0001.md --root . --json | 0 | run/05-arch-check.out | f68bc17bb858523754c63d8b15fd54d433ffb27fbbcdf90dfb0b1946dee7381a |

> `C-04` 跑通全部 24 项用例（含 `AC-205/c1`–`AC-205/c5`、`AC-204` 全套与 `test_supervisor_judge` 全部判断接口用例，0 失败）。

---

## 3. 受审束与独立代码评审轨迹

- **最终受审束（Round 1，评审后零改动，字节绑定完好）**：
  - `dispatch/DRW-0041/T01/task.diff`：`33,293` 字节，SHA-256 `9964916a81eb87a71db1cd8659e33393e5f79dfaa3be858ffde4b4c2ab39d7e8`
  - `dispatch/DRW-0041/T01/code-bundle.json`：`2,979` 字节，SHA-256 `a68bd31d4dbf5a1d613a17cb7845f8b007cd6c68778e2362cab229cd8a445068`（`changed = ["src/codist/supervisor_authority.py", "tests/test_supervisor_amend_budget.py", "tests/test_supervisor_authority.py"]`，`undeclared = []`）
  - `run/workers/8fabcfc41f794062949c8c3456999c59/gate-results.json`：`589` 字节，SHA-256 `467c325f6c870a63126ff15452e4612427ac37c5081aaf502a6d945f1ae0637`
- **独立评审记录（带 `+08:00` 时区 `--at`，`codist.review check` 返回 `records=ok`）**：
  - Round 1（`baseline`，`at="2026-11-28T21:20:40+08:00"`）：`reviews/D-dda81180d03144b2843f5ccc3f564d2d.json`（`12,887` 字节，SHA-256 `21f21825650c7e9bcbb9e8989f8a3e48d2967cda382539220589815a5e87d766`）— **`pass-with-notes`**（**0 P0、0 P1**、2 条非阻断 P2 `F-01`/`F-02`；三透镜 `arch`/`biz`/`break` 全部 `accepted`；`code_bundle.verify_bundle(..., report_input=rep["input"])` 与 `review_schema.check_release_basis(rep)` 均通过），日志 `run/06-review-run-1.out`（SHA-256 `5b2dffb96ac21fa34f513e9f216ed04d184d63e32b8d2d86fcb03c7e91468151`）/ `run/07-review-check-1.out`（SHA-256 `849be324e40a2ae6fabdd7f072433c9029e1c5ae289ee075144e8c08f89d7a00`）。

---

## 4. 非阻断 P2 提示记录（供督导登记 `P2-DEBT` 或下游 `DRW-0029/T05` 收口）

| ID | 级别 | 位置 | 摘要 | 说明 |
|---|---|---|---|---|
| `F-01` | P2 (open) | `tests/test_supervisor_amend_budget.py:342` | 严格非法授权串（前导空格/`\r`/`\0`）当前仅断言权威读者；收敛层旧实现 `_override_int` 先 `_s()` 再正则匹配，对前导空格样本返回 9 | `src/codist/supervisor_converge.py` 在本图禁写集内，按图设计由 `DRW-0029/T05` 下一轮切换调用 `supervisor_authority.effective_amend_budget` 并删除 `_sanitize_overrides` 后即可对全部严格样本双向同值 |
| `F-02` | P2 (open) | `src/codist/supervisor_authority.py:181`（根因在 `_ordered_events` 第 88 行） | 传 `now` 且事件 `actor.role` 为不可哈希对象（如 `list`/`dict`）时，`_ordered_events` 第 88 行直接查 `frozenset` 成员会抛出 `TypeError`，而非跳过无效事件 | 既有 `_ordered_events` 在做 `a.get("role") not in ledger_core.allowed_roles(et)` 前可补 `type(r := a.get("role")) is not str` 守卫（供督导登记债项或后续顺手收口） |

---

## 5. 纪律核对

- 仅修改/新建本任务声明写集内文件（`src/codist/supervisor_authority.py`、`tests/test_supervisor_amend_budget.py`、`tests/test_supervisor_authority.py`）及本任务运行产物（`dispatch/DRW-0041/T01/*`、`run/workers/8fabcfc41f794062949c8c3456999c59/*`）；`reviews/D-dda81180d03144b2843f5ccc3f564d2d.json` 仅由 `codist.review run` 生成。
- 零触碰任何禁写集文件（`.codist/agents.json`、`.git/**`、`arch/**`、`dispatch/**/dry-run.md`、`drawings/**`、`ledger/**`、`prd/**`、`reqdiscuss/**`、`run/supervisor/**`、`src/codist/supervisor.py`、`src/codist/supervisor_converge.py`、`src/codist/supervisor_judge.py`、`src/codist/supervisor_wake.py`、`tests/test_supervisor_converge.py`、`tests/test_supervisor_judge.py` 均未改动）。
- 报告在最终评审落盘后单次写出；评审后未改动任何源码或测试文件；未执行任何 Git 写操作；未修改账本/注册表；未启用宿主 Goal / 自循环；未宣布验收。
