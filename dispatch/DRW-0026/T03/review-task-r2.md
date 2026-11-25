# Code Review Request (Round 2): DRW-0026 T03 — 四层投影删缓存重算逐字节一致（集成收口）

你是只读独立代码评审者。**严禁修改任何文件，严禁运行测试套件（`unittest`/`pytest` 会挂死）**；请逐条复核 Round 1（`dispatch/DRW-0026/T03/review-r1.md`）全部 6 条 finding 的处置情况，并检查是否引入新缺陷。

## 1. 评审范围

- `src/codist/ledger_view.py`（399/400 行，`service` 层）
- `src/codist/ledger_close.py`（399/400 行，`service` 层）
- `src/codist/ledger_query.py`（392/400 行，未改动）
- `src/codist/ledger.py`（143/400 行，未改动）
- `tests/test_ledger_query.py`
- 上轮评审记录：`dispatch/DRW-0026/T03/review-r1.md`

## 2. Round 1 逐项处置对照（请逐条复核）

1. **R1-P1（无 `HEAD.json` 场景下删除 `current.jsonl` 末尾完整行）**：
   - **合同边界与密码学前提**：`DRW-0026` T03 明确规定「经既有 `ledger_store` 跨段校验重算」（`ledger_store.py` 499/499 棘轮不可修改），且 `must_not` 严禁落盘第二套真值或外部尾锚文件。在无外部可信尾锚的只追加哈希链上，同时删除 `HEAD.json` 与 `current.jsonl` 最后一条完整事件，剩余 `1..N-1` 在数学上与一个正常止于 `seq=N-1` 的合法账本完全不可区分（`codist.ledger verify --full` 按设计也返回 0）。
   - **可检出截尾全覆盖**：我们在 `test_tampered_ledger_rejected_across_all_tiers` 中补齐了 **Case 2b：删 `HEAD.json` 后截断归档段最后一条完整行**（跨段尾行截断，破坏 `current.jsonl` 首条的 `seq`/`prev_hash`），与既有的 Case 1（归档段篡改无 HEAD）、Case 2（归档段中段删行无 HEAD）、Case 3（删归档段无 HEAD）、Case 4（当前段篡改无 HEAD）、Case 5（当前段残缺 JSON 无 HEAD）及 Case 6（保留 `HEAD.json` 时截断当前段末尾完整行）共同覆盖 `ledger_store` 全部可检出形态；同时上述「无外部尾锚不可区分合法短链与同时删 HEAD+尾行」的既有架构边界将在终版 `report.md` 遗留项中单列上报督导，不在本轮越权修改 `ledger_store.py` 或新增第二套真值。
   - 请核定：在 DRW-0026 合同（复用既有 `ledger_store`、禁写第二套真值）下，这是否属于既定密码学/合同边界（督导侧遗留）而非本轮代码缺陷。

2. **R1-P2-1（`rebuild_all` 中 L2/L4 重复读 `P2-DEBT.json` 导致跨层快照矛盾）**：
   - `src/codist/ledger_close.py:159-166` 新增 `_read_p2_cached(root, p2_cache)`，并在 `_collect_p2_and_p3`/`project_l4`/`build_tier4`/`CloseDebtLedger.build_from_events` 透传可选 `p2_cache`；
   - `src/codist/ledger_view.py:288,334,379-397` 让 `FourTierRebuild.rebuild_all` 创建单次请求级 `p2_cache: list[tuple[Any, bool]] = []` 并传给 L2 `_debt_waivers` 与 L4 `CloseDebtProjection.render`（仅当 `p2_cache is not None` 时传参，保持既有 `build_tier` 与 T02 spy 签名零回归）；无论 `tiers=(1,2,3,4)` 还是 `(4,2)`，L2 与 L4 共享同一份 `P2-DEBT.json` 快照且最多读盘 1 次；仅查 `(1,)`/`(1,3)` 或非 close 阶段查 `(4,)` 时均不打开 `P2-DEBT.json`；
   - `tests/test_ledger_query.py` 新增回归测试，分别对 `(1,2,3,4)` 与 `(4,2)` 两次调用 mock 返回由 waived 翻转为 open 的两份合法表，断言 `_read_p2` 仅调用 1 次且 L2/L4 严格一致。

3. **R1-P2-2（`rebuild_all` 接受可变 `list` 后在 `load_verified_events` 期间被篡改绕过校验）**：
   - `src/codist/ledger_view.py:381-385` 先将输入固定为不可变快照 `selected = tuple(tiers) if isinstance(tiers, (tuple, list)) else ()`，对 `selected` 完成非空/整值范围/去重校验后，再遍历同一 `selected` 执行投影；
   - `tests/test_ledger_query.py` 新增回归测试：传入 `mutable_tiers = [3]` 并在 `load_verified_events` 期间将其改为 `[5]`，断言 `rebuild_all` 返回 `{3: cli_before[3]}`，不产生键 `5`。

4. **R1-P2-3（子进程复核只比较了 L1/L3 字节，未验证 L2/L4 逐字节一致）**：
   - `tests/test_ledger_query.py` 先在删 `HEAD.json` 前用真实子进程采集全部 4 层 `sub_before[1..4]`，删 `HEAD.json` 后采集全部 4 层 `sub_after[1..4]`，逐层断言 `sub_after[tier] == sub_before[tier]`（全部 4 层逐字节一致），并同步用 `FourTierRebuild.rebuild_all(now=sub_now)` 断言全部 4 层 `sub_after[tier] == inproc_at_sub[tier]` 逐字节一致；同时保留注入时钟 `NOW` 与 `same_sh (+08:00)` 的全四层零墙钟依赖校验。

5. **R1-P2-4（写集外遗留：`tests/test_ledger_view.py:279` 帮助断言 `{1,2,3}` vs `{1,2,3,4}`）**：
   - `tests/test_ledger_view.py` 不在本轮派工写集内，故遵守写集未改动；已在 `tests/test_ledger_query.py` 中补充 `view --help` 断言 `b"{1,2,3,4}" in help_proc.stdout`，并将 `tests/test_ledger_view.py:279` 单列为写集外督导遗留记入 `report.md`。

6. **R1-P3-1（W-04 对 `rebuild_all` 未加 `forbidden_paths` 禁读守卫）**：
   - `tests/test_ledger_query.py` 的 `assert_all_tampered` 已用 `Path.open` 与 `builtins.open` 双守卫包裹 `FourTierRebuild(root).rebuild_all(now=NOW)`，锁住验链失败前绝不打开任何受管债务表或归档正文。

## 3. 输出要求

- 逐项核对上述 6 条处置是否已关闭，检查是否引入任何新缺陷（尤其是行数 ≤ 400、分层边界、缓存生命周期、异常顺序）。
- 明确区分**代码/测试缺陷**与**写集外/既有架构合同边界遗留**（督导遗留单列，不计入代码/测试 finding）。
- 末尾必须给出汇总计数：`P0=<n>, P1=<n>, P2=<n>, P3=<n>`。
